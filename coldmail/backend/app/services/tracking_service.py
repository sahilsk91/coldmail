"""Tracking service for opens, clicks, and unsubscribes."""
from datetime import datetime, timezone
from typing import Optional
from urllib.parse import unquote

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import SentEmail, TrackingEvent, EventType, Enrollment, EnrollmentStatus, Contact


class TrackingService:
    """Handle email tracking events."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_sent_email_by_tracking_id(self, tracking_id: str) -> Optional[SentEmail]:
        """Find sent email by tracking ID."""
        result = await self.db.execute(
            select(SentEmail).where(SentEmail.tracking_id == tracking_id)
        )
        return result.scalar_one_or_none()
    
    async def record_open(
        self,
        tracking_id: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> bool:
        """Record an email open event."""
        sent_email = await self.get_sent_email_by_tracking_id(tracking_id)
        if not sent_email:
            return False
        
        now = datetime.now(timezone.utc)
        
        # Record event
        event = TrackingEvent(
            sent_email_id=sent_email.id,
            event_type=EventType.OPENED,
            ip_address=ip_address,
            user_agent=user_agent
        )
        self.db.add(event)
        
        # Update sent email (only first open)
        if not sent_email.opened:
            sent_email.opened = True
            sent_email.opened_at = now
        
        await self.db.commit()
        return True
    
    async def record_click(
        self,
        tracking_id: str,
        url: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> Optional[str]:
        """Record a click event and return the original URL."""
        sent_email = await self.get_sent_email_by_tracking_id(tracking_id)
        if not sent_email:
            return None
        
        now = datetime.now(timezone.utc)
        original_url = unquote(url)
        
        # Record event
        event = TrackingEvent(
            sent_email_id=sent_email.id,
            event_type=EventType.CLICKED,
            ip_address=ip_address,
            user_agent=user_agent,
            link_url=original_url
        )
        self.db.add(event)
        
        # Update sent email (only first click)
        if not sent_email.clicked:
            sent_email.clicked = True
            sent_email.clicked_at = now
        
        await self.db.commit()
        return original_url
    
    async def process_unsubscribe(
        self,
        tracking_id: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> bool:
        """Process an unsubscribe request."""
        sent_email = await self.get_sent_email_by_tracking_id(tracking_id)
        if not sent_email:
            return False
        
        now = datetime.now(timezone.utc)
        
        # Record event
        event = TrackingEvent(
            sent_email_id=sent_email.id,
            event_type=EventType.UNSUBSCRIBED,
            ip_address=ip_address,
            user_agent=user_agent
        )
        self.db.add(event)
        
        # Get enrollment and contact
        enrollment_result = await self.db.execute(
            select(Enrollment).where(Enrollment.id == sent_email.enrollment_id)
        )
        enrollment = enrollment_result.scalar_one_or_none()
        
        if enrollment:
            # Update enrollment status
            enrollment.status = EnrollmentStatus.UNSUBSCRIBED
            enrollment.completed_at = now
            
            # Mark contact as unsubscribed
            contact_result = await self.db.execute(
                select(Contact).where(Contact.id == enrollment.contact_id)
            )
            contact = contact_result.scalar_one_or_none()
            
            if contact:
                contact.is_unsubscribed = True
                contact.unsubscribed_at = now
        
        await self.db.commit()
        return True


# 1x1 transparent GIF for tracking pixel
TRACKING_PIXEL = bytes([
    0x47, 0x49, 0x46, 0x38, 0x39, 0x61, 0x01, 0x00,
    0x01, 0x00, 0x80, 0x00, 0x00, 0xff, 0xff, 0xff,
    0x00, 0x00, 0x00, 0x21, 0xf9, 0x04, 0x01, 0x00,
    0x00, 0x00, 0x00, 0x2c, 0x00, 0x00, 0x00, 0x00,
    0x01, 0x00, 0x01, 0x00, 0x00, 0x02, 0x02, 0x44,
    0x01, 0x00, 0x3b
])
