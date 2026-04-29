"""
cogs/tickets.py
───────────────
Full button-based ticket system:
  • /ticketpanel    — Deploy the panel (admin only)
  • Open Ticket     — Creates a private channel with correct permissions
  • Close Ticket    — Confirmation → transcript → delete after delay
  • Claim Ticket    — Support agent claims ownership of the ticket

Persistent views survive bot restarts via custom_id registration.
"""

from __future__ import annotations

import asyncio
import io
from datetime import datetime, timezone

import discord
from discord.ext import commands

import config
from utils.helpers import build_embed, success_embed, error_embed, info_embed


# ══════════════════════════════════════════════════════════════════════════════
# Ticket Panel View  (deployed by /ticketpanel)
# ══════════════════════════════════════════════════════════════════════════════

class TicketPanelView(discord.ui.View):
    """The public-facing 'Open a Ticket' button, pinned in a support channel."""

    def __init__(self) -> None:
        super().__init__(timeout=None)  # Persistent — must have custom_id

    @discord.ui.button(
        label="Open a Ticket",
        style=discord.ButtonStyle.primary,
        emoji="🎫",
        custom_id="vastik:open_ticket",
    )
    async def open_ticket(self, _: discord.ui.Button, interaction: discord.Interaction) -> None:
        guild        = interaction.guild
        member       = interaction.user
        category     = guild.get_channel(config.TICKET_CATEGORY_ID)
        support_role = guild.get_role(config.SUPPORT_ROLE_ID)

        # Guard: user already has an open ticket
        existing = discord.utils.get(guild.text_channels, name=f"ticket-{member.id}")
        if existing:
            await interaction.response.send_message(
                embed=error_embed("Ticket Already Open", f"You have an open ticket: {existing.mention}"),
                ephemeral=True,
            )
            return

        # ── Build permission overwrites ─────────────────────��──────────────
        overwrites: dict[discord.abc.Snowflake, discord.PermissionOverwrite] = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            member: discord.PermissionOverwrite(
                view_channel=True,
                send_messages=True,
                read_message_history=True,
                attach_files=True,
                embed_links=True,
            ),
            guild.me: discord.PermissionOverwrite(
                view_channel=True,
                send_messages=True,
                manage_channels=True,
                manage_messages=True,
                read_message_history=True,
            ),
        }
        if support_role:
            overwrites[support_role] = discord.PermissionOverwrite(
                view_channel=True,
                send_messages=True,
                read_message_history=True,
                attach_files=True,
            )

        # ── Create private channel ─────────────────────────────────────────
        try:
            ticket_ch = await guild.create_text_channel(
                name=f"ticket-{member.id}",
                category=category,  # type: ignore[arg-type]
                overwrites=overwrites,
                topic=f"Support ticket · {member} ({member.id}) · {datetime.now(timezone.utc):%Y-%m-%d %H:%M UTC}",
                reason=f"Ticket opened by {member}",
            )
        except discord.Forbidden:
            await interaction.response.send_message(
                embed=error_embed(
                    "Setup Error",
                    "I don't have permission to create channels. Please contact an administrator.",
                ),
                ephemeral=True,
            )
            return

        # ── Post ticket embed inside the new channel ───────────────────────
        ticket_embed = build_embed(
            title="🎫  Vastik Support Ticket",
            description=(
                f"Welcome, {member.mention}!\n\n"
                f"A support agent will be with you shortly.\n"
                f"**Please describe your issue in detail** so we can help you efficiently.\n\n"
                f"*We typically respond within a few hours.*"
            ),
            thumbnail=member.display_avatar.url,
            fields=[
                {"name": "Opened By",  "value": str(member),                                      "inline": True},
                {"name": "Opened At",  "value": f"<t:{int(datetime.now(timezone.utc).timestamp())}:f>",     "inline": True},
            ],
        )
        mention_str = member.mention + (f" | {support_role.mention}" if support_role else "")
        await ticket_ch.send(
            content=mention_str,
            embed=ticket_embed,
            view=TicketControlView(opener_id=member.id),
        )

        await interaction.response.send_message(
            embed=success_embed("Ticket Created", f"Your ticket has been created: {ticket_ch.mention}"),
            ephemeral=True,
        )


# ══════════════════════════════════════════════════════════════════════════════
# Ticket Control View  (inside the ticket channel)
# ══════════════════════════════════════════════════════════════════════════════

class TicketControlView(discord.ui.View):
    """Close / Claim buttons shown at the top of every ticket channel."""

    def __init__(self, opener_id: int = 0) -> None:
        super().__init__(timeout=None)
        self.opener_id   = opener_id
        self.claimed_by: discord.Member | None = None

    @discord.ui.button(
        label="Close Ticket",
        style=discord.ButtonStyle.danger,
        emoji="🔒",
        custom_id="vastik:close_ticket",
        row=0,
    )
    async def close_ticket(self, _: discord.ui.Button, interaction: discord.Interaction) -> None:
        await interaction.response.send_message(
            embed=build_embed(
                title="🔒  Close Ticket?",
                description=(
                    "Are you sure you want to close this ticket?\n"
                    "A full transcript will be saved before the channel is deleted."
                ),
                color=config.WARNING_COLOR,
            ),
            view=TicketCloseConfirmView(channel=interaction.channel, closer=interaction.user),  # type: ignore[arg-type]
        )

    @discord.ui.button(
        label="Claim Ticket",
        style=discord.ButtonStyle.success,
        emoji="✋",
        custom_id="vastik:claim_ticket",
        row=0,
    )
    async def claim_ticket(self, button: discord.ui.Button, interaction: discord.Interaction) -> None:
        member       = interaction.user
        support_role = interaction.guild.get_role(config.SUPPORT_ROLE_ID)

        is_staff = (
            member.guild_permissions.administrator
            or (support_role and support_role in member.roles)  # type: ignore[operator]
        )
        if not is_staff:
            await interaction.response.send_message(
                embed=error_embed("Not Allowed", "Only support staff can claim tickets."),
                ephemeral=True,
            )
            return

        if self.claimed_by:
            await interaction.response.send_message(
                embed=error_embed(
                    "Already Claimed",
                    f"This ticket is already claimed by **{self.claimed_by}**.",
                ),
                ephemeral=True,
            )
            return

        self.claimed_by    = member  # type: ignore[assignment]
        button.label       = f"Claimed by {member.display_name}"
        button.disabled    = True

        await interaction.response.edit_message(view=self)
        await interaction.channel.send(
            embed=success_embed(
                "✋  Ticket Claimed",
                f"**{member.mention}** has claimed this ticket and will be assisting you.",
            )
        )


