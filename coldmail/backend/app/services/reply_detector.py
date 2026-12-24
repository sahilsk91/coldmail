"""IMAP reply detection service."""
import asyncio
import email
from email.header import decode_header
from datetime import datetime, timezone, timedelta
from typing import Optional, List, Tuple
import re
import uuid

from sqlalchemy import select, and_, update
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Account, AccountStatus, SentEmail, Enrollment, EnrollmentStatus, Contact, ReceivedEmail
from ..models import TrackingEvent, EventType
from ..core.security import decrypt_value


class ReplyDetector:
    """Monitor IMAP for replies and update enrollments."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def check_replies_for_account(self, account: Account) -> int:
        """Check for replies in an account's inbox."""
        if not account.imap_host or not account.imap_password_encrypted:
            return 0
        
        import imaplib
        
        replies_found = 0
        
        try:
            # Connect to IMAP
            imap_password = decrypt_value(account.imap_password_encrypted)
            
            if account.imap_port == 993:
                mail = imaplib.IMAP4_SSL(account.imap_host, account.imap_port)
            else:
                mail = imaplib.IMAP4(account.imap_host, account.imap_port)
            
            mail.login(account.imap_user or account.email, imap_password)
            mail.select('INBOX')
            
            # Search for recent emails (last 24 hours)
            since_date = (datetime.now() - timedelta(days=1)).strftime('%d-%b-%Y')
            status, messages = mail.search(None, f'(SINCE {since_date})')
            
            if status != 'OK':
                return 0
            
            message_ids = messages[0].split()
            
            for msg_id in message_ids[-50:]:  # Check last 50 messages
                status, msg_data = mail.fetch(msg_id, '(RFC822)')
                if status != 'OK':
                    continue
                
                raw_email = msg_data[0][1]
                parsed_email = email.message_from_bytes(raw_email)
                
                # Check if this is a reply to one of our sent emails
                in_reply_to = parsed_email.get('In-Reply-To', '')
                references = parsed_email.get('References', '')
                from_header = parsed_email.get('From', '')
                
                # Extract sender email
                sender_email = self._extract_email(from_header)
                if not sender_email:
                    continue
                
                # Look for matching sent email by message ID
                message_ids_to_check = []
                if in_reply_to:
                    message_ids_to_check.append(in_reply_to.strip())
                if references:
                    message_ids_to_check.extend(references.split())
                
                for ref_id in message_ids_to_check:
                    sent_email = await self._find_sent_email(ref_id.strip())
                    if sent_email:
                        await self._process_reply(sent_email, parsed_email, sender_email)
                        replies_found += 1
                        break
            
            mail.logout()
            
        except Exception as e:
            account.last_error = f"IMAP error: {str(e)}"
            await self.db.commit()
        
        return replies_found
    
    async def _find_sent_email(self, message_id: str) -> Optional[SentEmail]:
        """Find a sent email by message ID."""
        # Clean up message ID (remove angle brackets if present)
        clean_id = message_id.strip('<>').strip()
        
        result = await self.db.execute(
            select(SentEmail)
            .where(SentEmail.message_id.like(f'%{clean_id}%'))
        )
        return result.scalar_one_or_none()
    
    async def _process_reply(self, sent_email: SentEmail, email_message, sender_email: str):
        """Process a detected reply."""
        now = datetime.now(timezone.utc)
        
        # Extract body and subject
        subject = self._decode_header(email_message.get('Subject', ''))
        body = self._extract_body(email_message)
        message_id = email_message.get('Message-ID', '').strip()
        if not message_id:
            message_id = f"<{uuid.uuid4()}@external>"
            
        # Check if we already have this reply
        existing = await self.db.execute(
            select(ReceivedEmail).where(ReceivedEmail.message_id == message_id)
        )
        if existing.scalar_one_or_none():
            return

        # Save received email
        received = ReceivedEmail(
            enrollment_id=sent_email.enrollment_id,
            message_id=message_id,
            subject=subject,
            body=body,
            from_email=sender_email,
            received_at=now
        )
        self.db.add(received)
        
        # Update sent email
        if not sent_email.replied:
            sent_email.replied = True
            sent_email.replied_at = now
            
            # Record tracking event
            event = TrackingEvent(
                sent_email_id=sent_email.id,
                event_type=EventType.REPLIED
            )
            self.db.add(event)
            
            # Update enrollment - stop the sequence
            enrollment_result = await self.db.execute(
                select(Enrollment).where(Enrollment.id == sent_email.enrollment_id)
            )
            enrollment = enrollment_result.scalar_one_or_none()
            
            if enrollment:
                enrollment.status = EnrollmentStatus.REPLIED
                enrollment.completed_at = now
            
        await self.db.commit()

    def _extract_body(self, email_message) -> str:
        """Extract plain text body from email."""
        body = ""
        if email_message.is_multipart():
            for part in email_message.walk():
                content_type = part.get_content_type()
                content_disposition = part.get("Content-Disposition", "")
                
                if content_type == "text/plain" and "attachment" not in content_disposition:
                    try:
                        payload = part.get_payload(decode=True)
                        if payload:
                            body = payload.decode()
                            break
                    except:
                        pass
        else:
            try:
                payload = email_message.get_payload(decode=True)
                if payload:
                    body = payload.decode()
            except:
                pass
        
        return body or "No text content"
    
    def _extract_email(self, from_header: str) -> Optional[str]:
        """Extract email address from From header."""
        match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', from_header)
        return match.group(0).lower() if match else None
    
    async def check_all_accounts(self) -> dict:
        """Check replies for all active accounts."""
        stats = {'accounts_checked': 0, 'replies_found': 0, 'errors': 0}
        
        result = await self.db.execute(
            select(Account)
            .where(
                and_(
                    Account.status.in_([AccountStatus.ACTIVE, AccountStatus.WARMING]),
                    Account.imap_host.isnot(None)
                )
            )
        )
        accounts = result.scalars().all()
        
        for account in accounts:
            try:
                replies = await self.check_replies_for_account(account)
                stats['accounts_checked'] += 1
                stats['replies_found'] += replies
            except Exception as e:
                stats['errors'] += 1
        
        return stats

    def _decode_header(self, header: str) -> str:
        """Decode email header."""
        if not header:
            return ''
        decoded_parts = decode_header(header)
        result = ''
        for part, encoding in decoded_parts:
            if isinstance(part, bytes):
                result += part.decode(encoding or 'utf-8', errors='replace')
            else:
                result += part
        return result


