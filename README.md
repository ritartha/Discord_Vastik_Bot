# ✦ Vastik Discord Bot

A feature-rich Discord bot built with **Py-Cord** for managing the **Vastik** marketplace community — handling member onboarding, moderation, support tickets, role management, and comprehensive server event logging.

---

## 📋 What This Bot Does

### 🎉 Welcome System (`cogs/welcome.py`)
| Feature | Description |
|---|---|
| **Auto-Role on Join** | Automatically assigns a "New Visitor" role to every new member |
| **Welcome Embed** | Posts a rich branded embed in the welcome channel with member info, join date, and member count |
| **Welcome DM** | Sends a private welcome message to the new member (gracefully skips if DMs are disabled) |
| **Intro Promotion** | When a user posts their first message in the intro channel, they're auto-promoted from "New Visitor" → "Member" role with a 👋 reaction |

### 🛡️ Moderation Suite (`cogs/moderation.py`)
| Command | Description |
|---|---|
| `/kick` | Kick a member with reason (role-hierarchy checked) |
| `/ban` | Permanently ban a member with optional message purge (0–7 days) |
| `/timeout` | Discord timeout (mute) for 1–40,320 minutes |
| `/warn` | Issue a formal warning — DMs the user, tracks warning count |
| `/warnings` | View all warnings on a member's record |
| `/clearwarnings` | Wipe all warnings for a member (admin only) |
| `/clear` | Bulk-delete 1–100 messages from a channel |

- **Auto-Ban**: Members are automatically banned after reaching the warning threshold (default: 3)
- **Role Hierarchy**: All actions respect Discord's role hierarchy — can't moderate users with equal/higher roles
- **Audit Logging**: Every moderation action is logged to the designated log channel

### 🎫 Ticket System (`cogs/tickets.py`)
| Feature | Description |
|---|---|
| `/ticketpanel` | Deploys a persistent "Open a Ticket" button panel (admin only) |
| **Open Ticket** | Creates a private channel with correct permissions for the user + support staff |
| **Claim Ticket** | Support agents can claim a ticket to signal they're handling it |
| **Close Ticket** | Confirmation flow → generates a full plain-text transcript → posts it to log channel → deletes the channel after a delay |
| **Persistence** | Button views survive bot restarts via `custom_id` registration |

### 🎭 Role Management (`cogs/roles.py`)
| Command | Description |
|---|---|
| `/roles` | Self-service dropdown menu to toggle personal roles on/off |
| `/giverole` | Admin: assign any role to a member |
| `/removerole` | Admin: remove any role from a member |
| `/rolepanel` | Admin: post a persistent role-selection panel in a channel |

### 📝 Event Logger (`cogs/logging.py`)
All events are forwarded to a log channel as rich embeds:

| Event | What's Logged |
|---|---|
| **Member Join** | User info, account age, updated member count |
| **Member Leave** | User info, roles held at time of leaving |
| **Message Delete** | Author, channel, full message content, attachments |
| **Message Edit** | Before/after content with jump-to-message link |
| **Nickname Change** | Old → new nickname |
| **Role Updates** | Roles added/removed from a member |
| **Voice Activity** | Join, leave, and channel switches |
| **Channel Create/Delete** | Channel name, type, category |
| **Ban/Unban** | User info with avatar |

### 🔧 Utility Layer (`utils/helpers.py`)
- **Embed factory**: `build_embed()`, `success_embed()`, `error_embed()`, `warning_embed()`, `info_embed()` — all styled with consistent branding
- **Permission helpers**: `has_mod_role()`, `has_support_role()`
- **Django REST API stubs**: `api_post()`, `api_get()` — ready for future integration with a Django backend
- **Duration formatter**: Converts seconds → human-readable strings

---

## 🗂️ Project Structure

