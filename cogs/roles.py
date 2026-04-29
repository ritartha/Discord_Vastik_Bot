"""
cogs/roles.py
─────────────
Role management layer:
  • /roles        — Self-service dropdown (toggle personal roles)
  • /giverole     — Admin: assign a role to any member
  • /removerole   — Admin: remove a role from any member
  • /rolepanel    — Admin: post persistent self-service role panel

Extend SELF_ASSIGN_ROLES list as the server grows.
"""

from __future__ import annotations

import discord
from discord.ext import commands

import config
from utils.helpers import build_embed, success_embed, error_embed, info_embed


# ══════════════════════════════════════════════════════════════════════════════
# Self-assignable role registry
# Add entries here as your server grows. role_id_attr must match config.py.
# ══════════════════════════════════════════════════════════════════════════���═══

SELF_ASSIGN_ROLES: list[tuple[str, str, str]] = [
    # (label,                  description,                            config_attr)
    ("🔔  Announcements",      "Receive Vastik announcements",        "NEW_VISITOR_ROLE_ID"),
    # ("💎  VIP",              "Exclusive VIP perks & channels",      "VIP_ROLE_ID"),
    # ("🛒  Verified Buyer",   "Confirmed purchase verification",     "VERIFIED_BUYER_ROLE_ID"),
]


# ══════════════════════════════════════════════════════════════════════════════
# Role Select Dropdown
# ══════════════════════════════════════════════════════════════════════════════

class RoleSelectMenu(discord.ui.Select):
    """Dropdown that toggles self-assignable roles on/off."""

    def __init__(self, guild: discord.Guild) -> None:
        options: list[discord.SelectOption] = []

        for label, description, attr in SELF_ASSIGN_ROLES:
            role_id = getattr(config, attr, 0)
            role    = guild.get_role(role_id)
            if role:
                options.append(discord.SelectOption(
                    label=label,
                    description=description,
                    value=str(role.id),
                ))

        if not options:
            options = [discord.SelectOption(
                label="No roles configured",
                description="Ask an admin to set up self-assignable roles.",
                value="none",
            )]

        super().__init__(
            placeholder="Select a role to toggle…",
            min_values=1,
            max_values=1,
            options=options,
        )

    async def callback(self, interaction: discord.Interaction) -> None:
        if self.values[0] == "none":
            await interaction.response.send_message(
                embed=error_embed("Unavailable", "No self-assignable roles are currently configured."),
                ephemeral=True,
            )
            return

        role   = interaction.guild.get_role(int(self.values[0]))
        member = interaction.user  # type: ignore[assignment]

        if role in member.roles:
            await member.remove_roles(role, reason="Self-removed via role menu")
            await interaction.response.send_message(
                embed=info_embed("Role Removed", f"The **{role.name}** role has been removed."),
                ephemeral=True,
            )
        else:
            await member.add_roles(role, reason="Self-assigned via role menu")
            await interaction.response.send_message(
                embed=success_embed("Role Assigned", f"You've been given the **{role.name}** role!"),
                ephemeral=True,
            )


class RoleSelectView(discord.ui.View):
    def __init__(self, guild: discord.Guild) -> None:
        super().__init__(timeout=120)
        self.add_item(RoleSelectMenu(guild))


# ══════════════════════════════════════════════════════════════════════════════
# Cog
# ══════════════════════════════════════════════════════════════════════════════

class RolesCog(commands.Cog, name="Roles"):

    def __init__(self, bot: discord.Bot) -> None:
        self.bot = bot

    # ── /roles ────────────────────────────────────────────────────────────────
    @discord.slash_command(name="roles", description="Open the self-service role menu.")
    async def roles(self, ctx: discord.ApplicationContext) -> None:
        embed = build_embed(
            title="🎭  Role Selection",
            description=(
                "Use the dropdown below to toggle roles on or off.\n"
                "Selecting a role you already have **removes** it."
            ),
        )
        await ctx.respond(embed=embed, view=RoleSelectView(ctx.guild), ephemeral=True)

    # ── /giverole ─────────────────────────────────────────────────────────────
    @discord.slash_command(name="giverole", description="Assign a role to a member.")
    @discord.default_permissions(manage_roles=True)
    @discord.option("member", discord.Member, description="Target member")
    @discord.option("role",   discord.Role,   description="Role to assign")
    async def giverole(
        self,
        ctx: discord.ApplicationContext,
        member: discord.Member,
        role: discord.Role,
    ) -> None:
        if role >= ctx.guild.me.top_role:
            await ctx.respond(
                embed=error_embed("Cannot Assign", "That role is above my highest role."),
                ephemeral=True,
            )
            return
        if role in member.roles:
            await ctx.respond(
                embed=error_embed("Already Has Role", f"**{member}** already has **{role.name}**."),
                ephemeral=True,
            )
            return

        await member.add_roles(role, reason=f"Assigned by {ctx.author}")
        await ctx.respond(
            embed=success_embed("Role Assigned", f"**{role.name}** → **{member}**")
        )

    # ── /removerole ───────────────────────────────────────────────────────────
    @discord.slash_command(name="removerole", description="Remove a role from a member.")
    @discord.default_permissions(manage_roles=True)
    @discord.option("member", discord.Member, description="Target member")
    @discord.option("role",   discord.Role,   description="Role to remove")
    async def removerole(
        self,
        ctx: discord.ApplicationContext,
        member: discord.Member,
        role: discord.Role,
    ) -> None:
        if role not in member.roles:
            await ctx.respond(
                embed=error_embed("Role Not Found", f"**{member}** doesn't have **{role.name}**."),
                ephemeral=True,
            )
            return

        await member.remove_roles(role, reason=f"Removed by {ctx.author}")
        await ctx.respond(
            embed=success_embed("Role Removed", f"**{role.name}** removed from **{member}**.")
        )

    # ── /rolepanel ────────────────────────────────────────────────────────────
    @discord.slash_command(name="rolepanel", description="Post a persistent role-selection panel.")
    @discord.default_permissions(administrator=True)
    async def rolepanel(self, ctx: discord.ApplicationContext) -> None:
        role_lines = "\n".join(
            f"• {label}  —  {desc}"
            for label, desc, attr in SELF_ASSIGN_ROLES
            if ctx.guild.get_role(getattr(config, attr, 0))
        ) or "*No self-assignable roles configured yet.*"

        embed = build_embed(
            title="🎭  Vastik Role Centre",
            description=(
                "Pick your roles below to customise your server experience.\n\n"
                f"**Available Roles:**\n{role_lines}\n\n"
                "*More roles will be added as the community grows.*"
            ),
        )
        await ctx.channel.send(embed=embed, view=RoleSelectView(ctx.guild))
        await ctx.respond(
            embed=success_embed("Role Panel Deployed", "The panel has been posted."),
            ephemeral=True,
        )


def setup(bot: discord.Bot) -> None:
    bot.add_cog(RolesCog(bot))