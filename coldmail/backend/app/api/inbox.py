"""Inbox API routes for chat-like email interface."""
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy import select, and_, or_, func, desc
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime
import uuid

from ..core.database import get_db
from ..models import (
    Contact, Enrollment, SentEmail, Campaign, Account,
    TrackingEvent, EventType, EnrollmentStatus
)
from ..services import EmailSender

router = APIRouter(prefix="/inbox", tags=["inbox"])


# === Schemas ===

class MessageResponse(BaseModel):
    id: int
    type: str  # 'sent' or 'received'
    subject: Optional[str] = None
    body: str
    time: str
    timestamp: datetime
    status: Optional[str] = None  # 'sent', 'delivered', 'read'


class ContactInfo(BaseModel):
    email: str
    name: str
    company: str


class ConversationResponse(BaseModel):
    id: int  # enrollment_id
    contact: ContactInfo
    campaign: str
    unread: int
    lastMessage: str
    lastTime: str
    messages: List[MessageResponse] = []


class ReplyRequest(BaseModel):
    body: str
    subject: Optional[str] = None


class ReplyResponse(BaseModel):
    success: bool
    message_id: str


# === Helper Functions ===

def format_time(dt: datetime) -> str:
    """Format datetime to readable string."""
    now = datetime.utcnow()
    diff = now - dt
    
    if diff.days == 0:
        return dt.strftime("%-I:%M %p")
    elif diff.days == 1:
        return "Yesterday"
    elif diff.days < 7:
        return dt.strftime("%a")  # Mon, Tue, etc
    else:
        return dt.strftime("%b %d")


def get_message_status(sent_email: SentEmail) -> str:
    """Determine message status from tracking."""
    if sent_email.opened:
        return "read"
    else:
        return "delivered"  # We assume delivery if sent


# === Endpoints ===

@router.get("/conversations", response_model=List[ConversationResponse])
async def list_conversations(
    db: AsyncSession = Depends(get_db),
    limit: int = 50,
    include_messages: bool = False
):
    """Get all conversations (enrollments with sent emails)."""
    # Get enrollments with sent emails
    result = await db.execute(
        select(Enrollment)
        .options(
            selectinload(Enrollment.contact),
            selectinload(Enrollment.campaign),
            selectinload(Enrollment.sent_emails),
            selectinload(Enrollment.received_emails)
        )
        .where(
            or_(
                Enrollment.sent_emails.any(),
                Enrollment.received_emails.any()
            )
        )  # Enrollments with any message
        .order_by(desc(Enrollment.updated_at))
        .limit(limit)
    )
    enrollments = result.scalars().all()
    
    conversations = []
    for enrollment in enrollments:
        contact = enrollment.contact
        campaign = enrollment.campaign
        sent_emails = enrollment.sent_emails
        
        if not sent_emails:
            continue
        
        # Get latest sent email
        latest = max(sent_emails, key=lambda e: e.sent_at)
        
        # Count unread (emails with replies we haven't opened? For now just 0)
        # You'd need a "received_emails" table for actual received replies
        unread = 1 if enrollment.status == EnrollmentStatus.REPLIED else 0
        
        conv = ConversationResponse(
            id=enrollment.id,
            contact=ContactInfo(
                email=contact.email,
                name=contact.full_name or contact.email.split('@')[0],
                company=contact.company_name or ''
            ),
            campaign=campaign.name,
            unread=unread,
            lastMessage=latest.body[:100] if len(latest.body) > 100 else latest.body,
            lastTime=format_time(latest.sent_at),
            messages=[]  # Only populate in detail view
        )
        
        if include_messages:
            all_messages = []
            
            # Add sent emails
            for e in sent_emails:
                all_messages.append(MessageResponse(
                    id=e.id,
                    type='sent',
                    subject=e.subject,
                    body=e.body,
                    time=format_time(e.sent_at),
                    status=get_message_status(e),
                    timestamp=e.sent_at
                ))
            
            # Add received emails
            for e in enrollment.received_emails:
                all_messages.append(MessageResponse(
                    id=e.id,
                    type='received',
                    subject=e.subject,
                    body=e.body,
                    time=format_time(e.received_at),
                    status='read',
                    timestamp=e.received_at
                ))
            
            # Sort by timestamp
            all_messages.sort(key=lambda x: x.timestamp)
            
            # Remove timestamp helper field before returning (if needed, or just include it in schema? Schema doesn't have it)
            # Actually MessageResponse schema doesn't have timestamp field. I should add it or handle it.
            # Let's add timestamp to MessageResponse schema first? Or just sort and clean up.
            
            conv.messages = all_messages
        
        conversations.append(conv)
    
    return conversations


