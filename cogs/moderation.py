"""
cogs/moderation.py
──────────────────
Full slash-command moderation suite:
  /kick  /ban  /timeout  /warn  /warnings  /clearwarnings  /clear

All actions are permission-gated and forwarded to the log channel.
Warnings are stored in-memory (swap defaultdict for a DB table later).
"""

from __future__ import annotations

import asyncio
from collections import defaultdict
from datetime import timedelta

import discord
from discord.ext import commands

import config
from utils.helpers import build_embed, success_embed, error_embed, warning_embed

# ── In-memory warnings store ──────────────────────────────────────────────────
# Structure: { member_id: [ { reason, moderator, guild_id }, ... ] }
# Replace with a DB model (e.g. Django ORM via REST API) when ready.
_warnings: dict[int, list[dict]] = defaultdict(list)


class ModerationCog(commands.Cog, name="Moderation"):

    def __init__(self, bot: discord.Bot) -> None:
        self.bot = bot

    # ── Internal log helper ───────────────────────────────────────────────────

    async def _log(self, guild: discord.Guild, embed: discord.Embed) -> None:
        ch: discord.TextChannel | None = guild.get_channel(config.LOG_CHANNEL_ID)  # type: ignore[assignment]
        if ch:
            await ch.send(embed=embed)

    # ── Role-hierarchy guard ──────────────────────────────────────────────────

    @staticmethod
    def _hierarchy_ok(ctx: discord.ApplicationContext, target: discord.Member) -> bool:
        """Returns True if ctx.author outranks target AND bot outranks target."""
        return (
            ctx.author.top_role > target.top_role  # type: ignore[operator]
            and ctx.guild.me.top_role > target.top_role
        )

    # ══════════════════════════════════════════════════════════════════════════
    # /kick
    # ══════════════════════════════════════════════════════════════════════════

    @discord.slash_command(name="kick", description="Kick a member from the server.")
    @discord.default_permissions(kick_members=True)
    @discord.option("member", discord.Member, description="Member to kick")
    @discord.option("reason", str, description="Reason for the kick", required=False)
    async def kick(
        self,
        ctx: discord.ApplicationContext,
        member: discord.Member,
        reason: str = "No reason provided.",
    ) -> None:
        if not self._hierarchy_ok(ctx, member):
            await ctx.respond(
                embed=error_embed("Cannot Kick", "You cannot kick someone with an equal or higher role."),
                ephemeral=True,
            )
            return

        try:
            await member.kick(reason=reason)
        except discord.Forbidden:
            await ctx.respond(
                embed=error_embed("Action Failed", "I lack permission to kick that member."),
                ephemeral=True,
            )
            return

        embed = success_embed("🚪 Member Kicked", f"**{member}** has been kicked.")
        embed.add_field(name="Reason",     value=reason,           inline=False)
        embed.add_field(name="Moderator",  value=ctx.author.mention, inline=True)
        await ctx.respond(embed=embed)

        await self._log(ctx.guild, build_embed(
            title="🚪 Member Kicked",
            color=config.WARNING_COLOR,
            fields=[
                {"name": "User",      "value": f"{member} ({member.id})", "inline": True},
                {"name": "Moderator", "value": str(ctx.author),           "inline": True},
                {"name": "Reason",    "value": reason,                    "inline": False},
            ],
        ))

    # ══════════════════════════════════════════════════════════════════════════
    # /ban
    # ══════════════════════════════════════════════════════════════════════════

    @discord.slash_command(name="ban", description="Permanently ban a member.")
    @discord.default_permissions(ban_members=True)
    @discord.option("member", discord.Member, description="Member to ban")
    @discord.option("reason", str, description="Reason for the ban", required=False)
    @discord.option(
        "delete_days",
        int,
        description="Days of messages to purge (0–7)",
        required=False,
        min_value=0,
        max_value=7,
    )
    async def ban(
        self,
        ctx: discord.ApplicationContext,
        member: discord.Member,
        reason: str = "No reason provided.",
        delete_days: int = 0,
    ) -> None:
        if not self._hierarchy_ok(ctx, member):
            await ctx.respond(
                embed=error_embed("Cannot Ban", "You cannot ban someone with an equal or higher role."),
                ephemeral=True,
            )
            return

        try:
            await member.ban(reason=reason, delete_message_days=delete_days)
        except discord.Forbidden:
            await ctx.respond(
                embed=error_embed("Action Failed", "I lack permission to ban that member."),
                ephemeral=True,
            )
            return

        embed = success_embed("🔨 Member Banned", f"**{member}** has been permanently banned.")
        embed.add_field(name="Reason",    value=reason,             inline=False)
        embed.add_field(name="Moderator", value=ctx.author.mention, inline=True)
        await ctx.respond(embed=embed)

        await self._log(ctx.guild, build_embed(
            title="🔨 Member Banned",
            color=config.ERROR_COLOR,
            fields=[
                {"name": "User",              "value": f"{member} ({member.id})", "inline": True},
                {"name": "Moderator",         "value": str(ctx.author),           "inline": True},
                {"name": "Reason",            "value": reason,                    "inline": False},
                {"name": "Messages Deleted",  "value": f"{delete_days} day(s)",   "inline": True},
            ],
        ))

    # ══════════════════════════════════════════════════════════════════════════
    # /timeout
    # ══════════════════════════════════════════════════════════════════════════

    @discord.slash_command(name="timeout", description="Temporarily mute a member via Discord timeout.")
    @discord.default_permissions(moderate_members=True)
    @discord.option("member", discord.Member, description="Member to time out")
    @discord.option("minutes", int, description="Duration in minutes", min_value=1, max_value=40320)
    @discord.option("reason", str, description="Reason for the timeout", required=False)
    async def timeout(
        self,
        ctx: discord.ApplicationContext,
        member: discord.Member,
        minutes: int,
        reason: str = "No reason provided.",
    ) -> None:
        if not self._hierarchy_ok(ctx, member):
            await ctx.respond(
                embed=error_embed("Cannot Timeout", "You cannot timeout someone with an equal or higher role."),
                ephemeral=True,
            )
            return

        try:
            await member.timeout_for(timedelta(minutes=minutes), reason=reason)
        except discord.Forbidden:
            await ctx.respond(
                embed=error_embed("Action Failed", "I lack permission to timeout that member."),
                ephemeral=True,
            )
            return

        embed = success_embed(
            "⏱️ Member Timed Out",
            f"**{member}** has been timed out for **{minutes} minute(s)**.",
        )
        embed.add_field(name="Reason",    value=reason,             inline=False)
        embed.add_field(name="Moderator", value=ctx.author.mention, inline=True)
        await ctx.respond(embed=embed)

        await self._log(ctx.guild, build_embed(
            title="⏱️ Member Timed Out",
            color=config.WARNING_COLOR,
            fields=[
                {"name": "User",      "value": f"{member} ({member.id})", "inline": True},
                {"name": "Moderator", "value": str(ctx.author),           "inline": True},
                {"name": "Duration",  "value": f"{minutes} minute(s)",    "inline": True},
                {"name": "Reason",    "value": reason,                    "inline": False},
            ],
        ))

    # ══════════════════════════════════════════════════════════════════════════
    # /warn
    # ══════════════════════════════════════════════════════════════════════════

    @discord.slash_command(name="warn", description="Issue a formal warning to a member.")
    @discord.default_permissions(moderate_members=True)
    @discord.option("member", discord.Member, description="Member to warn")
    @discord.option("reason", str, description="Reason for the warning")
    async def warn(
        self,
        ctx: discord.ApplicationContext,
        member: discord.Member,
        reason: str,
    ) -> None:
        _warnings[member.id].append({
            "reason":     reason,
            "moderator":  str(ctx.author),
            "guild_id":   ctx.guild.id,
        })
        count = len(_warnings[member.id])

        # Notify the user via DM
        try:
            dm = warning_embed(
                "⚠️ You've Been Warned",
                f"You received a warning in **{ctx.guild.name}**.\n\n"
                f"**Reason:** {reason}\n"
                f"This is warning **#{count}** on your record.",
            )
            await member.send(embed=dm)
        except discord.Forbidden:
            pass

        embed = warning_embed(f"⚠️ Warning Issued  (#{count})", f"**{member}** has been warned.")
        embed.add_field(name="Reason",          value=reason,             inline=False)
        embed.add_field(name="Total Warnings",  value=str(count),         inline=True)
        embed.add_field(name="Moderator",       value=ctx.author.mention, inline=True)
        await ctx.respond(embed=embed)

        # Auto-ban on threshold
        if count >= config.MAX_WARNINGS:
            try:
                await member.ban(reason=f"Auto-ban: {config.MAX_WARNINGS} warnings reached.")
                await ctx.send(embed=build_embed(
                    title="🔨 Auto-Ban Triggered",
                    description=(
                        f"**{member}** was automatically banned after reaching "
                        f"**{config.MAX_WARNINGS}** warnings."
                    ),
                    color=config.ERROR_COLOR,
                ))
            except discord.Forbidden:
                pass

        await self._log(ctx.guild, build_embed(
            title="⚠️ Member Warned",
            color=config.WARNING_COLOR,
            fields=[
                {"name": "User",      "value": f"{member} ({member.id})", "inline": True},
                {"name": "Moderator", "value": str(ctx.author),           "inline": True},
                {"name": "Warning #", "value": str(count),                "inline": True},
                {"name": "Reason",    "value": reason,                    "inline": False},
            ],
        ))

    # ══════════════════════════════════════════════════════════════════════════
    # /warnings
    # ══════════════════════════════════════════════════════════════════════════

    @discord.slash_command(name="warnings", description="View all warnings on a member's record.")
    @discord.default_permissions(moderate_members=True)
    @discord.option("member", discord.Member, description="Member to inspect")
    async def warnings(self, ctx: discord.ApplicationContext, member: discord.Member) -> None:
        records = _warnings.get(member.id, [])
        if not records:
            await ctx.respond(
                embed=success_embed("Clean Record", f"**{member}** has no warnings."),
                ephemeral=True,
            )
            return

        lines = "\n".join(
            f"**#{i+1}** — {w['reason']}  *(by {w['moderator']})*"
            for i, w in enumerate(records)
        )
        await ctx.respond(
            embed=build_embed(
                title=f"⚠️ Warnings — {member}",
                description=lines,
                color=config.WARNING_COLOR,
            ),
            ephemeral=True,
        )

    # ══════════════════════════════════════════════════════════════════════════
    # /clearwarnings
    # ══════════════════════════════════════════════════════════════════════════

    @discord.slash_command(name="clearwarnings", description="Wipe all warnings for a member.")
    @discord.default_permissions(administrator=True)
    @discord.option("member", discord.Member, description="Member to clear")
    async def clearwarnings(self, ctx: discord.ApplicationContext, member: discord.Member) -> None:
        _warnings.pop(member.id, None)
        await ctx.respond(
            embed=success_embed("Warnings Cleared", f"All warnings for **{member}** have been removed."),
            ephemeral=True,
        )

    # ══════════════════════════════════════════════════════════════════════════
    # /clear  (bulk delete)
    # ══════════════════════════════════════════════════════════════════════════

    @discord.slash_command(name="clear", description="Bulk-delete messages from a channel.")
    @discord.default_permissions(manage_messages=True)
    @discord.option("amount", int, description="Number of messages to delete (1–100)", min_value=1, max_value=100)
    async def clear(self, ctx: discord.ApplicationContext, amount: int) -> None:
        await ctx.defer(ephemeral=True)
        deleted = await ctx.channel.purge(limit=amount)
        await ctx.respond(
            embed=success_embed("🧹 Channel Cleared", f"Deleted **{len(deleted)}** message(s)."),
            ephemeral=True,
        )

        await self._log(ctx.guild, build_embed(
            title="🧹 Bulk Delete",
            color=config.INFO_COLOR,
            fields=[
                {"name": "Channel",           "value": ctx.channel.mention,  "inline": True},
                {"name": "Messages Deleted",  "value": str(len(deleted)),     "inline": True},
                {"name": "Moderator",         "value": str(ctx.author),       "inline": True},
            ],
        ))


def setup(bot: discord.Bot) -> None:
    bot.add_cog(ModerationCog(bot))