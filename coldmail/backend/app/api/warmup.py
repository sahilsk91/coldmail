"""Warmup API endpoints."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timezone, timedelta

from ..core.database import get_db
from ..models import Account, AccountStatus, WarmupStats
from ..services.warmup_network import WarmupNetworkService

router = APIRouter(prefix="/warmup", tags=["warmup"])


class WarmupToggleRequest(BaseModel):
    enabled: bool


class AccountWarmupStats(BaseModel):
    id: int
    email: str
    name: Optional[str]
    warmup_pool_enabled: bool
    warmup_day: int
    reputation_score: float
    status: str
    sent_24h: int = 0
    received_24h: int = 0
    inbox_rate: float = 0.0


class WarmupOverview(BaseModel):
    accounts_in_pool: int
    total_accounts: int
    emails_sent_24h: int
    emails_received_24h: int
    overall_inbox_rate: float
    overall_spam_rate: float
    accounts: List[AccountWarmupStats]


@router.get("/overview", response_model=WarmupOverview)
async def get_warmup_overview(db: AsyncSession = Depends(get_db)):
    """Get warmup network overview with all accounts and stats."""
    service = WarmupNetworkService(db)
    
    # Get all accounts
    result = await db.execute(select(Account))
    all_accounts = result.scalars().all()
    
    # Get warmup pool accounts
    warmup_accounts = [a for a in all_accounts if a.warmup_pool_enabled]
    
    # Get last 24h stats
    yesterday = datetime.now(timezone.utc) - timedelta(days=1)
    
    account_stats = []
    total_sent = 0
    total_received = 0
    total_inbox = 0
    total_spam = 0
    
    for account in all_accounts:
        # Get stats for this account
        stats_result = await db.execute(
            select(WarmupStats).where(
                and_(
                    WarmupStats.account_id == account.id,
                    WarmupStats.date >= yesterday
                )
            )
        )
        stats_list = stats_result.scalars().all()
        
        sent = sum(s.sent_count for s in stats_list)
        received = sum(s.received_count for s in stats_list)
        inbox = sum(s.inbox_count for s in stats_list)
        spam = sum(s.spam_count for s in stats_list)
        
        total_sent += sent
        total_received += received
        total_inbox += inbox
        total_spam += spam
        
        inbox_rate = (inbox / (inbox + spam) * 100) if (inbox + spam) > 0 else 0
        
        account_stats.append(AccountWarmupStats(
            id=account.id,
            email=account.email,
            name=account.name,
            warmup_pool_enabled=account.warmup_pool_enabled,
            warmup_day=account.warmup_day,
            reputation_score=round(account.warmup_reputation_score, 1),
            status=account.status.value,
            sent_24h=sent,
            received_24h=received,
            inbox_rate=round(inbox_rate, 1)
        ))
    
    total_placement = total_inbox + total_spam
    overall_inbox_rate = (total_inbox / total_placement * 100) if total_placement > 0 else 0
    
    return WarmupOverview(
        accounts_in_pool=len(warmup_accounts),
        total_accounts=len(all_accounts),
        emails_sent_24h=total_sent,
        emails_received_24h=total_received,
        overall_inbox_rate=round(overall_inbox_rate, 1),
        overall_spam_rate=round(100 - overall_inbox_rate, 1) if total_placement > 0 else 0,
        accounts=account_stats
    )


@router.post("/toggle/{account_id}")
async def toggle_warmup(
    account_id: int,
    request: WarmupToggleRequest,
    db: AsyncSession = Depends(get_db)
):
    """Enable or disable warmup pool for an account."""
    result = await db.execute(select(Account).where(Account.id == account_id))
    account = result.scalar_one_or_none()
    
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    
    account.warmup_pool_enabled = request.enabled
    
    # If enabling warmup, set status to warming and reset warmup day
    if request.enabled:
        account.warmup_enabled = True
        account.warmup_started_at = datetime.now(timezone.utc)
        account.warmup_day = 0
        account.status = AccountStatus.WARMING
    
    await db.commit()
    
    return {
        "success": True,
        "account_id": account_id,
        "warmup_pool_enabled": account.warmup_pool_enabled
    }


@router.post("/run")
async def run_warmup_cycle(db: AsyncSession = Depends(get_db)):
    """Manually trigger a warmup cycle (for testing)."""
    service = WarmupNetworkService(db)
    result = await service.run_warmup_cycle()
    return result


@router.get("/stats/{account_id}")
async def get_account_warmup_stats(
    account_id: int,
    days: int = 7,
    db: AsyncSession = Depends(get_db)
):
    """Get detailed warmup stats for a specific account."""
    result = await db.execute(select(Account).where(Account.id == account_id))
    account = result.scalar_one_or_none()
    
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    
    # Get stats for last N days
    start_date = datetime.now(timezone.utc) - timedelta(days=days)
    
    stats_result = await db.execute(
        select(WarmupStats)
        .where(
            and_(
                WarmupStats.account_id == account_id,
                WarmupStats.date >= start_date
            )
        )
        .order_by(WarmupStats.date.asc())
    )
    stats_list = stats_result.scalars().all()
    
    return {
        "account": {
            "id": account.id,
            "email": account.email,
            "reputation_score": round(account.warmup_reputation_score, 1),
            "warmup_day": account.warmup_day,
            "warmup_pool_enabled": account.warmup_pool_enabled
        },
        "daily_stats": [
            {
                "date": s.date.isoformat(),
                "sent": s.sent_count,
                "received": s.received_count,
                "inbox": s.inbox_count,
                "spam": s.spam_count,
                "deliverability_rate": round(s.deliverability_rate, 1),
                "reputation_score": round(s.reputation_score, 1)
            }
            for s in stats_list
        ]
    }
