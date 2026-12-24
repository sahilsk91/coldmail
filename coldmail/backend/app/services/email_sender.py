"""Email sending service with SMTP rotation and deliverability features."""
import asyncio
import random
import secrets
import hashlib
from datetime import datetime, timezone, timedelta
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.utils import formataddr, make_msgid
from typing import Optional
import re

import aiosmtplib
from sqlalchemy import select, and_, update
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Account, AccountStatus, Campaign, CampaignStatus
from ..models import SequenceStep, Enrollment, EnrollmentStatus, SentEmail, Contact
from ..core.config import settings
from ..core.security import decrypt_value


class EmailSender:
    """Async email sending engine with rotation and rate limiting."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_available_account(self) -> Optional[Account]:
        """Get next available account using round-robin rotation."""
        # Reset sent_today for accounts where last_sent_date is not today
        today = datetime.now(timezone.utc).date()
        cutoff = datetime.combine(today, datetime.min.time()).replace(tzinfo=timezone.utc)
        
        await self.db.execute(
            update(Account)
            .where(
                and_(
                    Account.last_sent_date < cutoff,
                    Account.status.in_([AccountStatus.ACTIVE, AccountStatus.WARMING])
                )
            )
            .values(sent_today=0)
        )
        await self.db.commit()
        
        # Get account with lowest sent_today that hasn't hit limit
        result = await self.db.execute(
            select(Account)
            .where(
                and_(
                    Account.status.in_([AccountStatus.ACTIVE, AccountStatus.WARMING]),
                    Account.sent_today < Account.daily_limit
                )
            )
            .order_by(Account.sent_today.asc(), Account.id.asc())
            .limit(1)
        )
        return result.scalar_one_or_none()
    
    async def send_email(
        self,
        account: Account,
        to_email: str,
        subject: str,
        body: str,
        enrollment: Enrollment,
        step: int,
        track_opens: bool = True,
        track_clicks: bool = True
    ) -> Optional[SentEmail]:
        """Send an email and record it."""
        try:
            # Generate tracking ID
            tracking_id = secrets.token_urlsafe(32)
            message_id = make_msgid(domain=account.email.split('@')[1])
            
            # Process body - add tracking and unsubscribe
            processed_body = self._process_body(
                body, 
                tracking_id, 
                track_opens, 
                track_clicks,
                enrollment.contact.email
            )
            
            # Create message
            msg = MIMEMultipart('alternative')
            msg['From'] = formataddr((account.name or account.email.split('@')[0], account.email))
            msg['To'] = to_email
            msg['Subject'] = subject
            msg['Message-ID'] = message_id
            msg['X-Mailer'] = 'ColdMail'
            
            # Plain text version
            msg.attach(MIMEText(processed_body, 'plain', 'utf-8'))
            
            # HTML version (minimal, for tracking pixel)
            if track_opens:
                html_body = self._text_to_html(processed_body, tracking_id)
                msg.attach(MIMEText(html_body, 'html', 'utf-8'))
            
            # Decrypt password and send
            smtp_password = decrypt_value(account.smtp_password_encrypted)
            
            await aiosmtplib.send(
                msg,
                hostname=account.smtp_host,
                port=account.smtp_port,
                username=account.smtp_user,
                password=smtp_password,
                use_tls=account.smtp_use_tls,
                start_tls=not account.smtp_use_tls
            )
            
            # Record sent email
            sent_email = SentEmail(
                enrollment_id=enrollment.id,
                account_id=account.id,
                step=step,
                message_id=message_id,
                subject=subject,
                body=body,
                tracking_id=tracking_id
            )
            self.db.add(sent_email)
            
            # Update account stats
            account.sent_today += 1
            account.last_sent_date = datetime.now(timezone.utc)
            
            # Update warmup day if warming
            if account.warmup_enabled and account.warmup_started_at:
                start_date = account.warmup_started_at
                if start_date.tzinfo is None:
                    start_date = start_date.replace(tzinfo=timezone.utc)
                
                days_warming = (datetime.now(timezone.utc) - start_date).days
                account.warmup_day = days_warming
                
                # Check if warmup complete (14 days = ready)
                if days_warming >= 14:
                    account.warmup_enabled = False
                    account.status = AccountStatus.ACTIVE
            
            await self.db.commit()
            return sent_email
            
        except Exception as e:
            # Mark account as error
            account.status = AccountStatus.ERROR
            account.last_error = str(e)
            await self.db.commit()
            return None
    
    def _process_body(
        self, 
        body: str, 
        tracking_id: str, 
        track_opens: bool,
        track_clicks: bool,
        recipient_email: str
    ) -> str:
        """Add tracking and unsubscribe to body."""
        processed = body
        
        # Rewrite links for click tracking
        if track_clicks:
            url_pattern = r'(https?://[^\s<>"]+)'
            def replace_url(match):
                original_url = match.group(1)
                return f"{settings.tracking_domain}/track/click/{tracking_id}?url={original_url}"
            processed = re.sub(url_pattern, replace_url, processed)
        
        # Add unsubscribe link
        unsubscribe_url = f"{settings.tracking_domain}/unsubscribe/{tracking_id}"
        processed += f"\n\n---\nUnsubscribe: {unsubscribe_url}"
        
        return processed
    
    def _text_to_html(self, text: str, tracking_id: str) -> str:
        """Convert plain text to HTML with tracking pixel."""
        # Escape HTML
        import html
        escaped = html.escape(text)
        
        # Convert line breaks
        html_body = escaped.replace('\n', '<br>\n')
        
        # Add tracking pixel
        pixel_url = f"{settings.tracking_domain}/track/open/{tracking_id}"
        tracking_pixel = f'<img src="{pixel_url}" width="1" height="1" style="display:none" alt="">'
        
        return f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"></head>
<body style="font-family: Arial, sans-serif; font-size: 14px; line-height: 1.6;">
{html_body}
{tracking_pixel}
</body>
</html>"""


