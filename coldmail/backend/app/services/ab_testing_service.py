"""A/B Testing service for email variant management."""
import random
from typing import Optional, List
from sqlalchemy import select, update
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import ABVariant, SequenceStep, SentEmail


class ABTestingService:
    """Manage A/B testing variants and track performance."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_variant(
        self,
        step_id: int,
        variant_name: str,
        subject: str,
        body: str,
        weight: int = 50
    ) -> ABVariant:
        """Create a new A/B variant for a step."""
        variant = ABVariant(
            step_id=step_id,
            variant_name=variant_name,
            subject=subject,
            body=body,
            weight=weight
        )
        self.db.add(variant)
        await self.db.commit()
        await self.db.refresh(variant)
        return variant
    
    async def get_variants(self, step_id: int) -> List[ABVariant]:
        """Get all variants for a step."""
        result = await self.db.execute(
            select(ABVariant)
            .where(ABVariant.step_id == step_id)
            .order_by(ABVariant.variant_name)
        )
        return result.scalars().all()
    
    async def get_variant(self, variant_id: int) -> Optional[ABVariant]:
        """Get a single variant by ID."""
        result = await self.db.execute(
            select(ABVariant).where(ABVariant.id == variant_id)
        )
        return result.scalar_one_or_none()
    
    async def update_variant(self, variant_id: int, **kwargs) -> Optional[ABVariant]:
        """Update variant fields."""
        variant = await self.get_variant(variant_id)
        if not variant:
            return None
        
        for key, value in kwargs.items():
            if hasattr(variant, key):
                setattr(variant, key, value)
        
        await self.db.commit()
        await self.db.refresh(variant)
        return variant
    
    async def delete_variant(self, variant_id: int) -> bool:
        """Delete a variant."""
        from sqlalchemy import delete
        result = await self.db.execute(
            delete(ABVariant).where(ABVariant.id == variant_id)
        )
        await self.db.commit()
        return result.rowcount > 0
    
    async def select_variant(self, step_id: int) -> Optional[ABVariant]:
        """
        Select a variant for sending based on weights (weighted random).
        Returns None if no variants exist (use step's default subject/body).
        """
        variants = await self.get_variants(step_id)
        if not variants:
            return None
        
        # Weighted random selection
        total_weight = sum(v.weight for v in variants)
        if total_weight == 0:
            return random.choice(variants)
        
        r = random.uniform(0, total_weight)
        cumulative = 0
        for variant in variants:
            cumulative += variant.weight
            if r <= cumulative:
                return variant
        
        return variants[-1]  # Fallback
    
    async def record_send(self, variant_id: int) -> None:
        """Increment send count for a variant."""
        await self.db.execute(
            update(ABVariant)
            .where(ABVariant.id == variant_id)
            .values(send_count=ABVariant.send_count + 1)
        )
        await self.db.commit()
    
    async def record_open(self, variant_id: int) -> None:
        """Increment open count for a variant."""
        await self.db.execute(
            update(ABVariant)
            .where(ABVariant.id == variant_id)
            .values(open_count=ABVariant.open_count + 1)
        )
        await self.db.commit()
    
    async def record_reply(self, variant_id: int) -> None:
        """Increment reply count for a variant."""
        await self.db.execute(
            update(ABVariant)
            .where(ABVariant.id == variant_id)
            .values(reply_count=ABVariant.reply_count + 1)
        )
        await self.db.commit()
    
    async def determine_winner(self, step_id: int) -> Optional[ABVariant]:
        """
        Determine the winning variant based on reply rate.
        Requires minimum 50 sends per variant for statistical significance.
        """
        variants = await self.get_variants(step_id)
        
        if len(variants) < 2:
            return None
        
        # Require minimum sample size
        MIN_SENDS = 50
        qualified = [v for v in variants if v.send_count >= MIN_SENDS]
        
        if len(qualified) < 2:
            return None  # Not enough data
        
        # Find winner by reply rate (primary), then open rate (secondary)
        winner = max(qualified, key=lambda v: (v.reply_rate, v.open_rate))
        
        # Mark winner
        for v in variants:
            v.is_winner = (v.id == winner.id)
        
        await self.db.commit()
        return winner
    
    async def get_ab_stats(self, step_id: int) -> dict:
        """Get A/B test statistics for a step."""
        variants = await self.get_variants(step_id)
        
        total_sent = sum(v.send_count for v in variants)
        winner = next((v for v in variants if v.is_winner), None)
        
        return {
            'step_id': step_id,
            'total_sent': total_sent,
            'variants': [
                {
                    'id': v.id,
                    'step_id': v.step_id,
                    'variant_name': v.variant_name,
                    'subject': v.subject,
                    'body': v.body,
                    'weight': v.weight,
                    'send_count': v.send_count,
                    'open_count': v.open_count,
                    'click_count': v.click_count,
                    'reply_count': v.reply_count,
                    'open_rate': v.open_rate,
                    'reply_rate': v.reply_rate,
                    'is_winner': v.is_winner,
                    'created_at': v.created_at
                }
                for v in variants
            ],
            'winner': winner.variant_name if winner else None
        }
