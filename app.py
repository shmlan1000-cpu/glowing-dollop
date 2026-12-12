import queue
import shutil
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from urllib.parse import urlsplit

import yt_dlp


def is_youtube_url(url):
    try:
        parsed = urlsplit(url)
        host = (parsed.hostname or "").lower()
        return (
            parsed.scheme in ("http", "https")
            and (host == "youtube.com" or host.endswith(".youtube.com") or host == "youtu.be")
            and bool(parsed.path.strip("/"))
        )
    except ValueError:
        return False


def download_audio(url, destination, events):
    def progress(status):
        if status["status"] == "downloading":
            total = status.get("total_bytes") or status.get("total_bytes_estimate")
            if total:
                percent = min(100, status.get("downloaded_bytes", 0) * 100 / total)
                events.put(("progress", f"جاري التحميل: {percent:.0f}%"))
        elif status["status"] == "finished":
            events.put(("progress", "اكتمل التحميل، جارٍ تحويل الصوت إلى MP3..."))

    options = {
        "format": "bestaudio/best",
        "outtmpl": str(Path(destination) / "%(title).200B [%(id)s].%(ext)s"),
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "progress_hooks": [progress],
        "postprocessors": [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "192",
        }],
    }
    try:
        with yt_dlp.YoutubeDL(options) as downloader:
            downloader.download([url])
        events.put(("done", "تم تنزيل الملف وتحويله إلى MP3 بنجاح."))
    except Exception as error:
        events.put(("error", str(error)))


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("تحميل صوت يوتيوب")
        self.resizable(False, False)
        self.events = queue.Queue()
        self.url = tk.StringVar()
        downloads = Path.home() / "Downloads"
        self.destination = tk.StringVar(value=str(downloads if downloads.is_dir() else Path.home()))
        self.status = tk.StringVar(value="أدخل رابط فيديو واختر مجلد الحفظ.")

        frame = ttk.Frame(self, padding=20)
        frame.grid(sticky="nsew")
        ttk.Label(frame, text="رابط فيديو يوتيوب").grid(row=0, column=0, columnspan=2, sticky="e")
        ttk.Entry(frame, textvariable=self.url, width=60, justify="right").grid(
            row=1, column=0, columnspan=2, sticky="ew", pady=(4, 12)
        )
        ttk.Label(frame, text="مجلد الحفظ").grid(row=2, column=0, columnspan=2, sticky="e")
        ttk.Entry(frame, textvariable=self.destination, width=48).grid(row=3, column=0, sticky="ew")
        ttk.Button(frame, text="اختيار...", command=self.choose_directory).grid(row=3, column=1, padx=(8, 0))
        self.button = ttk.Button(frame, text="تحميل MP3", command=self.start_download)
        self.button.grid(row=4, column=0, columnspan=2, pady=14)
        ttk.Label(frame, textvariable=self.status, wraplength=450, justify="right").grid(
            row=5, column=0, columnspan=2, sticky="e"
        )
        self.after(100, self.poll_events)

    def choose_directory(self):
        directory = filedialog.askdirectory(initialdir=self.destination.get())
        if directory:
            self.destination.set(directory)

    def start_download(self):
        url = self.url.get().strip()
        destination = self.destination.get().strip()
        if not is_youtube_url(url):
            messagebox.showerror("رابط غير صالح", "أدخل رابط فيديو صحيحاً من يوتيوب.")
            return
        if not Path(destination).is_dir() or not destination:
            messagebox.showerror("مجلد غير صالح", "اختر مجلداً موجوداً لحفظ الملف.")
            return
        if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
            messagebox.showerror("FFmpeg غير موجود", "ثبّت FFmpeg وأضفه إلى PATH ثم أعد تشغيل البرنامج.")
            return
        self.button.config(state="disabled")
        self.status.set("جارٍ بدء التحميل...")
        threading.Thread(target=download_audio, args=(url, destination, self.events), daemon=True).start()

    def poll_events(self):
        try:
            while True:
                kind, text = self.events.get_nowait()
                self.status.set(text)
                if kind in ("done", "error"):
                    self.button.config(state="normal")
                    if kind == "error":
                        messagebox.showerror("تعذّر التحميل", text)
        except queue.Empty:
            pass
        self.after(100, self.poll_events)


if __name__ == "__main__":
    App().mainloop()
