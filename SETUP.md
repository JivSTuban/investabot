# InvestaBot Setup Guide

Complete guide to set up and run InvestaBot 24/7 on your Mac Mini.

## Prerequisites

- **Mac Mini** (macOS 11+)
- **Python 3.9+** (`python3 --version`)
- **Git** (for cloning and updates)
- Discord bot token and channel ID
- API keys: Polygon, Perplexity (CoinGecko is free)

## 1. Initial Setup

### Clone the repository

```bash
cd ~/projects  # or wherever you keep code
git clone https://github.com/jivtuban/investabot.git
cd investabot
```

### Create virtual environment

```bash
python3 -m venv venv
source venv/bin/activate
```

### Install dependencies

```bash
pip install -r requirements.txt
```

### Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` and fill in your API keys:

```bash
nano .env
```

**Required keys:**

| Key | How to Get |
|---|---|
| `DISCORD_TOKEN` | [Discord Developer Portal](https://discord.com/developers/applications) → Your Bot → TOKEN |
| `DISCORD_CHANNEL_ID` | Right-click Discord channel → Copy ID (enable Developer Mode in User Settings) |
| `POLYGON_API_KEY` | [polygon.io](https://polygon.io) (free tier available) |
| `PERPLEXITY_API_KEY` | [perplexity.ai/settings/api](https://perplexity.ai/settings/api) |

**Optional (defaults provided):**
- `SIGNAL_CONFIDENCE_THRESHOLD=60` (0-100)
- `ATR_TARGET_MULTIPLIER=1.5` (profit target multiple)
- `DATABASE_PATH=investabot.db`

### Test the bot locally

```bash
source venv/bin/activate
python main.py
```

You should see:
```
Logged in as: InvestaBot#1234
Synced commands
```

Press `Ctrl+C` to stop. If you see errors, check:
1. `.env` file has all required keys
2. API keys are valid
3. Discord token is correct

## 2. Run 24/7 on Mac Mini (Using launchd)

macOS uses `launchd` to manage background services. This approach ensures the bot restarts automatically if it crashes or if the Mac reboots.

### Create launchd plist file

```bash
nano ~/Library/LaunchAgents/com.investabot.plist
```

Paste this configuration (replace `YOUR_USERNAME` with your actual Mac username):

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.investabot</string>
    
    <key>ProgramArguments</key>
    <array>
        <string>/Users/YOUR_USERNAME/projects/investabot/venv/bin/python3</string>
        <string>/Users/YOUR_USERNAME/projects/investabot/main.py</string>
    </array>
    
    <key>WorkingDirectory</key>
    <string>/Users/YOUR_USERNAME/projects/investabot</string>
    
    <key>EnvironmentVariables</key>
    <dict>
        <key>PATH</key>
        <string>/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin</string>
    </dict>
    
    <key>StandardOutPath</key>
    <string>/Users/YOUR_USERNAME/projects/investabot/logs/stdout.log</string>
    
    <key>StandardErrorPath</key>
    <string>/Users/YOUR_USERNAME/projects/investabot/logs/stderr.log</string>
    
    <key>RunAtLoad</key>
    <true/>
    
    <key>KeepAlive</key>
    <dict>
        <key>SuccessfulExit</key>
        <false/>
    </dict>
    
    <key>ThrottleInterval</key>
    <integer>60</integer>
</dict>
</plist>
```

**Key settings:**
- `RunAtLoad` — Starts bot when Mac logs in
- `KeepAlive` with `SuccessfulExit=false` — Restarts bot if it crashes
- `ThrottleInterval` — Waits 60 seconds before restarting after crash
- Logs output to `logs/stdout.log` and `logs/stderr.log`

### Create logs directory

```bash
mkdir -p ~/projects/investabot/logs
```

### Load the service

```bash
launchctl load ~/Library/LaunchAgents/com.investabot.plist
```

### Verify it's running

```bash
# Check if service loaded
launchctl list | grep investabot

# View logs
tail -f ~/projects/investabot/logs/stdout.log
tail -f ~/projects/investabot/logs/stderr.log

# Check if process is running
ps aux | grep "investabot/main.py"
```

### Stop the bot

```bash
launchctl unload ~/Library/LaunchAgents/com.investabot.plist
```

### Restart the bot

```bash
launchctl unload ~/Library/LaunchAgents/com.investabot.plist
launchctl load ~/Library/LaunchAgents/com.investabot.plist
```

## 3. Verify Bot is Running

1. **Check Discord** — Bot should show as online in your Discord server
2. **Test a command** — Type `/analyze AAPL` in the bot channel
3. **View logs** — `tail -f ~/projects/investabot/logs/stdout.log`

## 4. Update the Bot

When you push new code to GitHub:

```bash
cd ~/projects/investabot
source venv/bin/activate

# Pull latest changes
git pull origin main

# Install any new dependencies
pip install -r requirements.txt

# Restart the service
launchctl unload ~/Library/LaunchAgents/com.investabot.plist
launchctl load ~/Library/LaunchAgents/com.investabot.plist

# Verify it restarted
sleep 2
ps aux | grep "investabot/main.py"
```

## 5. Troubleshooting

### Bot not starting

1. Check logs: `tail -100 ~/projects/investabot/logs/stderr.log`
2. Verify `.env` file exists and has all required keys
3. Test Python works: `~/projects/investabot/venv/bin/python3 --version`
4. Manually run: `cd ~/projects/investabot && source venv/bin/activate && python main.py`

### Bot keeps crashing

1. Check logs for error message
2. Verify API keys are valid (try `/analyze AAPL`)
3. Check internet connection on Mac Mini
4. Increase `ThrottleInterval` in plist to 300 (5 minutes) to reduce restart spam

### Can't access Discord channel

1. Verify `DISCORD_CHANNEL_ID` is correct
2. Check bot has "Send Messages" permission in channel
3. Verify bot token hasn't been revoked in Developer Portal

### No signals being posted

1. Check `/accuracy` command shows signal history
2. Verify `SIGNAL_CONFIDENCE_THRESHOLD` is reasonable (default 60)
3. Check logs: `tail -100 ~/projects/investabot/logs/stdout.log`

### Scheduled jobs not running at expected times

1. Verify system timezone: `date` (should match `America/New_York` in code)
2. Check Mac Mini isn't in sleep mode (System Preferences → Energy Saver)
3. Verify network connectivity (API calls need internet)

## 6. Mac Mini Power & Sleep Settings

For 24/7 operation, adjust power settings:

1. **System Preferences** → **Energy Saver**
   - Uncheck "Put hard disks to sleep when possible"
   - Set "Computer sleep" to "Never"
   - Set "Display sleep" to your preference

2. **System Preferences** → **General** → **Login Items**
   - Add your user account (launchd will handle startup)

## 7. Optional: Monitor with Activity Monitor

To visually confirm the bot is running:

1. Open **Activity Monitor** (Cmd+Space, type "Activity Monitor")
2. Search for `python`
3. You should see `main.py` in the list
4. Check "% CPU" and "Memory" usage (should be low when idle)

## 8. Pushing to GitHub

First time:

```bash
cd ~/projects/investabot
git remote add origin https://github.com/YOUR_USERNAME/investabot.git
git branch -M main
git push -u origin main
```

After making changes:

```bash
cd ~/projects/investabot
git add .
git commit -m "your message"
git push origin main
```

**Do NOT commit `.env` file!** It's in `.gitignore` to protect your API keys.

## 9. Scheduled Jobs Reference

The bot runs these automatically:

| Time | Job | Description |
|---|---|---|
| 6:30 AM ET (weekdays) | `run_watchlist_scan` | Scans all tickers in your watchlist |
| 6:30 AM ET (weekdays) | `run_top_movers_scan` | Scans daily gainers/losers |
| 9:30 AM ET (weekdays) | `run_universe_scan` | Scans S&P 500 + custom universe for reversals |
| Every 4 hours | `run_crypto_scan` | Scans BTC, ETH, SOL for swing signals |
| Midnight daily | `log_pending_outcomes` | Records 7-day and 30-day prices for accuracy tracking |

## 10. Commands Reference

| Command | Example | Purpose |
|---|---|---|
| `/analyze` | `/analyze AAPL` | Full technical + sentiment analysis |
| `/watchlist add` | `/watchlist add AAPL` | Add ticker to watchlist |
| `/watchlist remove` | `/watchlist remove AAPL` | Remove from watchlist |
| `/watchlist show` | `/watchlist show` | List all watched tickers |
| `/universe add` | `/universe add AAPL` | Add custom ticker to reversal scan universe |
| `/universe remove` | `/universe remove AAPL` | Remove custom ticker |
| `/universe show` | `/universe show` | Show S&P 500 base + custom tickers |
| `/signals` | `/signals` | Recent signals (last 24h) |
| `/accuracy` | `/accuracy` | Signal hit rate by type |
| `/hold` | `/hold AAPL` | Recommended hold duration for a signal |

---

**Questions?** Check the README for signal logic details, or review logs for specific errors.
