import os
from dotenv import load_dotenv

load_dotenv()

# ── Bot Credentials ────────────────────────────────────────────────────────────
TOKEN           = os.getenv("DISCORD_TOKEN", "")
GUILD_ID        = int(os.getenv("GUILD_ID", 0)) or None   # None = global slash commands

# ── Channel IDs ────────────────────────────────────────────────────────────────
WELCOME_CHANNEL_ID   = int(os.getenv("WELCOME_CHANNEL_ID", 0))
INTRO_CHANNEL_ID     = int(os.getenv("INTRO_CHANNEL_ID", 0))
LOG_CHANNEL_ID       = int(os.getenv("LOG_CHANNEL_ID", 0))
TICKET_CATEGORY_ID   = int(os.getenv("TICKET_CATEGORY_ID", 0))

# ── Role IDs ───────────────────────────────────────────────────────────────────
NEW_VISITOR_ROLE_ID     = int(os.getenv("NEW_VISITOR_ROLE_ID", 0))
MEMBER_ROLE_ID          = int(os.getenv("MEMBER_ROLE_ID", 0))
SUPPORT_ROLE_ID         = int(os.getenv("SUPPORT_ROLE_ID", 0))
MODERATOR_ROLE_ID       = int(os.getenv("MODERATOR_ROLE_ID", 0))
VERIFIED_BUYER_ROLE_ID  = int(os.getenv("VERIFIED_BUYER_ROLE_ID", 0))
VIP_ROLE_ID             = int(os.getenv("VIP_ROLE_ID", 0))

# ── Django / REST API (future-ready) ──────────────────────────────────────────
API_BASE_URL    = os.getenv("API_BASE_URL", "http://localhost:8000/api")
API_SECRET_KEY  = os.getenv("API_SECRET_KEY", "")

# ── Bot Behaviour ──────────────────────────────────────────────────────────────
BOT_PREFIX           = os.getenv("BOT_PREFIX", "!")
TICKET_CLOSE_DELAY   = 5    # seconds before ticket channel is deleted after close
MAX_WARNINGS         = 3    # warnings before auto-ban

# ── Brand Colours (embed palette) ─────────────────────────────────────────────
BRAND_COLOR     = 0x5865F2
SUCCESS_COLOR   = 0x57F287
WARNING_COLOR   = 0xFEE75C
ERROR_COLOR     = 0xED4245
INFO_COLOR      = 0x5865F2