class TemplateRenderer:
    """Render email templates with variable substitution and spintax."""
    
    @staticmethod
    def render(template: str, contact: Contact, custom_vars: dict = None) -> str:
        """
        Replace {{variables}} with contact data and parse {spintax|options}.
        
        Order of operations:
        1. Variable substitution ({{first_name}}, etc.)
        2. Spintax parsing ({Hi|Hey|Hello})
        """
        from ..utils.spintax import parse_spintax
        
        result = template
        
        # Standard variables
        replacements = {
            'first_name': contact.first_name or '',
            'last_name': contact.last_name or '',
            'full_name': contact.full_name or '',
            'company_name': contact.company_name or '',
            'email': contact.email,
            'phone': contact.phone or '',
        }
        
        # Custom fields from contact
        if contact.custom_fields:
            for key, value in contact.custom_fields.items():
                replacements[f'custom_{key}'] = str(value) if value else ''
        
        # Additional custom vars
        if custom_vars:
            replacements.update(custom_vars)
        
        # Replace all {{variable}} patterns
        for key, value in replacements.items():
            result = result.replace(f'{{{{{key}}}}}', value)
        
        # Parse spintax {option1|option2|option3}
        result = parse_spintax(result)
        
        return result


class SendScheduler:
    """Schedule and process email sends."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.sender = EmailSender(db)
        self.renderer = TemplateRenderer()
    
    async def is_within_send_window(self, campaign: Campaign) -> bool:
        """Check if current time is within campaign's send window."""
        from zoneinfo import ZoneInfo
        
        try:
            tz = ZoneInfo(campaign.timezone)
        except Exception:
            tz = ZoneInfo('UTC')
        
        now = datetime.now(tz)
        
        # Check weekday
        if campaign.weekdays_only and now.weekday() >= 5:
            return False
        
        # Check hour
        if not (campaign.send_window_start <= now.hour < campaign.send_window_end):
            return False
        
        return True
    
    async def process_queue(self) -> dict:
        """Process pending enrollments and send emails."""
        stats = {'processed': 0, 'sent': 0, 'errors': 0, 'skipped': 0}
        
        now = datetime.now(timezone.utc)
        
        # Get enrollments ready to send
        result = await self.db.execute(
            select(Enrollment)
            .options(
                selectinload(Enrollment.campaign),
                selectinload(Enrollment.contact)
            )
            .join(Campaign)
            .where(
                and_(
                    Enrollment.status == EnrollmentStatus.IN_PROGRESS,
                    Enrollment.next_send_at <= now,
                    Campaign.status == CampaignStatus.ACTIVE
                )
            )
            .limit(100)  # Process in batches
        )
        enrollments = result.scalars().all()
        
        for enrollment in enrollments:
            stats['processed'] += 1
            
            # Check send window
            if not await self.is_within_send_window(enrollment.campaign):
                stats['skipped'] += 1
                continue
            
            # Get the step to send
            step_result = await self.db.execute(
                select(SequenceStep)
                .where(
                    and_(
                        SequenceStep.campaign_id == enrollment.campaign_id,
                        SequenceStep.step_order == enrollment.current_step
                    )
                )
            )
            step = step_result.scalar_one_or_none()
            
            if not step:
                # No more steps - mark as completed
                enrollment.status = EnrollmentStatus.COMPLETED
                enrollment.completed_at = now
                await self.db.commit()
                continue
            
            # Get an available account
            account = await self.sender.get_available_account()
            if not account:
                stats['skipped'] += 1
                continue
            
            # Contact is eager-loaded via selectinload
            contact = enrollment.contact
            
            if not contact or contact.is_unsubscribed:
                enrollment.status = EnrollmentStatus.UNSUBSCRIBED
                await self.db.commit()
                continue
            
            # Render email
            subject = self.renderer.render(step.subject, contact)
            body = self.renderer.render(step.body, contact)
            
            # Send
            sent_email = await self.sender.send_email(
                account=account,
                to_email=contact.email,
                subject=subject,
                body=body,
                enrollment=enrollment,
                step=enrollment.current_step,
                track_opens=enrollment.campaign.track_opens,
                track_clicks=enrollment.campaign.track_clicks
            )
            
            if sent_email:
                stats['sent'] += 1
                
                # Schedule next step
                next_step_result = await self.db.execute(
                    select(SequenceStep)
                    .where(
                        and_(
                            SequenceStep.campaign_id == enrollment.campaign_id,
                            SequenceStep.step_order == enrollment.current_step + 1
                        )
                    )
                )
                next_step = next_step_result.scalar_one_or_none()
                
                if next_step:
                    enrollment.current_step += 1
                    enrollment.next_send_at = now + timedelta(days=next_step.delay_days)
                else:
                    enrollment.status = EnrollmentStatus.COMPLETED
                    enrollment.completed_at = now
                
                await self.db.commit()
                
                # Random delay between sends
                delay = random.uniform(
                    settings.min_delay_seconds,
                    settings.max_delay_seconds
                )
                await asyncio.sleep(delay)
            else:
                stats['errors'] += 1
        
        return stats
