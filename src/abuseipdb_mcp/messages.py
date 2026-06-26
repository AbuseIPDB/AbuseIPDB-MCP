"""User-facing upsell / rate-limit / subscription notices.

Centralized so new message types (and later per-account-tier wording) can be
added without touching the client or tool layers.
"""

from __future__ import annotations

UPGRADE_URL = "https://www.abuseipdb.com/pricing"


def approaching_limit(remaining: int) -> str:
    return (
        f"You have {remaining} AbuseIPDB checks left on your plan today. "
        f"For more, upgrade your plan: {UPGRADE_URL}"
    )


def limit_reached() -> str:
    return (
        "You have reached your AbuseIPDB check limit for your plan. "
        f"Quotas reset at midnight UTC. For more checks, upgrade your plan: {UPGRADE_URL}"
    )


def subscription_lapsed() -> str:
    return (
        "Your AbuseIPDB subscription appears inactive, or this feature needs a higher "
        f"plan. Renew or upgrade your plan: {UPGRADE_URL}"
    )
