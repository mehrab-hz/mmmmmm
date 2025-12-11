import os
import re
import subprocess
from telebot import TeleBot, types

# ---------- تنظیمات ----------
BOT_TOKEN = "1178354649:AAE9DP5E3ZQtu7m0uNWLSCir1Obyma2mVq8"  # توکن رباتت
DOWNLOAD_DIR = "downloads"            # پوشه موقت دانلود
MAX_VIDEO_MB = 45                     # حداکثر حجم ویدیو برای تلگرام
MAX_AUDIO_MB = 15                     # حداکثر حجم MP3

bot = TeleBot(BOT_TOKEN, parse_mode="HTML")

# مطمئن شو پوشه دانلود وجود داره
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

# ---------- حالت کاربر (video / audio / both) ----------

user_mode = {}  # key: user_id, value: "video" | "audio" | "both"

def get_user_mode(user_id: int) -> str:
    return user_mode.get(user_id, "video")

def set_user_mode(user_id: int, mode: str):
    user_mode[user_id] = mode

# ---------- ابزار کمکی ----------

INSTAGRAM_REEL_REGEX = re.compile(
    r"(https?://(?:www\.)?instagram\.com/(?:reel|reels)/[^\s/?]+)"
)

def extract_instagram_url(text: str) -> str | None:
    if not text:
        return None
    match = INSTAGRAM_REEL_REGEX.search(text)
    return match.group(1) if match else None

def run_subprocess(cmd: list[str]) -> tuple[int, str, str]:
    completed = subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        shell=False,
    )
    return completed.returncode, completed.stdout, completed.stderr

def download_reel_with_ytdlp(url: str) -> str | None:
    """
    با yt-dlp ویدیو را به صورت mp4 دانلود می‌کند و مسیر فایل را برمی‌گرداند.
    """
    try:
        output_template = os.path.join(DOWNLOAD_DIR, "%(id)s.%(ext)s")

        cmd = [
            "yt-dlp",
            "-f", "mp4",
            "-o", output_template,
            url,
        ]

        code, out, err = run_subprocess(cmd)
        if code != 0:
            print("yt-dlp error:", err)
            return None

        files = sorted(
            [os.path.join(DOWNLOAD_DIR, f) for f in os.listdir(DOWNLOAD_DIR)],
            key=os.path.getmtime,
            reverse=True,
        )
        if not files:
            return None

        return files[0]

    except Exception as e:
        print("Exception in download_reel_with_ytdlp:", e)
        return None

def get_file_size_mb(path: str) -> float:
    try:
        return os.path.getsize(path) / (1024 * 1024)
    except FileNotFoundError:
        return 0.0

def extract_audio_ffmpeg(video_path: str) -> str | None:
    """
    با ffmpeg از فایل ویدیویی، MP3 استخراج می‌کند.
    """
    try:
        base_name = os.path.splitext(os.path.basename(video_path))[0]
        audio_path = os.path.join(DOWNLOAD_DIR, f"{base_name}.mp3")

        cmd = [
            "ffmpeg",
            "-y",
            "-i", video_path,
            "-vn",
            "-acodec", "libmp3lame",
            "-q:a", "4",
            audio_path,
        ]

        code, out, err = run_subprocess(cmd)
        if code != 0:
            print("ffmpeg error:", err)
            return None

        if not os.path.exists(audio_path):
            return None

        return audio_path

    except Exception as e:
        print("Exception in extract_audio_ffmpeg:", e)
        return None

def clean_file(path: str):
    try:
        if path and os.path.exists(path):
            os.remove(path)
    except Exception as e:
        print("Error deleting file:", e)

def build_mode_keyboard() -> types.InlineKeyboardMarkup:
    keyboard = types.InlineKeyboardMarkup(row_width=3)
    btn_video = types.InlineKeyboardButton("🎬 فقط ویدیو", callback_data="mode_video")
    btn_audio = types.InlineKeyboardButton("🎧 فقط آهنگ", callback_data="mode_audio")
    btn_both = types.InlineKeyboardButton("🎬🎧 هر دو", callback_data="mode_both")
    keyboard.add(btn_video, btn_audio, btn_both)
    return keyboard


# ---------- هندلرها ----------

@bot.message_handler(commands=["start", "help"])
def send_welcome(message: types.Message):
    text = (
        "سلام ✋\n\n"
        "لینک ریلز اینستاگرام رو برام بفرست.\n"
        "بعد از فرستادن لینک، می‌تونی انتخاب کنی فقط ویدیو، فقط آهنگ یا هر دو برات بفرستم."
    )
    bot.send_message(message.chat.id, text)

@bot.callback_query_handler(func=lambda call: call.data.startswith("mode_"))
def handle_mode_change(call: types.CallbackQuery):
    user_id = call.from_user.id
    chat_id = call.message.chat.id

    url = pending_urls.get(user_id)
    if not url:
        bot.answer_callback_query(call.id, "اول لینک ریلز رو بفرست.")
        return

    # تعیین مود بر اساس دکمه
    if call.data == "mode_video":
        mode = "video"
    elif call.data == "mode_audio":
        mode


@bot.message_handler(func=lambda m: True, content_types=["text"])
# یک دیکشنری ساده برای نگه داشتن لینک آخر هر کاربر
pending_urls = {}  # key: user_id, value: url

pending_urls = {}  # دیکشنری سراسری؛ بالای هندلرها تعریف کن

@bot.message_handler(func=lambda m: True, content_types=["text"])
def handle_text(message: types.Message):
    print("New message:", message.text)

    url = extract_instagram_url(message.text)
    if not url:
        bot.reply_to(
            message,
            "لطفاً یک لینک معتبر ریلز اینستاگرام بفرست 🙏\n"
            "مثال:\nhttps://www.instagram.com/reel/XXXXXXXXX/"
        )
        return

    user_id = message.from_user.id
    pending_urls[user_id] = url
    print(f"Saved URL for {user_id} -> {url}")

    keyboard = build_mode_keyboard()
    bot.reply_to(
        message,
        "حالا انتخاب کن چی برات بفرستم:",
        reply_markup=keyboard,
    )



# ---------- استارت ربات ----------

if __name__ == "__main__":
    print("Bot is running...")
    bot.infinity_polling(skip_pending=True, timeout=20)
