"""
cogs/welcome.py
───────────────
Handles all new-member onboarding:
  • Assigns the "New Visitor" role on join
  • Sends a rich welcome embed in the welcome channel
  • Optionally DMs the new member
  • Promotes user to "Member" role on their first intro post
"""

from __future__ import annotations

import discord
from discord.ext import commands

import config
from utils.helpers import build_embed, success_embed


class WelcomeCog(commands.Cog, name="Welcome"):

    def __init__(self, bot: discord.Bot) -> None:
        self.bot = bot

    # ──────────────────────────────────────────────────────────────────────────
    # on_member_join
    # ──────────────────────────────────────────────────────────────────────────

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member) -> None:
        guild = member.guild

        # 1 ── Assign "New Visitor" role ───────────────────────────────────────
        visitor_role = guild.get_role(config.NEW_VISITOR_ROLE_ID)
        if visitor_role:
            try:
                await member.add_roles(visitor_role, reason="Auto-assign: New Visitor on join")
            except discord.Forbidden:
                pass

        # 2 ── Welcome embed in welcome channel ────────────────────────────────
        welcome_ch: discord.TextChannel | None = guild.get_channel(config.WELCOME_CHANNEL_ID)  # type: ignore[assignment]
        if welcome_ch:
            embed = build_embed(
                title="✦  Welcome to Vastik",
                description=(
                    f"Hey {member.mention}, welcome to **Vastik** — "
                    f"the premium marketplace for 3D assets.\n\n"
                    f"We're thrilled to have you here. To get started:\n"
                    f"› Introduce yourself in <#{config.INTRO_CHANNEL_ID}>\n"
                    f"› Explore our channels and enjoy your stay.\n\n"
                    f"*Let's build something beautiful together.*"
                ),
                thumbnail=member.display_avatar.url,
                fields=[
                    {"name": "👤 Member",  "value": str(member),        "inline": True},
                    {"name": "🆔 ID",      "value": str(member.id),     "inline": True},
                    {
                        "name":  "📅 Joined",
                        "value": f"<t:{int(member.joined_at.timestamp())}:R>",  # type: ignore[union-attr]
                        "inline": True,
                    },
                    {
                        "name":  "📊 You're member",
                        "value": f"**#{guild.member_count}**",
                        "inline": True,
                    },
                ],
            )
            await welcome_ch.send(embed=embed)

        # 3 ── Optional DM ─────────────────────────────────────────────────────
        try:
            dm_embed = build_embed(
                title="✦  Welcome to Vastik!",
                description=(
                    f"Hey **{member.display_name}**, thanks for joining **Vastik**!\n\n"
                    f"We're a premium community for 3D artists and digital creators.\n"
                    f"Head over to the server, introduce yourself, and feel right at home."
                ),
            )
            await member.send(embed=dm_embed)
        except discord.Forbidden:
            pass  # User has DMs disabled — this is expected and fine

    # ─────────��────────────────────────────────────────────────────────────────
    # on_message  (intro-channel promotion)
    # ──────────────────────────────────────────────────────────────────────────

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        """
        When a user posts their first message in the intro channel:
          • Add the "Member" role
          • Remove the "New Visitor" role
          • React with 👋 to acknowledge the intro
        """
        if message.author.bot:
            return
        if not isinstance(message.channel, discord.TextChannel):
            return
        if message.channel.id != config.INTRO_CHANNEL_ID:
            return

        guild   = message.guild
        author  = message.author  # type: ignore[assignment]

        member_role  = guild.get_role(config.MEMBER_ROLE_ID)
        visitor_role = guild.get_role(config.NEW_VISITOR_ROLE_ID)

        # Only promote if they don't already have the Member role
        if member_role and member_role not in author.roles:
            try:
                await author.add_roles(member_role, reason="Auto-promote: Intro posted")
                if visitor_role and visitor_role in author.roles:
                    await author.remove_roles(visitor_role, reason="Auto: Promoted to Member")
                await message.add_reaction("👋")
            except discord.Forbidden:
                pass


def setup(bot: discord.Bot) -> None:
    bot.add_cog(WelcomeCog(bot))