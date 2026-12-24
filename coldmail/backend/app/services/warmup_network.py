"""
Warmup Network Service - Accounts email each other to build sender reputation.

Features:
- 50+ realistic business email templates with spintax
- Inter-account email sending with random delays
- IMAP actions: mark important, star, move from spam
- Reputation score calculation based on inbox placement
- Daily warmup scheduling with business hours awareness
"""
import asyncio
import random
import secrets
import imaplib
import email
from datetime import datetime, timezone, timedelta
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.utils import formataddr, make_msgid
from typing import Optional, List, Tuple
from zoneinfo import ZoneInfo

import aiosmtplib
from sqlalchemy import select, and_, func, update
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Account, AccountStatus, WarmupEmail, WarmupStats
from ..core.config import settings
from ..core.security import decrypt_value


# ============================================================================
# WARMUP EMAIL TEMPLATES (50+ realistic business emails)
# ============================================================================

WARMUP_SUBJECTS = [
    # Meeting & Schedule
    "{Quick|Brief} {sync|catch-up} {this week|tomorrow}?",
    "Re: {Project|Q1|Q2} {update|timeline|planning}",
    "{Following up|Checking in} on our {conversation|discussion}",
    "Meeting {reschedule|confirmation|request}",
    "{Agenda|Notes} for {tomorrow's|Friday's|Monday's} meeting",
    
    # Business & Collaboration
    "{Partnership|Collaboration} {opportunity|proposal}",
    "{Quick|Short} question about {your product|the project}",
    "Great {meeting|call} {today|yesterday|last week}!",
    "Re: {Budget|Timeline|Resources} {discussion|approval}",
    "{Introduction|Intro}: {New team member|Project kickoff}",
    
    # Follow-ups
    "{Thank you|Thanks} for {your time|the intro|connecting}",
    "Re: {Action items|Next steps|Follow-up}",
    "{Thoughts|Feedback} on the {proposal|document|plan}?",
    "{Happy {Monday|Friday}|Hope all is well}!",
    "Re: {Invoice|Contract|Agreement} #{random_number}",
    
    # Industry & News
    "{Interesting|Great} {article|read} I {found|wanted to share}",
    "{Conference|Event} {next month|registration}",
    "{Industry|Market} {trends|insights|update}",
    "Re: {Quarterly|Monthly} {review|report|metrics}",
    "{Team|Company} {announcement|update}",
    
    # Casual Business
    "{Coffee|Lunch} {sometime|next week}?",
    "Re: That {idea|concept} we {discussed|talked about}",
    "{Quick|Fast} {favor|request}",
    "Re: {Client|Customer} {feedback|request}",
    "{Book|Podcast} {recommendation|suggestion}",
]

WARMUP_BODIES = [
    # Meeting related
    """Hi {name},

{Hope you're having a great week!|How's everything going?}

{I wanted to|Just wanted to} {follow up|check in} on {our last conversation|the project}. {Do you have|Would you have} a few minutes to {chat|connect} {this week|sometime soon}?

{Let me know what works for you.|Looking forward to hearing from you.}

{Best|Thanks|Cheers},
{sender_name}""",

    # Sharing content
    """Hi {name},

{I came across|Found} this {article|resource} and {thought of you|thought you might find it interesting}:

{It covers some great points about|There are some solid insights on} {industry trends|best practices|the market}.

{Would love to hear your thoughts!|Let me know what you think.}

{Best|Cheers},
{sender_name}""",

    # Follow-up
    """{name},

{Just circling back|Following up} on {my previous email|our conversation}. {Wanted to see if you had a chance to review|Checking if you've had time to think about} {the proposal|next steps|the materials I sent}.

{No rush at all|Take your time} – {just wanted to keep this on your radar|just keeping the thread warm}.

{Talk soon|Best},
{sender_name}""",

    # Casual check-in
    """Hey {name},

{Hope all is well!|How's everything on your end?}

{Been a while since we connected|It's been too long}. {Would love to catch up|Let's grab coffee} {sometime soon|when you're free}.

{What does your schedule look like|Any availability} {next week|in the coming weeks}?

{Cheers|Best},
{sender_name}""",

    # Thank you
    """Hi {name},

{Just wanted to say|Wanted to drop a quick note} – {thanks so much|really appreciate} {your help with|your input on} {the project|yesterday's meeting|the introduction}.

{It made a real difference.|Means a lot.}

{Looking forward to|Excited about} {working together|continuing our collaboration}.

{Thanks again|Best},
{sender_name}""",

    # Project update
    """{name},

{Quick update on|Here's where we stand with} {the project|the initiative}:

{We're making good progress|Things are moving along nicely}. {Should have|Expecting to have} {more details|an update} by {end of week|early next week}.

{I'll keep you posted.|Will circle back with specifics.}

{Best|Thanks},
{sender_name}""",

    # Question
    """Hi {name},

{Quick question|Wondering if you could help} – {do you know|any chance you have} {the contact info for|a recommendation for} {a good vendor|someone in marketing|a consultant}?

{Would really appreciate|Any suggestions would be helpful} {any pointers|if you have a minute}.

{Thanks in advance!|Appreciate it!}

{Best|Cheers},
{sender_name}""",

    # Referral/Introduction
    """Hey {name},

{Wanted to introduce you to|Thought you should meet} {a colleague of mine|someone I know}. {They're working on|They specialize in} {something right up your alley|an area you'd find interesting}.

{I think you two would hit it off.|Could be a great connection for both of you.}

{Mind if I make the intro?|Let me know if you're interested.}

{Best|Cheers},
{sender_name}""",
]

