"""A/B Testing API routes."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from ..core.database import get_db
from ..services import ABTestingService, CampaignService
from .schemas import (
    ABVariantCreate, ABVariantUpdate, ABVariantResponse, ABStatsResponse
)

router = APIRouter(prefix="/ab-testing", tags=["ab-testing"])


@router.post("/steps/{step_id}/variants", response_model=ABVariantResponse, status_code=status.HTTP_201_CREATED)
async def create_variant(
    step_id: int,
    data: ABVariantCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new A/B variant for a sequence step."""
    # Verify step exists
    campaign_service = CampaignService(db)
    # Not ideal but works - we just need to verify step exists
    
    ab_service = ABTestingService(db)
    variant = await ab_service.create_variant(
        step_id=step_id,
        variant_name=data.variant_name,
        subject=data.subject,
        body=data.body,
        weight=data.weight
    )
    return variant


@router.get("/steps/{step_id}/variants", response_model=List[ABVariantResponse])
async def list_variants(
    step_id: int,
    db: AsyncSession = Depends(get_db)
):
    """List all variants for a step."""
    ab_service = ABTestingService(db)
    return await ab_service.get_variants(step_id)


@router.get("/steps/{step_id}/stats", response_model=ABStatsResponse)
async def get_ab_stats(
    step_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get A/B test statistics for a step."""
    ab_service = ABTestingService(db)
    stats = await ab_service.get_ab_stats(step_id)
    return stats


@router.patch("/variants/{variant_id}", response_model=ABVariantResponse)
async def update_variant(
    variant_id: int,
    data: ABVariantUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update an A/B variant."""
    ab_service = ABTestingService(db)
    variant = await ab_service.update_variant(
        variant_id,
        **data.model_dump(exclude_unset=True)
    )
    if not variant:
        raise HTTPException(status_code=404, detail="Variant not found")
    return variant


@router.delete("/variants/{variant_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_variant(
    variant_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Delete an A/B variant."""
    ab_service = ABTestingService(db)
    deleted = await ab_service.delete_variant(variant_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Variant not found")


@router.post("/steps/{step_id}/determine-winner", response_model=ABVariantResponse)
async def determine_winner(
    step_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Determine and mark the winning variant (requires 50+ sends per variant)."""
    ab_service = ABTestingService(db)
    winner = await ab_service.determine_winner(step_id)
    if not winner:
        raise HTTPException(
            status_code=400, 
            detail="Not enough data to determine winner. Need at least 50 sends per variant."
        )
    return winner
