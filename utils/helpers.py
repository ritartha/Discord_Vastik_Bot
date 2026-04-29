"""
utils/helpers.py
────────────────
Shared utilities: embed builders, permission helpers, and
future-ready Django REST API connector stubs.
"""

from __future__ import annotations

import discord
import aiohttp
from datetime import datetime, timezone
from typing import Optional

import config


# ══════════════════════════════════════════════════════════════════════════════
# Embed Builders
# ══════════════════════════════════════════════════════════════════════════════

def build_embed(
    title: str,
    description: str = "",
    color: int = config.BRAND_COLOR,
    footer: str = "Vastik  •  Premium 3D Assets",
    thumbnail: Optional[str] = None,
    image: Optional[str] = None,
    fields: Optional[list[dict]] = None,
    timestamp: bool = True,
) -> discord.Embed:
    """
    Central embed factory used by every cog.
    Keeps the UI consistent across the entire bot.
    """
    embed = discord.Embed(
        title=title,
        description=description,
        color=color,
        timestamp=datetime.now(timezone.utc) if timestamp else None,
    )
    embed.set_footer(text=footer)

    if thumbnail:
        embed.set_thumbnail(url=thumbnail)
    if image:
        embed.set_image(url=image)
    if fields:
        for f in fields:
            embed.add_field(
                name=f.get("name", "\u200b"),
                value=f.get("value", "\u200b"),
                inline=f.get("inline", False),
            )
    return embed


def success_embed(title: str, description: str = "") -> discord.Embed:
    return build_embed(title, description, color=config.SUCCESS_COLOR)


def error_embed(title: str, description: str = "") -> discord.Embed:
    return build_embed(title, description, color=config.ERROR_COLOR)


def warning_embed(title: str, description: str = "") -> discord.Embed:
    return build_embed(title, description, color=config.WARNING_COLOR)


def info_embed(title: str, description: str = "") -> discord.Embed:
    return build_embed(title, description, color=config.INFO_COLOR)


# ══════════════════════════════════════════════════════════════════════════════
# Permission Helpers
# ══════════════════════════════════════════════════════════════════════════════

def has_mod_role(member: discord.Member) -> bool:
    """True if member holds the Moderator role defined in config."""
    return any(r.id == config.MODERATOR_ROLE_ID for r in member.roles)


def has_support_role(member: discord.Member) -> bool:
    """True if member holds the Support role defined in config."""
    return any(r.id == config.SUPPORT_ROLE_ID for r in member.roles)


# ═════════════════════════════════════════════════��════════════════════════════
# Django REST API Stubs  (replace stubs with real logic when backend is ready)
# ══════════════════════════════════════════════════════════════════════════════

async def api_post(endpoint: str, payload: dict) -> Optional[dict]:
    """
    POST JSON payload to the Django REST API.
    Returns the parsed JSON response, or None on any failure.

    Usage example:
        result = await api_post("/members/", {"discord_id": member.id, "username": str(member)})
    """
    url = f"{config.API_BASE_URL}{endpoint}"
    headers = {
        "Authorization": f"Bearer {config.API_SECRET_KEY}",
        "Content-Type": "application/json",
    }
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload, headers=headers, timeout=aiohttp.ClientTimeout(total=5)) as resp:
                if resp.status in (200, 201):
                    return await resp.json()
    except Exception:
        pass  # Silently fail — bot must not crash due to API unavailability
    return None


async def api_get(endpoint: str) -> Optional[dict]:
    """
    GET data from the Django REST API.
    Returns the parsed JSON response, or None on any failure.
    """
    url = f"{config.API_BASE_URL}{endpoint}"
    headers = {"Authorization": f"Bearer {config.API_SECRET_KEY}"}
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers, timeout=aiohttp.ClientTimeout(total=5)) as resp:
                if resp.status == 200:
                    return await resp.json()
    except Exception:
        pass
    return None


# ══════════════════════════════════════════════════════════════════════════════
# Misc Utilities
# ══════════════════════════════════════════════════════════════════════════════

def format_duration(seconds: int) -> str:
    """Convert raw seconds into a human-readable duration string."""
    if seconds < 60:
        return f"{seconds}s"
    if seconds < 3600:
        return f"{seconds // 60}m {seconds % 60}s"
    if seconds < 86400:
        h, m = divmod(seconds, 3600)
        return f"{h}h {m // 60}m"
    d, rem = divmod(seconds, 86400)
    return f"{d}d {rem // 3600}h"