import os, tempfile
from pathlib import Path
import requests
from bot import OWNER_ID, add_to_queue

TOKEN = os.environ["BOT_TOKEN"]
API = f"https://api.telegram.org/bot{TOKEN}"


def call(method, **data):
    return requests.post(f"{API}/{method}", json=data, timeout=60).json()["result"]


for update in call("getUpdates"):
    call("getUpdates", offset=update["update_id"] + 1, limit=1)  # never process twice
    msg = update.get("message", {})
    media = msg.get("video") or msg.get("document")
    if not media or msg["from"]["id"] != OWNER_ID:
        continue
    try:
        path = call("getFile", file_id=media["file_id"])["file_path"]
        with tempfile.TemporaryDirectory() as folder:
            video = Path(folder) / "reel.mp4"
            video.write_bytes(requests.get(
                f"https://api.telegram.org/file/bot{TOKEN}/{path}", timeout=300).content)
            caption, due = add_to_queue(video, msg.get("caption"))
        text = f"Queued for {due} (UTC).\n\n{caption}"
    except Exception as error:
        text = f"Failed ({type(error).__name__}). Check Buffer before resending."
    call("sendMessage", chat_id=OWNER_ID, text=text[:4000])
