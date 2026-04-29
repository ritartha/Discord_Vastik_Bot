"""
cogs/logging.py
───────────────
Comprehensive server event logger.

Logged events:
  • Member join / leave
  • Message delete / edit
  • Nickname + role updates
  • Voice state changes
  • Channel create / delete
  • Guild ban add / remove

All events are forwarded to the configured LOG_CHANNEL_ID as rich embeds.
"""

from __future__ import annotations

import discord
from discord.ext import commands

import config
from utils.helpers import build_embed


class LoggingCog(commands.Cog, name="Logging"):

    def __init__(self, bot: discord.Bot) -> None:
        self.bot = bot

    # ── Internal helper ───────────────────────────────────────────────────────

    async def _send_log(self, guild: discord.Guild, embed: discord.Embed) -> None:
        """Safely send an embed to the log channel."""
        ch: discord.TextChannel | None = guild.get_channel(config.LOG_CHANNEL_ID)  # type: ignore[assignment]
        if ch:
            try:
                await ch.send(embed=embed)
            except discord.Forbidden:
                pass  # Bot lacks send permission in log channel

    # ══════════════════════════════════════════════════════════════════════════
    # Member Events
    # ══════════════════════════════════════════════════════════════════════════

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member) -> None:
        await self._send_log(member.guild, build_embed(
            title="📥  Member Joined",
            description=f"{member.mention} joined the server.",
            thumbnail=member.display_avatar.url,
            color=config.SUCCESS_COLOR,
            fields=[
                {"name": "User",            "value": f"{member} ({member.id})",                              "inline": True},
                {"name": "Account Age",     "value": f"<t:{int(member.created_at.timestamp())}:R>",          "inline": True},
                {"name": "Member Count",    "value": str(member.guild.member_count),                         "inline": True},
            ],
        ))

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member) -> None:
        roles = [r.name for r in member.roles if r.name != "@everyone"]
        await self._send_log(member.guild, build_embed(
            title="📤  Member Left",
            description=f"**{member}** left or was removed.",
            thumbnail=member.display_avatar.url,
            color=config.ERROR_COLOR,
            fields=[
                {"name": "User",         "value": f"{member} ({member.id})",              "inline": True},
                {"name": "Member Count", "value": str(member.guild.member_count),          "inline": True},
                {"name": "Roles Held",   "value": ", ".join(roles) if roles else "None",  "inline": False},
            ],
        ))

    # ═════════════════════════════════���════════════════════════════════════════
    # Message Events
    # ══════════════════════════════════════════════════════════════════════════

    @commands.Cog.listener()
    async def on_message_delete(self, message: discord.Message) -> None:
        if message.author.bot or not message.guild:
            return

        embed = build_embed(
            title="🗑️  Message Deleted",
            color=config.WARNING_COLOR,
            fields=[
                {"name": "Author",  "value": f"{message.author.mention} ({message.author.id})",      "inline": True},
                {"name": "Channel", "value": message.channel.mention,                                  "inline": True},
                {"name": "Content", "value": (message.content[:1020] + "…") if len(message.content) > 1020
                                             else (message.content or "*[No text content]*"),           "inline": False},
            ],
        )
        if message.attachments:
            embed.add_field(
                name="Attachments",
                value="\n".join(a.filename for a in message.attachments),
                inline=False,
            )
        await self._send_log(message.guild, embed)

    @commands.Cog.listener()
    async def on_message_edit(self, before: discord.Message, after: discord.Message) -> None:
        # Skip bots, DMs, and embed-only edits (content unchanged)
        if before.author.bot or not before.guild:
            return
        if before.content == after.content:
            return

        await self._send_log(before.guild, build_embed(
            title="✏️  Message Edited",
            color=config.INFO_COLOR,
            fields=[
                {"name": "Author",          "value": f"{before.author.mention} ({before.author.id})",  "inline": True},
                {"name": "Channel",         "value": before.channel.mention,                            "inline": True},
                {"name": "Before",          "value": before.content[:1020] or "*[Empty]*",              "inline": False},
                {"name": "After",           "value": after.content[:1020]  or "*[Empty]*",              "inline": False},
                {"name": "Jump to Message", "value": f"[Click here]({after.jump_url})",                 "inline": False},
            ],
        ))

    # ══════════════════════════════════════════════════════════════════════════
    # Member Update Events
    # ══════════════════════════════════════════════════════════════════════════

    @commands.Cog.listener()
    async def on_member_update(self, before: discord.Member, after: discord.Member) -> None:
        guild = after.guild

        # Nickname change
        if before.nick != after.nick:
            await self._send_log(guild, build_embed(
                title="📝  Nickname Changed",
                color=config.INFO_COLOR,
                fields=[
                    {"name": "User",   "value": f"{after} ({after.id})",   "inline": True},
                    {"name": "Before", "value": before.nick or "*None*",   "inline": True},
                    {"name": "After",  "value": after.nick  or "*None*",   "inline": True},
                ],
            ))

        # Role changes
        added   = set(after.roles)  - set(before.roles)
        removed = set(before.roles) - set(after.roles)
        if added or removed:
            await self._send_log(guild, build_embed(
                title="🎭  Roles Updated",
                color=config.INFO_COLOR,
                fields=[
                    {"name": "User",    "value": f"{after} ({after.id})",                             "inline": False},
                    {"name": "Added",   "value": " ".join(r.mention for r in added)   or "None",      "inline": True},
                    {"name": "Removed", "value": " ".join(r.mention for r in removed) or "None",      "inline": True},
                ],
            ))

    # ══════════════════════════════════════════════════════════════════════════
    # Voice State Events
    # ══════════════════════════════════════════════════════════════════════════

    @commands.Cog.listener()
    async def on_voice_state_update(
        self,
        member: discord.Member,
        before: discord.VoiceState,
        after: discord.VoiceState,
    ) -> None:
        # Skip mute/deafen-only changes to keep logs clean
        if before.channel == after.channel:
            return

        if before.channel is None:
            action = f"Joined **{after.channel.name}**"          # type: ignore[union-attr]
            color  = config.SUCCESS_COLOR
        elif after.channel is None:
            action = f"Left **{before.channel.name}**"
            color  = config.ERROR_COLOR
        else:
            action = f"**{before.channel.name}** → **{after.channel.name}**"
            color  = config.INFO_COLOR

        await self._send_log(member.guild, build_embed(
            title="🔊  Voice Activity",
            color=color,
            fields=[
                {"name": "User",   "value": f"{member.mention} ({member.id})", "inline": True},
                {"name": "Action", "value": action,                             "inline": True},
            ],
        ))

    # ══════════════════════════════════════════════════════════════════════════
    # Channel Events
    # ══════════════════════════════════════════════════════════════════════════

    @commands.Cog.listener()
    async def on_guild_channel_create(self, channel: discord.abc.GuildChannel) -> None:
        await self._send_log(channel.guild, build_embed(
            title="📁  Channel Created",
            color=config.SUCCESS_COLOR,
            fields=[
                {"name": "Name",     "value": channel.name,                                     "inline": True},
                {"name": "Type",     "value": str(channel.type).replace("_", " ").title(),      "inline": True},
                {"name": "Category", "value": channel.category.name if channel.category else "None", "inline": True},
            ],
        ))

    @commands.Cog.listener()
    async def on_guild_channel_delete(self, channel: discord.abc.GuildChannel) -> None:
        await self._send_log(channel.guild, build_embed(
            title="🗑️  Channel Deleted",
            color=config.ERROR_COLOR,
            fields=[
                {"name": "Name",     "value": channel.name,                                         "inline": True},
                {"name": "Type",     "value": str(channel.type).replace("_", " ").title(),          "inline": True},
                {"name": "Category", "value": channel.category.name if channel.category else "None","inline": True},
            ],
        ))

    # ��═════════════════════════════════════════════════════════════════════════
    # Ban Events
    # ══════════════════════════════════════════════════════════════════════════

    @commands.Cog.listener()
    async def on_member_ban(self, guild: discord.Guild, user: discord.User) -> None:
        await self._send_log(guild, build_embed(
            title="🔨  Member Banned",
            color=config.ERROR_COLOR,
            thumbnail=user.display_avatar.url,
            fields=[
                {"name": "User", "value": f"{user} ({user.id})", "inline": True},
            ],
        ))

    @commands.Cog.listener()
    async def on_member_unban(self, guild: discord.Guild, user: discord.User) -> None:
        await self._send_log(guild, build_embed(
            title="✅  Member Unbanned",
            color=config.SUCCESS_COLOR,
            thumbnail=user.display_avatar.url,
            fields=[
                {"name": "User", "value": f"{user} ({user.id})", "inline": True},
            ],
        ))


def setup(bot: discord.Bot) -> None:
    bot.add_cog(LoggingCog(bot))