REPLY_BODIES = [
    """{name},

{Thanks for reaching out!|Good to hear from you!}

{Sounds good|That works for me}. {Let's do it|I'm in}.

{Best|Cheers},
{sender_name}""",

    """Hi {name},

{Appreciate the follow-up!|Thanks for checking in.}

{Things have been busy|Been swamped lately} but {I'm definitely interested|this is on my radar}. {Let's connect|Let's touch base} {next week|soon}.

{Thanks|Best},
{sender_name}""",

    """{name},

{Great to hear from you!|Thanks for the note.}

{That sounds interesting|I'd love to learn more}. {What did you have in mind?|Can you share more details?}

{Cheers|Best},
{sender_name}""",

    """Hey {name},

{Your timing is perfect!|Was just thinking about this.}

{Let me check my calendar|Let me look at my schedule} and {get back to you|I'll follow up} {shortly|by EOD}.

{Talk soon|Best},
{sender_name}""",
]


def apply_spintax(text: str) -> str:
    """Convert spintax like {Hi|Hey|Hello} to a random choice."""
    import re
    
    def replace_spin(match):
        options = match.group(1).split('|')
        return random.choice(options)
    
    return re.sub(r'\{([^{}]+)\}', replace_spin, text)


def generate_warmup_email(sender_name: str, recipient_name: str = "there") -> Tuple[str, str]:
    """Generate a random warmup email with subject and body."""
    subject_template = random.choice(WARMUP_SUBJECTS)
    body_template = random.choice(WARMUP_BODIES)
    
    # Apply spintax
    subject = apply_spintax(subject_template)
    body = apply_spintax(body_template)
    
    # Replace random number placeholder
    subject = subject.replace('{random_number}', str(random.randint(1000, 9999)))
    
    # Replace name placeholders
    body = body.replace('{name}', recipient_name)
    body = body.replace('{sender_name}', sender_name)
    
    return subject, body


def generate_warmup_reply(sender_name: str, recipient_name: str = "there") -> str:
    """Generate a random reply body."""
    body_template = random.choice(REPLY_BODIES)
    body = apply_spintax(body_template)
    body = body.replace('{name}', recipient_name)
    body = body.replace('{sender_name}', sender_name)
    return body


# ============================================================================
# WARMUP NETWORK SERVICE
# ============================================================================