```
VASTIK BOT/
├── bot.py              # Entry point — intents, cog loading, error handler, bot.run()
├── config.py           # All env vars loaded from .env
├── requirements.txt    # Python dependencies
├── .env                # Your secrets (never commit this)
├── .env.example        # Template for .env
├── vastik.log          # Runtime log file
├── cogs/
│   ├── welcome.py      # Onboarding & intro promotion
│   ├── moderation.py   # Kick/ban/timeout/warn/clear
│   ├── tickets.py      # Button-based ticket system
│   ├── roles.py        # Self-assign & admin role management
│   └── logging.py      # Server event logger
└── utils/
    └── helpers.py      # Shared embeds, API stubs, utilities
```

---

## ⚡ Local Setup

### Prerequisites
- **Python 3.11+** (tested on 3.13)
- A [Discord Bot Application](https://discord.com/developers/applications) with:
  - `Bot` scope + `applications.commands` scope
  - **Privileged intents** enabled: `Server Members Intent`, `Message Content Intent`

### Steps

```bash
# 1. Clone the repository
git clone https://github.com/YOUR_USERNAME/vastik-bot.git
cd vastik-bot

# 2. Create and activate virtual environment
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/Mac:
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env with your actual token, channel IDs, and role IDs

# 5. Run the bot
python bot.py
```

---

## 🚀 24/7 Deployment Guide

Running `python bot.py` on your local PC only works while your PC is on. To keep the bot online 24/7, deploy it to a cloud platform. Here are the **three best options**, ranked by ease of use:

---

### Option 1: Railway (Recommended — Easiest) ⭐

[Railway](https://railway.com) offers a generous free tier and the simplest deployment workflow.

#### Steps:

**1. Prepare your repository**

Push your code to GitHub (make sure `.env` is in `.gitignore`):

```bash
# Create .gitignore if you don't have one
echo ".env" >> .gitignore
echo ".venv/" >> .gitignore
echo "__pycache__/" >> .gitignore
echo "vastik.log" >> .gitignore

git init
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/YOUR_USERNAME/vastik-bot.git
git push -u origin main
```

**2. Create a `Procfile`** (tells Railway how to start your bot):

```
worker: python bot.py
```

> ⚠️ Use `worker` not `web` — Discord bots are background processes, not web servers.

**3. Create a `runtime.txt`** (optional, pins Python version):

```
python-3.13.13
```

**4. Deploy on Railway**

1. Go to [railway.com](https://railway.com) → Sign in with GitHub
2. Click **"New Project"** → **"Deploy from GitHub Repo"**
3. Select your `vastik-bot` repository
4. Go to the **Variables** tab and add all your `.env` variables:
   ```
   DISCORD_TOKEN=your-actual-token
   GUILD_ID=123456789012345678
   WELCOME_CHANNEL_ID=...
   INTRO_CHANNEL_ID=...
   LOG_CHANNEL_ID=...
   TICKET_CATEGORY_ID=...
   NEW_VISITOR_ROLE_ID=...
   MEMBER_ROLE_ID=...
   SUPPORT_ROLE_ID=...
   MODERATOR_ROLE_ID=...
   VERIFIED_BUYER_ROLE_ID=...
   VIP_ROLE_ID=...
   ```
5. Go to **Settings** → under **Deploy** section → make sure the **Start Command** is `python bot.py`
6. Railway will auto-deploy on every `git push` to `main`

**Pricing**: Free trial with $5 credit → Hobby plan at $5/month (more than enough for a Discord bot)

---

### Option 2: Render (Free Tier Available)

[Render](https://render.com) offers a free tier for background workers.

#### Steps:

**1. Push to GitHub** (same as Railway step 1 above)

**2. Create a `render.yaml`** (optional but recommended):

```yaml
services:
  - type: worker
    name: vastik-bot
    runtime: python
    buildCommand: pip install -r requirements.txt
    startCommand: python bot.py
    envVars:
      - key: DISCORD_TOKEN
        sync: false
      - key: GUILD_ID
        sync: false
```

**3. Deploy on Render**

1. Go to [render.com](https://render.com) → Sign in with GitHub
2. Click **"New +"** → **"Background Worker"**
3. Connect your GitHub repo
4. Set:
   - **Runtime**: Python
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `python bot.py`
5. Add all environment variables under the **Environment** tab
6. Click **"Create Background Worker"**

**Pricing**: Free tier available (spins down after inactivity, restarts on next event) → $7/month for always-on

> ⚠️ Render's free tier may spin down your bot after 15 minutes of inactivity. For a Discord bot this usually isn't an issue since it's always connected to the gateway, but if it does spin down, it'll restart automatically.

---

### Option 3: VPS (Full Control — Advanced)

For maximum control, rent a small Virtual Private Server (VPS). Good providers:
- [Hetzner](https://hetzner.com) — €3.79/month (best value)
- [DigitalOcean](https://digitalocean.com) — $4/month
- [Oracle Cloud](https://cloud.oracle.com) — **Free forever** (ARM instance, 4 CPU + 24GB RAM)

#### Steps:

**1. Set up the server**

```bash
# SSH into your VPS
ssh root@your-server-ip

# Update system
sudo apt update && sudo apt upgrade -y

# Install Python
sudo apt install python3.13 python3.13-venv python3-pip git -y
```

**2. Clone and configure**

```bash
# Clone your repo
git clone https://github.com/YOUR_USERNAME/vastik-bot.git
cd vastik-bot

# Create venv and install
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Create .env
cp .env.example .env
nano .env  # Fill in your values
```

**3. Create a systemd service** (keeps the bot running 24/7 and auto-restarts on crash):

```bash
sudo nano /etc/systemd/system/vastik-bot.service
```

Paste this:

```ini
[Unit]
Description=Vastik Discord Bot
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/root/vastik-bot
ExecStart=/root/vastik-bot/.venv/bin/python bot.py
Restart=always
RestartSec=10
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=multi-user.target
```

**4. Enable and start**

```bash
sudo systemctl daemon-reload
sudo systemctl enable vastik-bot    # Auto-start on server boot
sudo systemctl start vastik-bot     # Start now

# Check status
sudo systemctl status vastik-bot

# View logs
sudo journalctl -u vastik-bot -f
```

---

### Deployment Comparison

| Feature | Railway ⭐ | Render | VPS |
|---|---|---|---|
| **Ease of setup** | Very easy | Easy | Moderate |
| **Free tier** | $5 trial credit | Yes (limited) | Oracle Cloud only |
| **Always-on** | ✅ Yes | ⚠️ May sleep on free tier | ✅ Yes |
| **Auto-deploy on push** | ✅ Yes | ✅ Yes | ❌ Manual |
| **Auto-restart on crash** | ✅ Yes | ✅ Yes | ✅ With systemd |
| **Cost** | ~$5/month | Free–$7/month | $0–$4/month |
| **SSH access** | ❌ No | ❌ No | ✅ Full control |
| **Best for** | Quick deploys | Budget option | Full control |

---

## 📁 Files You Need for Deployment

Make sure these files exist in your repo before deploying:

| File | Purpose |
|---|---|
| `bot.py` | Main entry point |
| `config.py` | Environment variable loader |
| `requirements.txt` | Python dependencies |
| `Procfile` | Tells Railway/Render how to start (`worker: python bot.py`) |
| `.gitignore` | Excludes `.env`, `.venv/`, `__pycache__/`, `vastik.log` |
| `cogs/` | All cog modules |
| `utils/` | Helper utilities |

### Required `.gitignore`

```
.env
.venv/
__pycache__/
*.pyc
vastik.log
```

---

## 🔒 Security Reminders

- **Never** commit your `.env` file or share your bot token publicly
- If your token is ever exposed, **regenerate it immediately** from the [Discord Developer Portal](https://discord.com/developers/applications)
- Use environment variables on your hosting platform instead of `.env` files
- The `API_SECRET_KEY` is for future Django integration — keep it secure

---

## 📜 License

This project is private. All rights reserved.
