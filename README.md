# AI Reel Agent

A Telegram bot that writes captions for short videos and schedules them as Instagram Reels.

## Features
- AI captions and hashtags from video frames
- Automatic scheduling through Buffer
- Accepts videos only from the owner's Telegram account

## How it works
1. Send a video to the Telegram bot.
2. A vision model on Groq reads 3 frames and writes a caption.
3. The video is uploaded to Cloudinary.
4. Buffer queues it and publishes it at the scheduled time.

## Tech stack
Python, Telegram Bot API, Groq, OpenCV, Cloudinary, Buffer GraphQL API

## Setup
1. `pip install -r requirements.txt`
2. Copy `.env.example` to `.env` and add your keys.
3. Connect Instagram to Buffer and set a posting schedule.
4. Run `python bot.py`, send `/id` to your bot, add the number as `OWNER_ID` and restart.

## License
MIT. See [LICENSE](LICENSE).