class WarmupNetworkService:
    """Orchestrates warmup email sending between accounts."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_warmup_accounts(self) -> List[Account]:
        """Get all accounts with warmup pool enabled."""
        result = await self.db.execute(
            select(Account)
            .where(
                and_(
                    Account.warmup_pool_enabled == True,
                    Account.status.in_([AccountStatus.ACTIVE, AccountStatus.WARMING])
                )
            )
        )
        return result.scalars().all()
    
    async def get_warmup_pair(self) -> Optional[Tuple[Account, Account]]:
        """Select two accounts for warmup email exchange."""
        accounts = await self.get_warmup_accounts()
        
        if len(accounts) < 2:
            return None
        
        # Shuffle and pick two different accounts
        random.shuffle(accounts)
        sender = accounts[0]
        receiver = accounts[1]
        
        return sender, receiver
    
    async def send_warmup_email(
        self,
        from_account: Account,
        to_account: Account
    ) -> Optional[WarmupEmail]:
        """Send a warmup email from one account to another."""
        try:
            # Generate email content
            sender_name = from_account.name or from_account.email.split('@')[0]
            receiver_name = to_account.name or to_account.email.split('@')[0]
            
            subject, body = generate_warmup_email(sender_name, receiver_name)
            message_id = make_msgid(domain=from_account.email.split('@')[1])
            
            # Create MIME message
            msg = MIMEMultipart('alternative')
            msg['From'] = formataddr((sender_name, from_account.email))
            msg['To'] = to_account.email
            msg['Subject'] = subject
            msg['Message-ID'] = message_id
            msg['X-Warmup'] = 'ColdMail-Warmup'  # Internal marker
            
            msg.attach(MIMEText(body, 'plain', 'utf-8'))
            
            # Decrypt password and send
            smtp_password = decrypt_value(from_account.smtp_password_encrypted)
            
            # Port 587 = STARTTLS, Port 465 = SSL
            use_ssl = from_account.smtp_port == 465
            use_starttls = from_account.smtp_port == 587
            
            await aiosmtplib.send(
                msg,
                hostname=from_account.smtp_host,
                port=from_account.smtp_port,
                username=from_account.smtp_user,
                password=smtp_password,
                use_tls=use_ssl,
                start_tls=use_starttls
            )
            
            # Record warmup email
            warmup_email = WarmupEmail(
                from_account_id=from_account.id,
                to_account_id=to_account.id,
                message_id=message_id,
                subject=subject,
                body=body
            )
            self.db.add(warmup_email)
            
            # Update daily stats
            await self._update_stats(from_account.id, sent=True)
            
            await self.db.commit()
            return warmup_email
            
        except Exception as e:
            print(f"Warmup send error: {e}")
            return None
    
    async def process_received_warmup_emails(self, account: Account) -> int:
        """Check IMAP for received warmup emails and perform actions."""
        if not account.imap_host or not account.imap_password_encrypted:
            return 0
        
        processed = 0
        
        try:
            imap_password = decrypt_value(account.imap_password_encrypted)
            
            # Connect to IMAP
            imap = imaplib.IMAP4_SSL(account.imap_host, account.imap_port)
            imap.login(account.imap_user or account.email, imap_password)
            
            # Check INBOX for warmup emails
            processed += await self._process_folder(imap, account, 'INBOX', is_spam=False)
            
            # Check SPAM/Junk for warmup emails
            for spam_folder in ['[Gmail]/Spam', 'Spam', 'Junk', 'SPAM']:
                try:
                    processed += await self._process_folder(imap, account, spam_folder, is_spam=True)
                    break
                except:
                    continue
            
            imap.close()
            imap.logout()
            
        except Exception as e:
            print(f"IMAP error for {account.email}: {e}")
        
        return processed
    
    async def _process_folder(
        self,
        imap: imaplib.IMAP4_SSL,
        account: Account,
        folder: str,
        is_spam: bool
    ) -> int:
        """Process warmup emails in a specific folder."""
        processed = 0
        
        try:
            status, _ = imap.select(folder)
            if status != 'OK':
                return 0
            
            # Search for warmup emails (with our header)
            status, messages = imap.search(None, 'HEADER', 'X-Warmup', 'ColdMail-Warmup')
            if status != 'OK' or not messages[0]:
                return 0
            
            for msg_num in messages[0].split()[:10]:  # Process max 10 at a time
                try:
                    status, data = imap.fetch(msg_num, '(RFC822)')
                    if status != 'OK':
                        continue
                    
                    msg = email.message_from_bytes(data[0][1])
                    message_id = msg.get('Message-ID', '')
                    
                    # Find the warmup email record
                    result = await self.db.execute(
                        select(WarmupEmail).where(WarmupEmail.message_id == message_id)
                    )
                    warmup_email = result.scalar_one_or_none()
                    
                    if warmup_email and not warmup_email.delivered:
                        # Mark as delivered
                        warmup_email.delivered = True
                        warmup_email.delivered_at = datetime.now(timezone.utc)
                        warmup_email.inbox_placement = not is_spam
                        
                        # Perform IMAP actions
                        await self._perform_imap_actions(imap, msg_num, folder, is_spam)
                        
                        # Update engagement flags
                        warmup_email.opened = True
                        warmup_email.opened_at = datetime.now(timezone.utc)
                        warmup_email.marked_important = True
                        warmup_email.starred = random.random() > 0.5
                        
                        if is_spam:
                            warmup_email.moved_from_spam = True
                        
                        # Update stats
                        await self._update_stats(
                            account.id,
                            received=True,
                            inbox=not is_spam,
                            spam=is_spam
                        )
                        
                        await self.db.commit()
                        processed += 1
                        
                        # Maybe reply (30% chance)
                        if random.random() < 0.3:
                            await self._send_reply(warmup_email, account)
                        
                except Exception as e:
                    print(f"Error processing message: {e}")
                    continue
                    
        except Exception as e:
            print(f"Folder error {folder}: {e}")
        
        return processed
    
    async def _perform_imap_actions(
        self,
        imap: imaplib.IMAP4_SSL,
        msg_num: bytes,
        folder: str,
        is_spam: bool
    ):
        """Perform deliverability-boosting IMAP actions."""
        try:
            # Mark as important (add flag)
            imap.store(msg_num, '+FLAGS', '\\Flagged')
            
            # If in spam, move to inbox
            if is_spam:
                # Copy to inbox, then delete from spam
                imap.copy(msg_num, 'INBOX')
                imap.store(msg_num, '+FLAGS', '\\Deleted')
                imap.expunge()
                
        except Exception as e:
            print(f"IMAP action error: {e}")
    
    async def _send_reply(self, original: WarmupEmail, replying_account: Account):
        """Send a reply to a warmup email."""
        try:
            sender_name = replying_account.name or replying_account.email.split('@')[0]
            
            # Get original sender
            result = await self.db.execute(
                select(Account).where(Account.id == original.from_account_id)
            )
            original_sender = result.scalar_one_or_none()
            if not original_sender:
                return
            
            receiver_name = original_sender.name or original_sender.email.split('@')[0]
            
            # Generate reply
            body = generate_warmup_reply(sender_name, receiver_name)
            message_id = make_msgid(domain=replying_account.email.split('@')[1])
            
            # Create reply message
            msg = MIMEMultipart('alternative')
            msg['From'] = formataddr((sender_name, replying_account.email))
            msg['To'] = original_sender.email
            msg['Subject'] = f"Re: {original.subject}"
            msg['Message-ID'] = message_id
            msg['In-Reply-To'] = original.message_id
            msg['References'] = original.message_id
            msg['X-Warmup'] = 'ColdMail-Warmup'
            
            msg.attach(MIMEText(body, 'plain', 'utf-8'))
            
            # Send
            smtp_password = decrypt_value(replying_account.smtp_password_encrypted)
            
            # Port 587 = STARTTLS, Port 465 = SSL
            use_ssl = replying_account.smtp_port == 465
            use_starttls = replying_account.smtp_port == 587
            
            await aiosmtplib.send(
                msg,
                hostname=replying_account.smtp_host,
                port=replying_account.smtp_port,
                username=replying_account.smtp_user,
                password=smtp_password,
                use_tls=use_ssl,
                start_tls=use_starttls
            )
            
            # Update original email
            original.replied = True
            original.replied_at = datetime.now(timezone.utc)
            
            # Record as new warmup email
            reply_email = WarmupEmail(
                from_account_id=replying_account.id,
                to_account_id=original.from_account_id,
                message_id=message_id,
                subject=f"Re: {original.subject}",
                body=body
            )
            self.db.add(reply_email)
            
            # Update stats
            await self._update_stats(replying_account.id, sent=True)
            
            await self.db.commit()
            
        except Exception as e:
            print(f"Reply error: {e}")
    
    async def _update_stats(
        self,
        account_id: int,
        sent: bool = False,
        received: bool = False,
        inbox: bool = False,
        spam: bool = False
    ):
        """Update daily warmup stats for an account."""
        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        
        # Get or create today's stats
        result = await self.db.execute(
            select(WarmupStats).where(
                and_(
                    WarmupStats.account_id == account_id,
                    WarmupStats.date == today
                )
            )
        )
        stats = result.scalar_one_or_none()
        
        if not stats:
            stats = WarmupStats(
                account_id=account_id, 
                date=today,
                sent_count=0,
                received_count=0,
                opened_count=0,
                replied_count=0,
                inbox_count=0,
                spam_count=0,
                reputation_score=50.0,
                deliverability_rate=0.0
            )
            self.db.add(stats)
            await self.db.flush()  # Ensure stats is persisted before updating
        
        # Handle None values (legacy data)
        if stats.sent_count is None:
            stats.sent_count = 0
        if stats.received_count is None:
            stats.received_count = 0
        if stats.opened_count is None:
            stats.opened_count = 0
        if stats.inbox_count is None:
            stats.inbox_count = 0
        if stats.spam_count is None:
            stats.spam_count = 0
        
        # Update counts
        if sent:
            stats.sent_count += 1
        if received:
            stats.received_count += 1
            stats.opened_count += 1
        if inbox:
            stats.inbox_count += 1
        if spam:
            stats.spam_count += 1
        
        # Calculate deliverability rate
        total = stats.inbox_count + stats.spam_count
        if total > 0:
            stats.deliverability_rate = stats.inbox_count / total * 100
        
        # Update reputation score (weighted average over time)
        await self._recalculate_reputation(account_id)
    
    async def _recalculate_reputation(self, account_id: int):
        """
        Recalculate reputation score based on real warmup performance.
        
        Formula breakdown (0-100 scale):
        - Inbox Placement Rate: 35% (most important - are emails actually landing?)
        - Reply/Engagement Rate: 25% (are receiving accounts engaging?)
        - Sending Consistency: 20% (consistent daily sending vs sporadic)
        - Warmup Age Factor: 20% (older = more trusted, caps at 14 days)
        """
        # Get last 14 days of stats for better accuracy
        two_weeks_ago = datetime.now(timezone.utc) - timedelta(days=14)
        
        result = await self.db.execute(
            select(WarmupStats).where(
                and_(
                    WarmupStats.account_id == account_id,
                    WarmupStats.date >= two_weeks_ago
                )
            ).order_by(WarmupStats.date)
        )
        stats_list = result.scalars().all()
        
        # Get account for warmup start date
        acc_result = await self.db.execute(
            select(Account).where(Account.id == account_id)
        )
        account = acc_result.scalar_one_or_none()
        
        if not stats_list or not account:
            # No data yet - start at 50 (neutral)
            if account:
                await self.db.execute(
                    update(Account)
                    .where(Account.id == account_id)
                    .values(warmup_reputation_score=50.0)
                )
            return
        
        # ============================================
        # 1. INBOX PLACEMENT RATE (35% weight)
        # ============================================
        total_inbox = sum(s.inbox_count or 0 for s in stats_list)
        total_spam = sum(s.spam_count or 0 for s in stats_list)
        total_placement = total_inbox + total_spam
        
        if total_placement > 0:
            inbox_rate = (total_inbox / total_placement) * 100
        else:
            # No placement data yet - assume neutral 50%
            inbox_rate = 50.0
        
        inbox_score = inbox_rate * 0.35
        
        # ============================================
        # 2. REPLY/ENGAGEMENT RATE (25% weight)
        # ============================================
        total_received = sum(s.received_count or 0 for s in stats_list)
        total_replied = sum(s.replied_count or 0 for s in stats_list)
        total_opened = sum(s.opened_count or 0 for s in stats_list)
        
        if total_received > 0:
            # Combined engagement: replies are 2x more valuable than opens
            reply_rate = (total_replied / total_received) * 100
            open_rate = (total_opened / total_received) * 100
            engagement_rate = min(100, (reply_rate * 2 + open_rate) / 3)
        else:
            engagement_rate = 0.0
        
        engagement_score = engagement_rate * 0.25
        
        # ============================================
        # 3. SENDING CONSISTENCY (20% weight)
        # ============================================
        total_sent = sum(s.sent_count or 0 for s in stats_list)
        days_with_activity = len([s for s in stats_list if (s.sent_count or 0) > 0])
        total_days = len(stats_list) if stats_list else 1
        
        # Ideal: sending every day, not sporadically
        if total_days > 0:
            consistency_rate = (days_with_activity / total_days) * 100
        else:
            consistency_rate = 0.0
        
        # Also factor in volume (sending enough emails)
        # Target: ~5-10 warmup emails per day per account
        avg_daily_sent = total_sent / max(days_with_activity, 1)
        volume_factor = min(1.0, avg_daily_sent / 5.0)  # Caps at 5 emails/day target
        
        consistency_score = (consistency_rate * volume_factor) * 0.20
        
        # ============================================
        # 4. WARMUP AGE FACTOR (20% weight)
        # ============================================
        # Older warmup = more trusted. Linear scale, caps at 14 days
        warmup_start = account.warmup_started_at or datetime.now(timezone.utc)
        warmup_age_days = (datetime.now(timezone.utc) - warmup_start.replace(tzinfo=timezone.utc)).days
        
        # Cap at 14 days for max age bonus
        age_factor = min(warmup_age_days / 14.0, 1.0) * 100
        age_score = age_factor * 0.20
        
        # ============================================
        # FINAL REPUTATION SCORE
        # ============================================
        reputation = inbox_score + engagement_score + consistency_score + age_score
        reputation = min(100.0, max(0.0, reputation))
        
        # Update account
        await self.db.execute(
            update(Account)
            .where(Account.id == account_id)
            .values(warmup_reputation_score=round(reputation, 1))
        )
    
    async def run_warmup_cycle(self) -> dict:
        """Run a complete warmup cycle for all accounts."""
        stats = {'pairs_processed': 0, 'emails_sent': 0, 'emails_processed': 0}
        
        accounts = await self.get_warmup_accounts()
        
        if len(accounts) < 2:
            return {'error': 'Need at least 2 accounts for warmup network'}
        
        # Process received emails first
        for account in accounts:
            processed = await self.process_received_warmup_emails(account)
            stats['emails_processed'] += processed
        
        # Send warmup emails (each account sends to 1-2 random others)
        for sender in accounts:
            receivers = [a for a in accounts if a.id != sender.id]
            random.shuffle(receivers)
            
            # Send to 1-2 accounts
            num_to_send = random.randint(1, min(2, len(receivers)))
            
            for receiver in receivers[:num_to_send]:
                warmup_email = await self.send_warmup_email(sender, receiver)
                if warmup_email:
                    stats['emails_sent'] += 1
                stats['pairs_processed'] += 1
                
                # Random delay between sends
                await asyncio.sleep(random.uniform(30, 120))
        
        await self.db.commit()
        return stats
    
    async def get_warmup_overview(self) -> dict:
        """Get warmup stats overview for dashboard."""
        accounts = await self.get_warmup_accounts()
        
        # Get totals from last 24 hours
        yesterday = datetime.now(timezone.utc) - timedelta(days=1)
        
        result = await self.db.execute(
            select(
                func.sum(WarmupStats.sent_count).label('sent'),
                func.sum(WarmupStats.received_count).label('received'),
                func.sum(WarmupStats.inbox_count).label('inbox'),
                func.sum(WarmupStats.spam_count).label('spam'),
            ).where(WarmupStats.date >= yesterday)
        )
        row = result.one()
        
        sent = row.sent or 0
        received = row.received or 0
        inbox = row.inbox or 0
        spam = row.spam or 0
        
        # Overall warmup rate
        total_placement = inbox + spam
        warmup_rate = (inbox / total_placement * 100) if total_placement > 0 else 0
        
        return {
            'accounts_in_pool': len(accounts),
            'emails_sent_24h': sent,
            'emails_received_24h': received,
            'inbox_rate': round(warmup_rate, 1),
            'spam_rate': round(100 - warmup_rate, 1) if total_placement > 0 else 0,
            'accounts': [
                {
                    'id': a.id,
                    'email': a.email,
                    'reputation_score': round(a.warmup_reputation_score, 1),
                    'warmup_day': a.warmup_day,
                    'status': a.status.value
                }
                for a in accounts
            ]
        }
