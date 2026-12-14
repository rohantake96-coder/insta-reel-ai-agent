"""Telegram video -> AI caption -> Buffer queue -> Instagram Reel."""
import asyncio, json, logging, os, tempfile
from pathlib import Path

import cloudinary.uploader
import requests
from dotenv import load_dotenv
import base64, re
import cv2
from groq import Groq
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

load_dotenv()
import cloudinary
cloudinary.reset_config()  # re-read CLOUDINARY_URL now that .env is loaded
logging.basicConfig(level=logging.WARNING)  # INFO logs would expose the bot token

OWNER_ID = int(os.getenv("OWNER_ID") or 0)
BUFFER_KEY = os.environ["BUFFER_API_KEY"]
MODEL = os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b")
ai = Groq(api_key=os.environ["GROQ_API_KEY"])
# cloudinary reads CLOUDINARY_URL from .env


def buffer(query):
    reply = requests.post("https://api.buffer.com", json={"query": query}, timeout=60,
                          headers={"Authorization": f"Bearer {BUFFER_KEY}"})
    body = reply.json()
    if not reply.ok or body.get("errors"):
        raise RuntimeError(f"Buffer error: {body}")
    return body["data"]


def instagram_channel():
    for org in buffer("query { account { organizations { id } } }")["account"]["organizations"]:
        query = "query { channels(input: {organizationId: %s}) { id service } }"
        for channel in buffer(query % json.dumps(org["id"]))["channels"]:
            if channel["service"] == "instagram":
                return channel["id"]
    raise RuntimeError("No Instagram channel found in Buffer")


def write_caption(video: Path, hint: str):
    prompt = ("These are frames from one Instagram Reel. Write a caption: one or two "
              "natural sentences, then 5 relevant hashtags. Do not invent places or names. "
              f"Return only the caption. Notes from the creator: {hint or 'none'}")
    content = [{"type": "text", "text": prompt}]
    clip = cv2.VideoCapture(str(video))
    total = int(clip.get(cv2.CAP_PROP_FRAME_COUNT))
    for position in (0.2, 0.5, 0.8):
        clip.set(cv2.CAP_PROP_POS_FRAMES, int(total * position))
        ok, frame = clip.read()
        if not ok:
            continue
        height, width = frame.shape[:2]
        scale = 512 / max(height, width)
        frame = cv2.resize(frame, None, fx=scale, fy=scale)
        data = base64.b64encode(cv2.imencode(".jpg", frame)[1].tobytes()).decode()
        content.append({"type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{data}"}})
    clip.release()
    reply = ai.chat.completions.create(
        model=MODEL, messages=[{"role": "user", "content": content}],
        reasoning_effort="none")
    text = reply.choices[0].message.content
    return re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()

def add_to_queue(video: Path, hint: str):
    channel = instagram_channel()
    caption = write_caption(video, hint)
    url = cloudinary.uploader.upload(str(video), resource_type="video")["secure_url"]
    result = buffer('''mutation {
      createPost(input: {
        channelId: %s, text: %s, schedulingType: automatic, mode: addToQueue,
        metadata: { instagram: { type: reel, shouldShareToFeed: true } },
        assets: [ { video: { url: %s } } ]
      }) {
        ... on PostActionSuccess { post { dueAt } }
        ... on MutationError { message }
      }
    }''' % (json.dumps(channel), json.dumps(caption), json.dumps(url)))["createPost"]
    if "message" in result:
        raise RuntimeError(result["message"])
    return caption, result["post"]["dueAt"]


async def my_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"Your ID: {update.effective_user.id}")


async def handle_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message
    if update.effective_user.id != OWNER_ID:
        return
    media = msg.video or msg.document
    if media.file_size > 20 * 1024 * 1024:
        await msg.reply_text("Too big: the limit is 20 MB.")
        return
    await msg.reply_text("Writing the caption...")
    try:
        with tempfile.TemporaryDirectory() as folder:
            video = Path(folder) / "reel.mp4"
            await (await media.get_file()).download_to_drive(video)
            caption, due = await asyncio.to_thread(add_to_queue, video, msg.caption)
        await msg.reply_text(f"Queued for {due} (UTC).\n\n{caption}"[:4000])
    except Exception as error:
        await msg.reply_text(f"Failed: {error}"[:1000])


def main():
    app = Application.builder().token(os.environ["BOT_TOKEN"]).build()
    app.add_handler(CommandHandler("id", my_id))
    app.add_handler(MessageHandler(filters.VIDEO | filters.Document.VIDEO, handle_video))
    app.run_polling()


if __name__ == "__main__":
    main()