"""Campaign and sequence management service."""
from datetime import datetime, timezone, timedelta
from typing import Optional, List

from sqlalchemy import select, update, delete, func, and_, case
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import (
    Campaign, CampaignStatus, SequenceStep,
    Enrollment, EnrollmentStatus, Contact, SentEmail
)


class CampaignService:
    """Manage campaigns and sequences."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create(
        self,
        name: str,
        description: Optional[str] = None,
        timezone: str = "UTC",
        send_window_start: int = 9,
        send_window_end: int = 17,
        weekdays_only: bool = True,
        track_opens: bool = True,
        track_clicks: bool = True
    ) -> Campaign:
        """Create a new campaign."""
        campaign = Campaign(
            name=name,
            description=description,
            timezone=timezone,
            send_window_start=send_window_start,
            send_window_end=send_window_end,
            weekdays_only=weekdays_only,
            track_opens=track_opens,
            track_clicks=track_clicks
        )
        
        self.db.add(campaign)
        await self.db.commit()
        
        # Re-fetch with steps loaded to avoid lazy loading issues
        return await self.get(campaign.id)
    
    async def get(self, campaign_id: int) -> Optional[Campaign]:
        """Get campaign by ID with steps."""
        result = await self.db.execute(
            select(Campaign)
            .options(
                selectinload(Campaign.steps)
                .selectinload(SequenceStep.variants)
            )
            .where(Campaign.id == campaign_id)
        )
        return result.scalar_one_or_none()
    
    async def list_all(self, skip: int = 0, limit: int = 100) -> List[Campaign]:
        """List all campaigns."""
        result = await self.db.execute(
            select(Campaign)
            .options(
                selectinload(Campaign.steps)
                .selectinload(SequenceStep.variants)
            )
            .order_by(Campaign.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()
    
    async def update(self, campaign_id: int, **kwargs) -> Optional[Campaign]:
        """Update campaign fields."""
        campaign = await self.get(campaign_id)
        if not campaign:
            return None
        
        for key, value in kwargs.items():
            if hasattr(campaign, key):
                setattr(campaign, key, value)
        
        await self.db.commit()
        await self.db.refresh(campaign)
        return campaign
    
    async def delete(self, campaign_id: int) -> bool:
        """Delete a campaign."""
        result = await self.db.execute(
            delete(Campaign).where(Campaign.id == campaign_id)
        )
        await self.db.commit()
        return result.rowcount > 0
    
    async def start(self, campaign_id: int) -> Optional[Campaign]:
        """Start a campaign."""
        campaign = await self.get(campaign_id)
        if not campaign:
            return None
        
        if campaign.status != CampaignStatus.DRAFT and campaign.status != CampaignStatus.PAUSED:
            return campaign
        
        # Check if campaign has steps
        if not campaign.steps:
            raise ValueError("Campaign has no sequence steps")
        
        now = datetime.now(timezone.utc)
        campaign.status = CampaignStatus.ACTIVE
        campaign.started_at = campaign.started_at or now
        
        # Activate pending enrollments
        await self.db.execute(
            update(Enrollment)
            .where(
                and_(
                    Enrollment.campaign_id == campaign_id,
                    Enrollment.status == EnrollmentStatus.PENDING
                )
            )
            .values(
                status=EnrollmentStatus.IN_PROGRESS,
                next_send_at=now
            )
        )
        
        await self.db.commit()
        await self.db.refresh(campaign)
        return campaign
    
    async def pause(self, campaign_id: int) -> Optional[Campaign]:
        """Pause a campaign."""
        campaign = await self.get(campaign_id)
        if not campaign:
            return None
        
        campaign.status = CampaignStatus.PAUSED
        await self.db.commit()
        await self.db.refresh(campaign)
        return campaign
    
    async def add_step(
        self,
        campaign_id: int,
        step_order: int,
        subject: str,
        body: str,
        delay_days: int = 0
    ) -> SequenceStep:
        """Add a step to campaign sequence."""
        step = SequenceStep(
            campaign_id=campaign_id,
            step_order=step_order,
            subject=subject,
            body=body,
            delay_days=delay_days
        )
        
        self.db.add(step)
        await self.db.commit()
        await self.db.refresh(step)
        return step
    
    async def update_step(self, step_id: int, **kwargs) -> Optional[SequenceStep]:
        """Update a sequence step."""
        result = await self.db.execute(
            select(SequenceStep)
            .options(selectinload(SequenceStep.variants))
            .where(SequenceStep.id == step_id)
        )
        step = result.scalar_one_or_none()
        
        if not step:
            return None
        
        for key, value in kwargs.items():
            if hasattr(step, key):
                setattr(step, key, value)
        
        await self.db.commit()
        await self.db.refresh(step)
        return step
    
    async def delete_step(self, step_id: int) -> bool:
        """Delete a sequence step."""
        result = await self.db.execute(
            delete(SequenceStep).where(SequenceStep.id == step_id)
        )
        await self.db.commit()
        return result.rowcount > 0
    
    async def get_stats(self, campaign_id: int) -> dict:
        """Get detailed statistics for a campaign."""
        campaign = await self.get(campaign_id)
        if not campaign:
            return {}
        
        # Get enrollment stats
        enrollment_result = await self.db.execute(
            select(
                func.count(Enrollment.id).label('total'),
                func.sum(case((Enrollment.status == EnrollmentStatus.PENDING, 1), else_=0)).label('pending'),
                func.sum(case((Enrollment.status == EnrollmentStatus.IN_PROGRESS, 1), else_=0)).label('in_progress'),
                func.sum(case((Enrollment.status == EnrollmentStatus.COMPLETED, 1), else_=0)).label('completed'),
                func.sum(case((Enrollment.status == EnrollmentStatus.REPLIED, 1), else_=0)).label('replied'),
                func.sum(case((Enrollment.status == EnrollmentStatus.BOUNCED, 1), else_=0)).label('bounced'),
                func.sum(case((Enrollment.status == EnrollmentStatus.UNSUBSCRIBED, 1), else_=0)).label('unsubscribed')
            )
            .where(Enrollment.campaign_id == campaign_id)
        )
        e_row = enrollment_result.one()
        
        # Get send stats
        send_result = await self.db.execute(
            select(
                func.count(SentEmail.id).label('sent'),
                func.sum(case((SentEmail.opened == True, 1), else_=0)).label('opened'),
                func.sum(case((SentEmail.clicked == True, 1), else_=0)).label('clicked'),
                func.sum(case((SentEmail.replied == True, 1), else_=0)).label('replied'),
                func.sum(case((SentEmail.bounced == True, 1), else_=0)).label('bounced')
            )
            .join(Enrollment)
            .where(Enrollment.campaign_id == campaign_id)
        )
        s_row = send_result.one()
        
        total_sent = s_row.sent or 0
        
        return {
            'campaign_id': campaign_id,
            'name': campaign.name,
            'status': campaign.status.value,
            'enrollments': {
                'total': e_row.total or 0,
                'pending': e_row.pending or 0,
                'in_progress': e_row.in_progress or 0,
                'completed': e_row.completed or 0,
                'replied': e_row.replied or 0,
                'bounced': e_row.bounced or 0,
                'unsubscribed': e_row.unsubscribed or 0
            },
            'emails': {
                'sent': total_sent,
                'opened': s_row.opened or 0,
                'clicked': s_row.clicked or 0,
                'replied': s_row.replied or 0,
                'bounced': s_row.bounced or 0
            },
            'rates': {
                'open_rate': round((s_row.opened or 0) / total_sent * 100, 2) if total_sent else 0,
                'click_rate': round((s_row.clicked or 0) / total_sent * 100, 2) if total_sent else 0,
                'reply_rate': round((s_row.replied or 0) / total_sent * 100, 2) if total_sent else 0,
                'bounce_rate': round((s_row.bounced or 0) / total_sent * 100, 2) if total_sent else 0
            }
        }
