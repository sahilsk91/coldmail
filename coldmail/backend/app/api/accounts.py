"""Account API routes."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from ..core.database import get_db
from ..services import AccountService
from .schemas import (
    AccountCreate, AccountUpdate, AccountResponse, 
    AccountStats, AccountTestResult
)

router = APIRouter(prefix="/accounts", tags=["accounts"])


@router.post("", response_model=AccountResponse, status_code=status.HTTP_201_CREATED)
async def create_account(
    data: AccountCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new email account."""
    service = AccountService(db)
    
    # Check if account exists
    existing = await service.get_by_email(data.email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Account with email {data.email} already exists"
        )
    
    account = await service.create(
        email=data.email,
        name=data.name,
        smtp_host=data.smtp_host,
        smtp_port=data.smtp_port,
        smtp_user=data.smtp_user,
        smtp_password=data.smtp_password,
        smtp_use_tls=data.smtp_use_tls,
        imap_host=data.imap_host,
        imap_port=data.imap_port,
        imap_password=data.imap_password,
        daily_limit=data.daily_limit,
        enable_warmup=data.enable_warmup
    )
    
    return account


@router.get("", response_model=List[AccountResponse])
async def list_accounts(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db)
):
    """List all email accounts."""
    service = AccountService(db)
    return await service.list_all(skip=skip, limit=limit)


@router.get("/stats", response_model=AccountStats)
async def get_account_stats(db: AsyncSession = Depends(get_db)):
    """Get overall account statistics."""
    service = AccountService(db)
    return await service.get_stats()


@router.get("/{account_id}", response_model=AccountResponse)
async def get_account(
    account_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get account by ID."""
    service = AccountService(db)
    account = await service.get(account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    return account


@router.patch("/{account_id}", response_model=AccountResponse)
async def update_account(
    account_id: int,
    data: AccountUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update account settings."""
    service = AccountService(db)
    account = await service.update(
        account_id,
        **data.model_dump(exclude_unset=True)
    )
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    return account


@router.delete("/{account_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_account(
    account_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Delete an account."""
    service = AccountService(db)
    deleted = await service.delete(account_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Account not found")


@router.post("/{account_id}/test-smtp", response_model=AccountTestResult)
async def test_smtp(
    account_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Test SMTP connection for an account."""
    service = AccountService(db)
    return await service.test_smtp(account_id)


@router.post("/{account_id}/test-imap", response_model=AccountTestResult)
async def test_imap(
    account_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Test IMAP connection for an account."""
    service = AccountService(db)
    return await service.test_imap(account_id)


@router.post("/{account_id}/pause", response_model=AccountResponse)
async def pause_account(
    account_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Pause an account."""
    service = AccountService(db)
    account = await service.pause(account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    return account


@router.post("/{account_id}/resume", response_model=AccountResponse)
async def resume_account(
    account_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Resume a paused account."""
    service = AccountService(db)
    account = await service.resume(account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    return account
