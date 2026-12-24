"""Campaign API routes."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from ..core.database import get_db
from ..services import CampaignService
from .schemas import (
    CampaignCreate, CampaignUpdate, CampaignResponse,
    SequenceStepCreate, SequenceStepUpdate, SequenceStepResponse,
    CampaignStats
)

router = APIRouter(prefix="/campaigns", tags=["campaigns"])


@router.post("", response_model=CampaignResponse, status_code=status.HTTP_201_CREATED)
async def create_campaign(
    data: CampaignCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new campaign."""
    service = CampaignService(db)
    campaign = await service.create(**data.model_dump())
    return campaign


@router.get("", response_model=List[CampaignResponse])
async def list_campaigns(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db)
):
    """List all campaigns."""
    service = CampaignService(db)
    return await service.list_all(skip=skip, limit=limit)


@router.get("/{campaign_id}", response_model=CampaignResponse)
async def get_campaign(
    campaign_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get campaign by ID."""
    service = CampaignService(db)
    campaign = await service.get(campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return campaign


@router.patch("/{campaign_id}", response_model=CampaignResponse)
async def update_campaign(
    campaign_id: int,
    data: CampaignUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update campaign settings."""
    service = CampaignService(db)
    campaign = await service.update(
        campaign_id,
        **data.model_dump(exclude_unset=True)
    )
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return campaign


@router.delete("/{campaign_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_campaign(
    campaign_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Delete a campaign."""
    service = CampaignService(db)
    deleted = await service.delete(campaign_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Campaign not found")


@router.get("/{campaign_id}/stats", response_model=CampaignStats)
async def get_campaign_stats(
    campaign_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get detailed campaign statistics."""
    service = CampaignService(db)
    stats = await service.get_stats(campaign_id)
    if not stats:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return stats


@router.post("/{campaign_id}/start", response_model=CampaignResponse)
async def start_campaign(
    campaign_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Start a campaign."""
    service = CampaignService(db)
    try:
        campaign = await service.start(campaign_id)
        if not campaign:
            raise HTTPException(status_code=404, detail="Campaign not found")
        return campaign
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{campaign_id}/pause", response_model=CampaignResponse)
async def pause_campaign(
    campaign_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Pause a campaign."""
    service = CampaignService(db)
    campaign = await service.pause(campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return campaign


# === Sequence Steps ===

@router.post("/{campaign_id}/steps", response_model=SequenceStepResponse, status_code=status.HTTP_201_CREATED)
async def add_step(
    campaign_id: int,
    data: SequenceStepCreate,
    db: AsyncSession = Depends(get_db)
):
    """Add a step to campaign sequence."""
    service = CampaignService(db)
    
    # Check campaign exists
    campaign = await service.get(campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    step = await service.add_step(
        campaign_id=campaign_id,
        **data.model_dump()
    )
    return step


@router.patch("/steps/{step_id}", response_model=SequenceStepResponse)
async def update_step(
    step_id: int,
    data: SequenceStepUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update a sequence step."""
    service = CampaignService(db)
    step = await service.update_step(
        step_id,
        **data.model_dump(exclude_unset=True)
    )
    if not step:
        raise HTTPException(status_code=404, detail="Step not found")
    return step


@router.delete("/steps/{step_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_step(
    step_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Delete a sequence step."""
    service = CampaignService(db)
    deleted = await service.delete_step(step_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Step not found")
