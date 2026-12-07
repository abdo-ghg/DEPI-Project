"""System health and AI provider status endpoints."""

from fastapi import APIRouter

from src.agents.gemini_provider import GeminiProvider

router = APIRouter(tags=["system"])


@router.get("/health")
def health():
    """Liveness check for load balancers and UI status badges."""
    return {"status": "ok"}


@router.get("/api/provider-status")
def get_provider_status():
    """Report active AI provider mode without ever exposing API keys."""
    gem = GeminiProvider()
    return {
        "mode": "gemini" if gem.is_configured else "offline_deterministic",
        "gemini_configured": gem.is_configured,
        "model": gem.model if gem.is_configured else None,
    }
