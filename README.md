# AI Reel Agent

A Telegram bot that writes captions for short videos with AI and schedules them as Instagram Reels. No Facebook account needed.

## How it works
Telegram video → Groq (caption) → Cloudinary (video link) → Buffer (schedule) → Instagram

## APIs and services

| Service | Used for | Get the key from | Variable |
|---|---|---|---|
| Telegram Bot API | Receiving videos | @BotFather on Telegram | `BOT_TOKEN` |
| Groq | Captions from video frames | https://console.groq.com/keys | `GROQ_API_KEY` |
| Cloudinary | Video hosting | https://cloudinary.com | `CLOUDINARY_URL` |
| Buffer | Scheduling and publishing | https://publish.buffer.com/settings/api | `BUFFER_API_KEY` |

`OWNER_ID` is your Telegram ID. Run the bot and send `/id` to get it.

## Requirements
- Python 3.12 or newer
- Instagram professional account connected to Buffer
- Videos in MP4 format, under 20 MB

## Run locally
1. `pip install -r requirements.txt`
2. Copy `.env.example` to `.env` and fill in the keys.
3. `python bot.py`
4. Send `/id` to your bot, set `OWNER_ID`, and restart.

## Deploy with GitHub Actions
This runs the agent without a laptop. Use a **private** repository.

1. Upload `bot.py`, `run_once.py` and `requirements.txt`.
2. Add the five variables under Settings → Secrets and variables → Actions.
3. Create `.github/workflows/agent.yml`:

```yaml
name: reel-agent
on:
  schedule:
    - cron: "17 */2 * * *"
  workflow_dispatch:
jobs:
  run:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install -r requirements.txt
      - run: python run_once.py
        env:
          BOT_TOKEN: ${{ secrets.BOT_TOKEN }}
          OWNER_ID: ${{ secrets.OWNER_ID }}
          BUFFER_API_KEY: ${{ secrets.BUFFER_API_KEY }}
          GROQ_API_KEY: ${{ secrets.GROQ_API_KEY }}
          CLOUDINARY_URL: ${{ secrets.CLOUDINARY_URL }}
```

4. Open Actions → reel-agent → Run workflow, or wait for the scheduled run.

## Limitations
- Captions are based on 3 frames, so review them in Buffer.
- Buffer's free plan holds 10 scheduled posts.
- Scheduled GitHub runs can be delayed.

## License
MIT. See [LICENSE](LICENSE).
