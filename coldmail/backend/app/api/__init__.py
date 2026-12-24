from .accounts import router as accounts_router
from .campaigns import router as campaigns_router
from .contacts import router as contacts_router
from .tracking import router as tracking_router
from .warmup import router as warmup_router
from .ab_testing import router as ab_testing_router
from .inbox import router as inbox_router
from .scraper import scraper_router

__all__ = [
    "accounts_router",
    "campaigns_router",
    "contacts_router",
    "tracking_router",
    "warmup_router",
    "ab_testing_router",
    "inbox_router",
    "scraper_router",
]


