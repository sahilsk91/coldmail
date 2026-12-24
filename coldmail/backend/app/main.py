"""Main FastAPI application."""
import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from .core import settings, init_db, async_session
from .api import accounts_router, campaigns_router, contacts_router, tracking_router, warmup_router, ab_testing_router, inbox_router, scraper_router
from .services import SendScheduler, ReplyDetector, BounceDetector
from .services.warmup_network import WarmupNetworkService


# Background scheduler
scheduler = AsyncIOScheduler()


async def process_email_queue():
    """Background task to process email queue."""
    async with async_session() as db:
        scheduler_service = SendScheduler(db)
        stats = await scheduler_service.process_queue()
        if stats['sent'] > 0:
            print(f"[{datetime.now()}] Sent {stats['sent']} emails, {stats['errors']} errors")


async def check_replies():
    """Background task to check for replies."""
    async with async_session() as db:
        detector = ReplyDetector(db)
        stats = await detector.check_all_accounts()
        if stats['replies_found'] > 0:
            print(f"[{datetime.now()}] Found {stats['replies_found']} replies")


async def check_bounces():
    """Background task to check for bounces."""
    async with async_session() as db:
        detector = BounceDetector(db)
        stats = await detector.check_bounces_for_all_accounts()
        if stats['bounces_found'] > 0:
            print(f"[{datetime.now()}] Found {stats['bounces_found']} bounces")


async def run_warmup():
    """Background task to run warmup network."""
    async with async_session() as db:
        service = WarmupNetworkService(db)
        stats = await service.run_warmup_cycle()
        if stats.get('emails_sent', 0) > 0:
            print(f"[Warmup] Sent {stats['emails_sent']} warmup emails")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    # Startup
    await init_db()
    
    # Schedule background jobs
    scheduler.add_job(process_email_queue, 'interval', seconds=60, id='email_queue')
    scheduler.add_job(check_replies, 'interval', minutes=5, id='reply_check')
    scheduler.add_job(run_warmup, 'interval', minutes=30, id='warmup_cycle')  # Run warmup every 30 min
    scheduler.start()
    
    print(f"🚀 ColdMail started - {settings.app_name}")
    print(f"📧 Tracking domain: {settings.tracking_domain}")
    
    yield
    
    # Shutdown
    scheduler.shutdown()
    print("👋 ColdMail shutdown")


# Create FastAPI app
app = FastAPI(
    title="ColdMail",
    description="Cold email outreach system - Self-hosted Instantly.ai clone",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(accounts_router, prefix="/api")
app.include_router(campaigns_router, prefix="/api")
app.include_router(contacts_router, prefix="/api")
app.include_router(warmup_router, prefix="/api")
app.include_router(ab_testing_router, prefix="/api")  # A/B testing endpoints
app.include_router(inbox_router, prefix="/api")  # Inbox/chat interface
app.include_router(tracking_router)  # No prefix - tracking links should be short


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "version": "1.0.0"
    }


@app.get("/api/dashboard")
async def get_dashboard():
    """Get dashboard statistics."""
    from .services import AccountService, ContactService
    from .models import Campaign, CampaignStatus, SentEmail
    from sqlalchemy import select, func, case
    
    async with async_session() as db:
        # Account stats
        account_service = AccountService(db)
        account_stats = await account_service.get_stats()
        
        # Contact count
        contact_service = ContactService(db)
        contacts_total = await contact_service.get_count()
        
        # Campaign counts
        campaign_result = await db.execute(
            select(
                func.count(Campaign.id).label('total'),
                func.sum(case((Campaign.status == CampaignStatus.ACTIVE, 1), else_=0)).label('active'),
                func.sum(case((Campaign.status == CampaignStatus.DRAFT, 1), else_=0)).label('draft'),
                func.sum(case((Campaign.status == CampaignStatus.PAUSED, 1), else_=0)).label('paused'),
            )
        )
        c_row = campaign_result.one()
        
        # Email stats
        email_result = await db.execute(
            select(
                func.count(SentEmail.id).label('total'),
                func.sum(case((SentEmail.opened == True, 1), else_=0)).label('opened'),
                func.sum(case((SentEmail.replied == True, 1), else_=0)).label('replied'),
            )
        )
        e_row = email_result.one()
        
        total_sent = e_row.total or 0
        
        return {
            "accounts": account_stats,
            "campaigns": {
                "total": c_row.total or 0,
                "active": c_row.active or 0,
                "draft": c_row.draft or 0,
                "paused": c_row.paused or 0
            },
            "contacts_total": contacts_total,
            "emails_sent_today": account_stats['sent_today'],
            "emails_sent_total": total_sent,
            "open_rate": round((e_row.opened or 0) / total_sent * 100, 2) if total_sent else 0,
            "reply_rate": round((e_row.replied or 0) / total_sent * 100, 2) if total_sent else 0
        }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
