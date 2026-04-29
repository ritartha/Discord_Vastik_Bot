"""
bot.py
──────
Vastik Discord Bot — entry point.

Loads all cogs, configures intents, registers a global error handler,
and sets the bot's presence on startup.
"""

from __future__ import annotations

import logging
import sys

import discord
from discord.ext import commands

import config

# ══════════════════════════════════════════════════════════════════════════════
# Logging
# ══════════════════════════════════════════════════════════════════════════════

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  [%(levelname)-8s]  %(name)s:  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("vastik.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger("vastik")

# ══════════════════════════════════════════════════════════════════════════════
# Intents
# ══════════════════════════════════════════════════════════════════════════════

intents = discord.Intents.default()
intents.members         = True   # on_member_join / on_member_remove / on_member_update
intents.message_content = True   # Reading message content for bulk-delete logs + intro detection
intents.presences       = False  # Not needed — keeps the gateway payload small

# ══════════════════════════════════════════════════════════════════════════════
# Bot Instance
# ══════════════════════════════════════════════════════════════════════════════

bot = discord.Bot(
    intents=intents,
    # debug_guilds syncs slash commands instantly to specific guilds during dev.
    # Remove (or set to None) for production global deployment.
    debug_guilds=[config.GUILD_ID] if config.GUILD_ID else None,
)

# ══════════════════════════════════════════════════════════════════════════════
# Cog Loading
# ══════════════════════════════════════════════════════════════════════════════

COGS = [
    "cogs.welcome",
    "cogs.moderation",
    "cogs.tickets",
    "cogs.roles",
    "cogs.logging",
]

for cog in COGS:
    try:
        bot.load_extension(cog)
        logger.info(f"✅  Cog loaded  →  {cog}")
    except Exception as exc:
        logger.error(f"❌  Failed to load cog  {cog}:  {exc}", exc_info=exc)

# ══════════════════════════════════════════════════════════════════════════════
# Events
# ══════════════════════════════════════════════════════════════════════════════

@bot.event
async def on_ready() -> None:
    logger.info("─" * 55)
    logger.info(f"🚀  Vastik Bot is online")
    logger.info(f"    User     : {bot.user}  (ID: {bot.user.id})")
    logger.info(f"    Guilds   : {len(bot.guilds)}")
    logger.info(f"    Commands : {len(bot.pending_application_commands)} slash commands registered")
    logger.info("─" * 55)

    await bot.change_presence(
        activity=discord.Activity(
            type=discord.ActivityType.watching,
            name="Vastik Marketplace  ✦",
        )
    )


@bot.event
async def on_application_command_error(
    ctx: discord.ApplicationContext,
    error: discord.DiscordException,
) -> None:
    """
    Global slash-command error handler.
    Catches permission errors and unknown exceptions before they propagate.
    """
    from utils.helpers import error_embed  # local import to avoid circular at module load

    if isinstance(error, (discord.errors.CheckFailure, commands.CheckFailure)):
        await ctx.respond(
            embed=error_embed("Permission Denied", "You don't have permission to use this command."),
            ephemeral=True,
        )

    elif isinstance(error, commands.MissingPermissions):
        missing = ", ".join(f"`{p}`" for p in error.missing_permissions)
        await ctx.respond(
            embed=error_embed("Missing Permissions", f"You are missing: {missing}"),
            ephemeral=True,
        )

    elif isinstance(error, commands.BotMissingPermissions):
        missing = ", ".join(f"`{p}`" for p in error.missing_permissions)
        await ctx.respond(
            embed=error_embed(
                "Bot Missing Permissions",
                f"I need these permissions to run this command: {missing}",
            ),
            ephemeral=True,
        )

    elif isinstance(error, commands.CommandOnCooldown):
        await ctx.respond(
            embed=error_embed(
                "Slow Down",
                f"This command is on cooldown. Try again in **{error.retry_after:.1f}s**.",
            ),
            ephemeral=True,
        )

    else:
        logger.error(f"Unhandled application command error: {error}", exc_info=error)
        try:
            await ctx.respond(
                embed=error_embed(
                    "Unexpected Error",
                    "Something went wrong on our end. Please try again later.",
                ),
                ephemeral=True,
            )
        except discord.InteractionResponded:
            pass  # Already responded — nothing to do


# ══════════════════════════════════════════════════════════════════════════════
# Start
# ══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    if not config.TOKEN:
        logger.critical("❌  DISCORD_TOKEN is not set in .env — aborting.")
        sys.exit(1)
    bot.run(config.TOKEN)