# ══════════════════════════════════════════════════════════════════════════════
# Close Confirmation View
# ══════════════════════════════════════════════════════════════════════════════

class TicketCloseConfirmView(discord.ui.View):
    """Confirm / Cancel buttons for the ticket close flow."""

    def __init__(self, channel: discord.TextChannel, closer: discord.Member) -> None:
        super().__init__(timeout=60)
        self.channel = channel
        self.closer  = closer

    @discord.ui.button(label="Confirm Close", style=discord.ButtonStyle.danger, emoji="✅")
    async def confirm(self, _: discord.ui.Button, interaction: discord.Interaction) -> None:
        self.stop()

        await interaction.response.send_message(
            embed=build_embed(
                title="🔒  Closing Ticket",
                description=f"Saving transcript and deleting in **{config.TICKET_CLOSE_DELAY}s**…",
                color=config.WARNING_COLOR,
            )
        )

        # ── Generate & post transcript ─────────────────────────────────────
        transcript_text = await self._generate_transcript()
        log_ch: discord.TextChannel | None = interaction.guild.get_channel(config.LOG_CHANNEL_ID)  # type: ignore[assignment]
        if log_ch:
            file = discord.File(
                fp=io.BytesIO(transcript_text.encode("utf-8")),
                filename=f"transcript-{self.channel.name}.txt",
            )
            log_embed = build_embed(
                title="📄  Ticket Transcript",
                description=f"Ticket `{self.channel.name}` was closed by **{self.closer}**.",
                color=config.INFO_COLOR,
                fields=[
                    {"name": "Closed By", "value": str(self.closer),    "inline": True},
                    {"name": "Channel",   "value": self.channel.name,   "inline": True},
                ],
            )
            await log_ch.send(embed=log_embed, file=file)

        await asyncio.sleep(config.TICKET_CLOSE_DELAY)
        try:
            await self.channel.delete(reason=f"Ticket closed by {self.closer}")
        except discord.NotFound:
            pass  # Already deleted — ignore

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.secondary, emoji="✖️")
    async def cancel(self, _: discord.ui.Button, interaction: discord.Interaction) -> None:
        self.stop()
        await interaction.response.edit_message(
            embed=success_embed("Cancelled", "The ticket will remain open."),
            view=None,
        )

    async def _generate_transcript(self) -> str:
        """Fetch message history and format it as a plain-text log."""
        lines = [
            "═══════════════════════════════════════",
            "       VASTIK  TICKET  TRANSCRIPT      ",
            "═══════════════════════════════════════",
            f"Channel  : {self.channel.name}",
            f"Exported : {datetime.now(timezone.utc):%Y-%m-%d %H:%M UTC}",
            "─" * 40,
        ]
        async for msg in self.channel.history(limit=500, oldest_first=True):
            ts       = msg.created_at.strftime("%Y-%m-%d %H:%M")
            content  = msg.content or "[no text content]"
            line     = f"[{ts}]  {msg.author} ({msg.author.id}):  {content}"
            if msg.attachments:
                line += "\n  📎 " + ", ".join(a.url for a in msg.attachments)
            lines.append(line)
        lines.append("─" * 40 + "\n[END OF TRANSCRIPT]")
        return "\n".join(lines)


# ══════════════════════════════════════════════════════════════════════════════
# Cog
# ══════════════════════════════════════════════════════════════════════════════

class TicketsCog(commands.Cog, name="Tickets"):

    def __init__(self, bot: discord.Bot) -> None:
        self.bot = bot
        # Register persistent views so buttons survive bot restarts
        bot.add_view(TicketPanelView())
        bot.add_view(TicketControlView(opener_id=0))

    @discord.slash_command(name="ticketpanel", description="Deploy the support ticket panel. (Admin only)")
    @discord.default_permissions(administrator=True)
    async def ticketpanel(self, ctx: discord.ApplicationContext) -> None:
        embed = build_embed(
            title="🎫  Vastik Support",
            description=(
                "Need help with an order, an asset, a billing issue, or anything else?\n\n"
                "Click **Open a Ticket** below to start a **private conversation** with our team.\n\n"
                "*Please describe your issue clearly — we respond within a few hours.*"
            ),
        )
        await ctx.channel.send(embed=embed, view=TicketPanelView())
        await ctx.respond(
            embed=success_embed("Panel Deployed", "The ticket panel has been posted to this channel."),
            ephemeral=True,
        )


def setup(bot: discord.Bot) -> None:
    bot.add_cog(TicketsCog(bot))