@router.get("/conversations/{enrollment_id}", response_model=ConversationResponse)
async def get_conversation(
    enrollment_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get a single conversation with all messages."""
    result = await db.execute(
        select(Enrollment)
        .options(
            selectinload(Enrollment.contact),
            selectinload(Enrollment.campaign),
            selectinload(Enrollment.sent_emails)
        )
        .where(Enrollment.id == enrollment_id)
    )
    enrollment = result.scalar_one_or_none()
    
    if not enrollment:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    contact = enrollment.contact
    campaign = enrollment.campaign
    sent_emails = enrollment.sent_emails
    received_emails = enrollment.received_emails
    
    # Build messages list
    all_messages = []
    
    # Add sent emails
    for e in sent_emails:
        all_messages.append({
            'id': e.id,
            'type': 'sent',
            'subject': e.subject,
            'body': e.body,
            'time': format_time(e.sent_at),
            'status': get_message_status(e),
            'timestamp': e.sent_at
        })
    
    # Add received emails
    for e in received_emails:
        all_messages.append({
            'id': e.id,
            'type': 'received',
            'subject': e.subject,
            'body': e.body,
            'time': format_time(e.received_at),
            'status': 'read',
            'timestamp': e.received_at
        })
            
    # Sort and create response objects
    messages = [
        MessageResponse(
            id=m['id'],
            type=m['type'],
            subject=m['subject'],
            body=m['body'],
            time=m['time'],
            status=m['status']
        )
        for m in sorted(all_messages, key=lambda x: x['timestamp'])
    ]
    
    latest = max(sent_emails, key=lambda e: e.sent_at) if sent_emails else None
    unread = 1 if enrollment.status == EnrollmentStatus.REPLIED else 0
    
    return ConversationResponse(
        id=enrollment.id,
        contact=ContactInfo(
            email=contact.email,
            name=contact.full_name or contact.email.split('@')[0],
            company=contact.company_name or ''
        ),
        campaign=campaign.name,
        unread=unread,
        lastMessage=latest.body[:100] if latest else '',
        lastTime=format_time(latest.sent_at) if latest else '',
        messages=messages
    )


@router.post("/conversations/{enrollment_id}/reply", response_model=ReplyResponse)
async def send_reply(
    enrollment_id: int,
    data: ReplyRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """Send a reply in a conversation."""
    # Get enrollment with relationships
    result = await db.execute(
        select(Enrollment)
        .options(
            selectinload(Enrollment.contact),
            selectinload(Enrollment.campaign),
            selectinload(Enrollment.sent_emails)
        )
        .where(Enrollment.id == enrollment_id)
    )
    enrollment = result.scalar_one_or_none()
    
    if not enrollment:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    # Get the last sent email to reply to
    last_email = max(enrollment.sent_emails, key=lambda e: e.sent_at) if enrollment.sent_emails else None
    
    # Get an account to send from
    account_result = await db.execute(
        select(Account).where(Account.status == 'active').limit(1)
    )
    account = account_result.scalar_one_or_none()
    
    if not account:
        raise HTTPException(status_code=400, detail="No active email accounts available")
    
    # Determine subject
    subject = data.subject or (f"Re: {last_email.subject}" if last_email else "Reply")
    
    # Create message ID
    message_id = f"<{uuid.uuid4()}@coldmail.local>"
    tracking_id = str(uuid.uuid4())[:16]
    
    # Create sent email record
    sent_email = SentEmail(
        enrollment_id=enrollment_id,
        account_id=account.id,
        step=len(enrollment.sent_emails) + 1,
        message_id=message_id,
        subject=subject,
        body=data.body,
        tracking_id=tracking_id
    )
    db.add(sent_email)
    await db.commit()
    
    # TODO: Actually send the email via SMTP in background
    # background_tasks.add_task(send_email_async, account, enrollment.contact.email, subject, data.body)
    
    return ReplyResponse(success=True, message_id=message_id)
