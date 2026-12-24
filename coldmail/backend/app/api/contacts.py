"""Contact API routes."""
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from ..core.database import get_db
from ..services import ContactService
from .schemas import (
    ContactCreate, ContactUpdate, ContactResponse,
    CSVImportResponse
)

router = APIRouter(prefix="/contacts", tags=["contacts"])


@router.post("", response_model=ContactResponse, status_code=status.HTTP_201_CREATED)
async def create_contact(
    data: ContactCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new contact."""
    service = ContactService(db)
    
    # Check if exists
    existing = await service.get_by_email(data.email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Contact with email {data.email} already exists"
        )
    
    contact = await service.create(**data.model_dump())
    return contact


@router.get("", response_model=List[ContactResponse])
async def list_contacts(
    skip: int = 0,
    limit: int = 100,
    search: str = None,
    db: AsyncSession = Depends(get_db)
):
    """List contacts with optional search."""
    service = ContactService(db)
    return await service.list_all(skip=skip, limit=limit, search=search)


@router.get("/count")
async def get_contact_count(db: AsyncSession = Depends(get_db)):
    """Get total contact count."""
    service = ContactService(db)
    count = await service.get_count()
    return {"count": count}


@router.get("/{contact_id}", response_model=ContactResponse)
async def get_contact(
    contact_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get contact by ID."""
    service = ContactService(db)
    contact = await service.get(contact_id)
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")
    return contact


@router.patch("/{contact_id}", response_model=ContactResponse)
async def update_contact(
    contact_id: int,
    data: ContactUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update contact info."""
    service = ContactService(db)
    contact = await service.update(
        contact_id,
        **data.model_dump(exclude_unset=True)
    )
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")
    return contact


@router.delete("/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_contact(
    contact_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Delete a contact."""
    service = ContactService(db)
    deleted = await service.delete(contact_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Contact not found")


@router.post("/{contact_id}/unsubscribe", response_model=ContactResponse)
async def unsubscribe_contact(
    contact_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Mark contact as unsubscribed."""
    service = ContactService(db)
    contact = await service.unsubscribe(contact_id)
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")
    return contact


@router.post("/{contact_id}/enroll/{campaign_id}")
async def enroll_contact(
    contact_id: int,
    campaign_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Enroll contact in a campaign."""
    service = ContactService(db)
    enrollment = await service.enroll_in_campaign(contact_id, campaign_id)
    if not enrollment:
        raise HTTPException(
            status_code=400,
            detail="Could not enroll contact (may be unsubscribed or already enrolled)"
        )
    return {"message": "Contact enrolled", "enrollment_id": enrollment.id}


@router.post("/import/{campaign_id}", response_model=CSVImportResponse)
async def import_contacts_csv(
    campaign_id: int,
    file: UploadFile = File(...),
    email_col: str = Form(default="email"),
    first_name_col: str = Form(default="first_name"),
    last_name_col: str = Form(default="last_name"),
    company_col: str = Form(default="company_name"),
    phone_col: str = Form(default="phone"),
    db: AsyncSession = Depends(get_db)
):
    """Import contacts from CSV and enroll in campaign."""
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="File must be a CSV")
    
    content = await file.read()
    csv_content = content.decode('utf-8')
    
    column_mapping = {
        'email': email_col,
        'first_name': first_name_col,
        'last_name': last_name_col,
        'company_name': company_col,
        'phone': phone_col
    }
    
    service = ContactService(db)
    result = await service.import_csv(
        campaign_id=campaign_id,
        csv_content=csv_content,
        column_mapping=column_mapping
    )
    
    return result


# === Email Verification Endpoints ===

@router.post("/verify")
async def verify_email(email: str):
    """
    Verify a single email address.
    
    Returns status: valid, invalid, risky (catch-all), disposable, or unknown.
    """
    from ..services.email_verifier import EmailVerifier
    
    verifier = EmailVerifier(verify_smtp=False)  # Fast mode: MX only
    result = await verifier.verify(email)
    
    return {
        "email": result.email,
        "status": result.status.value,
        "reason": result.reason,
        "is_catch_all": result.is_catch_all,
        "mx_records": result.mx_records
    }


@router.post("/verify/deep")
async def verify_email_deep(email: str):
    """
    Deep verify with SMTP check (slower but more accurate).
    
    This actually connects to the mail server to verify mailbox exists.
    """
    from ..services.email_verifier import EmailVerifier
    
    verifier = EmailVerifier(verify_smtp=True, timeout=15.0)
    result = await verifier.verify(email)
    
    return {
        "email": result.email,
        "status": result.status.value,
        "reason": result.reason,
        "is_catch_all": result.is_catch_all,
        "mx_records": result.mx_records
    }


@router.post("/verify/batch")
async def verify_batch(emails: list[str]):
    """
    Verify multiple emails at once (max 50).
    
    Uses MX verification only for speed.
    """
    if len(emails) > 50:
        raise HTTPException(
            status_code=400,
            detail="Maximum 50 emails per batch"
        )
    
    from ..services.email_verifier import EmailVerifier
    
    verifier = EmailVerifier(verify_smtp=False)
    results = await verifier.verify_batch(emails, concurrency=10)
    
    return {
        "total": len(results),
        "valid": sum(1 for r in results if r.status.value == 'valid'),
        "invalid": sum(1 for r in results if r.status.value == 'invalid'),
        "risky": sum(1 for r in results if r.status.value == 'risky'),
        "results": [
            {
                "email": r.email,
                "status": r.status.value,
                "reason": r.reason
            }
            for r in results
        ]
    }


@router.post("/{contact_id}/verify")
async def verify_contact(
    contact_id: int,
    deep: bool = False,
    db: AsyncSession = Depends(get_db)
):
    """Verify a contact's email and update their record."""
    from ..services.email_verifier import EmailVerifier
    from ..models import Contact
    from sqlalchemy import select
    
    # Get contact
    result = await db.execute(select(Contact).where(Contact.id == contact_id))
    contact = result.scalar_one_or_none()
    
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")
    
    # Verify
    verifier = EmailVerifier(verify_smtp=deep)
    verification = await verifier.verify(contact.email)
    
    # Update contact's custom fields with verification status
    if contact.custom_fields is None:
        contact.custom_fields = {}
    
    contact.custom_fields['email_status'] = verification.status.value
    contact.custom_fields['email_verified_at'] = verification.verified_at.isoformat()
    
    await db.commit()
    
    return {
        "contact_id": contact_id,
        "email": contact.email,
        "status": verification.status.value,
        "reason": verification.reason
    }
