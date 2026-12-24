from typing import List
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.services.lead_scraper import LeadScraper, ScrapeResult
from pydantic import BaseModel

router = APIRouter()
scraper_router = router

class ScrapeRequest(BaseModel):
    keyword: str
    limit: int = 5

@router.post("/run", response_model=List[ScrapeResult])
async def run_scraper(
    request: ScrapeRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Run the automated dorking and scraping system.
    WARNING: This uses simulated Google searches which may be blocked.
    """
    scraper = LeadScraper()
    try:
        results = await scraper.dork_and_scrape(request.keyword, request.limit)
        await scraper.close()
        return results
    except Exception as e:
        await scraper.close()
        raise HTTPException(status_code=500, detail=str(e))
