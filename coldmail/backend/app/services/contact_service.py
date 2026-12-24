"""Contact management and CSV import service."""
import csv
import io
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any

from sqlalchemy import select, update, delete, func, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Contact, Enrollment, EnrollmentStatus, Campaign


class ContactService:
    """Manage contacts."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create(
        self,
        email: str,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None,
        company_name: Optional[str] = None,
        phone: Optional[str] = None,
        custom_fields: Optional[Dict[str, Any]] = None
    ) -> Contact:
        """Create a new contact."""
        contact = Contact(
            email=email.lower().strip(),
            first_name=first_name,
            last_name=last_name,
            company_name=company_name,
            phone=phone,
            custom_fields=custom_fields or {}
        )
        
        self.db.add(contact)
        await self.db.commit()
        await self.db.refresh(contact)
        return contact
    
    async def get(self, contact_id: int) -> Optional[Contact]:
        """Get contact by ID."""
        result = await self.db.execute(
            select(Contact).where(Contact.id == contact_id)
        )
        return result.scalar_one_or_none()
    
    async def get_by_email(self, email: str) -> Optional[Contact]:
        """Get contact by email."""
        result = await self.db.execute(
            select(Contact).where(Contact.email == email.lower().strip())
        )
        return result.scalar_one_or_none()
    
    async def list_all(
        self, 
        skip: int = 0, 
        limit: int = 100,
        search: Optional[str] = None
    ) -> List[Contact]:
        """List all contacts with optional search."""
        query = select(Contact)
        
        if search:
            search_term = f"%{search}%"
            query = query.where(
                or_(
                    Contact.email.ilike(search_term),
                    Contact.first_name.ilike(search_term),
                    Contact.last_name.ilike(search_term),
                    Contact.company_name.ilike(search_term)
                )
            )
        
        query = query.order_by(Contact.created_at.desc()).offset(skip).limit(limit)
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def update(self, contact_id: int, **kwargs) -> Optional[Contact]:
        """Update contact fields."""
        contact = await self.get(contact_id)
        if not contact:
            return None
        
        # Handle email normalization
        if 'email' in kwargs:
            kwargs['email'] = kwargs['email'].lower().strip()
        
        for key, value in kwargs.items():
            if hasattr(contact, key):
                setattr(contact, key, value)
        
        await self.db.commit()
        await self.db.refresh(contact)
        return contact
    
    async def delete(self, contact_id: int) -> bool:
        """Delete a contact."""
        result = await self.db.execute(
            delete(Contact).where(Contact.id == contact_id)
        )
        await self.db.commit()
        return result.rowcount > 0
    
    async def unsubscribe(self, contact_id: int) -> Optional[Contact]:
        """Mark contact as unsubscribed."""
        contact = await self.get(contact_id)
        if not contact:
            return None
        
        contact.is_unsubscribed = True
        contact.unsubscribed_at = datetime.now(timezone.utc)
        
        # Cancel all active enrollments
        await self.db.execute(
            update(Enrollment)
            .where(
                and_(
                    Enrollment.contact_id == contact_id,
                    Enrollment.status.in_([EnrollmentStatus.PENDING, EnrollmentStatus.IN_PROGRESS])
                )
            )
            .values(status=EnrollmentStatus.UNSUBSCRIBED)
        )
        
        await self.db.commit()
        await self.db.refresh(contact)
        return contact
    
    async def import_csv(
        self,
        campaign_id: int,
        csv_content: str,
        column_mapping: Dict[str, str]
    ) -> dict:
        """
        Import contacts from CSV and enroll in campaign.
        
        column_mapping example:
        {
            'email': 'Email Address',
            'first_name': 'First Name',
            'company_name': 'Company'
        }
        """
        stats = {
            'total_rows': 0,
            'created': 0,
            'existing': 0,
            'enrolled': 0,
            'skipped': 0,
            'errors': []
        }
        
        # Parse CSV
        reader = csv.DictReader(io.StringIO(csv_content))
        
        for row in reader:
            stats['total_rows'] += 1
            
            # Get email
            email_col = column_mapping.get('email', 'email')
            email = row.get(email_col, '').lower().strip()
            
            if not email or '@' not in email:
                stats['skipped'] += 1
                continue
            
            try:
                # Check if contact exists
                contact = await self.get_by_email(email)
                
                if not contact:
                    # Create new contact
                    first_name = row.get(column_mapping.get('first_name', 'first_name'), '')
                    last_name = row.get(column_mapping.get('last_name', 'last_name'), '')
                    company_name = row.get(column_mapping.get('company_name', 'company_name'), '')
                    phone = row.get(column_mapping.get('phone', 'phone'), '')
                    
                    # Collect custom fields
                    custom_fields = {}
                    for key, col_name in column_mapping.items():
                        if key.startswith('custom_'):
                            custom_fields[key[7:]] = row.get(col_name, '')
                    
                    contact = await self.create(
                        email=email,
                        first_name=first_name or None,
                        last_name=last_name or None,
                        company_name=company_name or None,
                        phone=phone or None,
                        custom_fields=custom_fields if custom_fields else None
                    )
                    stats['created'] += 1
                else:
                    stats['existing'] += 1
                
                # Skip if unsubscribed
                if contact.is_unsubscribed:
                    stats['skipped'] += 1
                    continue
                
                # Check if already enrolled
                existing_enrollment = await self.db.execute(
                    select(Enrollment).where(
                        and_(
                            Enrollment.campaign_id == campaign_id,
                            Enrollment.contact_id == contact.id
                        )
                    )
                )
                
                if existing_enrollment.scalar_one_or_none():
                    continue  # Already enrolled
                
                # Check campaign status
                campaign_result = await self.db.execute(
                    select(Campaign).where(Campaign.id == campaign_id)
                )
                campaign = campaign_result.scalar_one_or_none()
                
                initial_status = EnrollmentStatus.PENDING
                next_send = None
                
                if campaign and campaign.status == CampaignStatus.ACTIVE:
                    initial_status = EnrollmentStatus.IN_PROGRESS
                    next_send = datetime.now(timezone.utc)
                
                # Enroll in campaign
                enrollment = Enrollment(
                    campaign_id=campaign_id,
                    contact_id=contact.id,
                    status=initial_status,
                    next_send_at=next_send
                )
                self.db.add(enrollment)
                stats['enrolled'] += 1
                
            except Exception as e:
                stats['errors'].append(f"Row {stats['total_rows']}: {str(e)}")
        
        await self.db.commit()
        return stats
    
    async def enroll_in_campaign(
        self,
        contact_id: int,
        campaign_id: int
    ) -> Optional[Enrollment]:
        """Enroll a single contact in a campaign."""
        contact = await self.get(contact_id)
        if not contact or contact.is_unsubscribed:
            return None
        
        # Check if already enrolled
        existing = await self.db.execute(
            select(Enrollment).where(
                and_(
                    Enrollment.campaign_id == campaign_id,
                    Enrollment.contact_id == contact_id
                )
            )
        )
        
        if existing.scalar_one_or_none():
            return None  # Already enrolled
        
        # Check campaign status
        campaign_result = await self.db.execute(
            select(Campaign).where(Campaign.id == campaign_id)
        )
        campaign = campaign_result.scalar_one_or_none()
        
        initial_status = EnrollmentStatus.PENDING
        next_send = None
        
        if campaign and campaign.status == CampaignStatus.ACTIVE:
            initial_status = EnrollmentStatus.IN_PROGRESS
            next_send = datetime.now(timezone.utc)
        
        enrollment = Enrollment(
            campaign_id=campaign_id,
            contact_id=contact_id,
            status=initial_status,
            next_send_at=next_send
        )
        
        self.db.add(enrollment)
        await self.db.commit()
        await self.db.refresh(enrollment)
        return enrollment
    
    async def get_count(self) -> int:
        """Get total contact count."""
        result = await self.db.execute(select(func.count(Contact.id)))
        return result.scalar() or 0