class BounceDetector:
    """Detect bounced emails from inbox."""
    
    BOUNCE_SUBJECTS = [
        'undeliverable', 'delivery failed', 'delivery status notification',
        'mail delivery failed', 'returned mail', 'failure notice',
        'undelivered mail', 'delivery failure'
    ]
    
    BOUNCE_SENDERS = [
        'mailer-daemon', 'postmaster', 'mail-daemon'
    ]
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def check_bounces_for_account(self, account: Account) -> int:
        """Check for bounced emails in account inbox."""
        if not account.imap_host or not account.imap_password_encrypted:
            return 0
        
        import imaplib
        
        bounces_found = 0
        
        try:
            imap_password = decrypt_value(account.imap_password_encrypted)
            
            if account.imap_port == 993:
                mail = imaplib.IMAP4_SSL(account.imap_host, account.imap_port)
            else:
                mail = imaplib.IMAP4(account.imap_host, account.imap_port)
            
            mail.login(account.imap_user or account.email, imap_password)
            mail.select('INBOX')
            
            # Search for bounce-like emails
            since_date = (datetime.now() - timedelta(days=1)).strftime('%d-%b-%Y')
            status, messages = mail.search(None, f'(SINCE {since_date})')
            
            if status != 'OK':
                return 0
            
            message_ids = messages[0].split()
            
            for msg_id in message_ids[-50:]:
                status, msg_data = mail.fetch(msg_id, '(RFC822)')
                if status != 'OK':
                    continue
                
                raw_email = msg_data[0][1]
                parsed_email = email.message_from_bytes(raw_email)
                
                subject = self._decode_header(parsed_email.get('Subject', ''))
                from_header = parsed_email.get('From', '').lower()
                
                # Check if this looks like a bounce
                is_bounce = any(
                    bounce_word in subject.lower() 
                    for bounce_word in self.BOUNCE_SUBJECTS
                )
                is_from_mailer = any(
                    sender in from_header 
                    for sender in self.BOUNCE_SENDERS
                )
                
                if is_bounce or is_from_mailer:
                    # Try to find the original sent email
                    references = parsed_email.get('References', '')
                    in_reply_to = parsed_email.get('In-Reply-To', '')
                    
                    for ref in [in_reply_to] + references.split():
                        if ref:
                            sent_email = await self._find_sent_email(ref.strip())
                            if sent_email:
                                await self._process_bounce(sent_email)
                                bounces_found += 1
                                break
            
            mail.logout()
            
        except Exception as e:
            account.last_error = f"Bounce check error: {str(e)}"
            await self.db.commit()
        
        return bounces_found
    
    async def _find_sent_email(self, message_id: str) -> Optional[SentEmail]:
        """Find sent email by message ID."""
        clean_id = message_id.strip('<>').strip()
        result = await self.db.execute(
            select(SentEmail).where(SentEmail.message_id.like(f'%{clean_id}%'))
        )
        return result.scalar_one_or_none()
    
    async def _process_bounce(self, sent_email: SentEmail):
        """Process a bounced email."""
        now = datetime.now(timezone.utc)
        
        if not sent_email.bounced:
            sent_email.bounced = True
            sent_email.bounced_at = now
            
            # Record tracking event
            event = TrackingEvent(
                sent_email_id=sent_email.id,
                event_type=EventType.BOUNCED
            )
            self.db.add(event)
            
            # Update enrollment
            enrollment_result = await self.db.execute(
                select(Enrollment).where(Enrollment.id == sent_email.enrollment_id)
            )
            enrollment = enrollment_result.scalar_one_or_none()
            
            if enrollment:
                enrollment.status = EnrollmentStatus.BOUNCED
                enrollment.completed_at = now
            
            await self.db.commit()
    
    def _decode_header(self, header: str) -> str:
        """Decode email header."""
        if not header:
            return ''
        decoded_parts = decode_header(header)
        result = ''
        for part, encoding in decoded_parts:
            if isinstance(part, bytes):
                result += part.decode(encoding or 'utf-8', errors='replace')
            else:
                result += part
        return result

    async def check_bounces_for_all_accounts(self) -> dict:
        """Check bounces for all active accounts with IMAP configured."""
        stats = {'accounts_checked': 0, 'bounces_found': 0, 'errors': 0}
        
        result = await self.db.execute(
            select(Account)
            .where(
                and_(
                    Account.status.in_([AccountStatus.ACTIVE, AccountStatus.WARMING]),
                    Account.imap_host.isnot(None)
                )
            )
        )
        accounts = result.scalars().all()
        
        for account in accounts:
            try:
                bounces = await self.check_bounces_for_account(account)
                stats['accounts_checked'] += 1
                stats['bounces_found'] += bounces
            except Exception as e:
                stats['errors'] += 1
        
        return stats
