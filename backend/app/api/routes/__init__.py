"""Route modules for IP-SAKTI Sahayak backend."""
from .admin import router as admin_router
from .answer import router as answer_router
from .auth import router as auth_router
from .classify import router as classify_router
from .health import router as health_router
from .referral import router as referral_router
from .sources import router as sources_router

__all__ = [
    "admin_router",
    "answer_router",
    "auth_router",
    "classify_router",
    "health_router",
    "referral_router",
    "sources_router",
]
