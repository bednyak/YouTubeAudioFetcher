import threading
import signal
import sys
import tkinter as tk
from tkinter import filedialog, messagebox
from tkinter import ttk
import yt_dlp


# ---------- CONSOLE LOG HELPERS ----------

def log_info(msg: str) -> None:
    print(f"[INFO] {msg}")


def log_error(msg: str, exc: Exception | None = None) -> None:
    if exc:
        print(f"[ERROR] {msg}: {exc}")
        messagebox.showerror("Error", f"{msg}\n\n{exc}")
    else:
        print(f"[ERROR] {msg}")
        messagebox.showerror("Error", msg)


# ---------- GUI FUNCTIONS ----------

def choose_folder() -> None:
    folder = filedialog.askdirectory()
    if folder:
        output_path_var.set(folder)


def progress_hook(d: dict) -> None:
    """Called by yt-dlp during download and conversion."""
    status = d.get("status")

    if status == "downloading":
        percent_str = d.get("_percent_str", "0%").strip().replace("%", "")
        try:
            percent = float(percent_str)
        except ValueError:
            percent = 0.0

        # Use `after` with function + args instead of lambda
        root.after(0, progress_var.set, percent)
        root.after(0, status_var.set, "Downloading...")

    elif status == "finished":
        root.after(0, status_var.set, "Fetching audio from video and convert to mp3...")
        root.after(0, progress_var.set, 100.0)


def fetch_video() -> None:
    url = url_var.get().strip()
    output_path = output_path_var.get().strip()

    if not url:
        messagebox.showerror("Error", "Please enter a YouTube video URL.")
        return

    if not output_path:
        messagebox.showerror("Error", "Please choose an output folder.")
        return

    fetch_button.config(state="disabled")
    fetch_button.config(text="Fetching...")
    progress_var.set(0.0)
    status_var.set("Starting...")

    def run_download() -> None:
        try:
            log_info(f"Start download: url={url}, output={output_path}")

            ydl_opts = {
                "format": "bestaudio/best",
                "outtmpl": f"{output_path}/%(title)s.%(ext)s",
                "progress_hooks": [progress_hook],
                "postprocessors": [
                    {
                        "key": "FFmpegExtractAudio",
                        "preferredcodec": "mp3",
                        "preferredquality": "320",  # maximum mp3 quality
                    }
                ],
            }

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])

            log_info("Download & conversion completed successfully.")
            root.after(
                0,
                messagebox.showinfo,
                "Completed",
                "Audio has been fetched and converted to mp3.",
            )

        except yt_dlp.utils.DownloadError as e:
            log_error("DownloadError while processing video.", e)
        except Exception as e:
            log_error("Unexpected error while processing video.", e)
        finally:
            root.after(0, fetch_button.config, {"state": "normal"})
            root.after(0, fetch_button.config, {"text": "Fetch"})
            root.after(0, status_var.set, "")
            root.after(0, progress_var.set, 0.0)

    threading.Thread(target=run_download, daemon=True).start()


def close_app() -> None:
    """Close app gracefully (used by Close button and window X)."""
    log_info("Closing application...")
    try:
        root.quit()
        root.destroy()
    except RuntimeError:
        # root may already be destroyed during shutdown
        pass


# ---------- GUI ----------

root = tk.Tk(className="YouTubeAudioFetcher")
root.title("YouTube Audio Fetcher")
root.geometry("650x300")

# Handle window close (X button)
root.protocol("WM_DELETE_WINDOW", close_app)


# Handle Ctrl+C in console and graceful termination
def handle_signal(_sig, _frame) -> None:
    print(f"Received signal {_sig}, scheduling app close...")
    try:
        root.after(0, lambda: close_app())
    except RuntimeError:
        sys.exit(0)


signal.signal(signal.SIGINT, handle_signal)   # Ctrl+C
signal.signal(signal.SIGTERM, handle_signal)  # “polite” kill from outside

# Variables
url_var = tk.StringVar()
output_path_var = tk.StringVar()
progress_var = tk.DoubleVar(value=0.0)
status_var = tk.StringVar(value="")

# URL label + entry
url_label = tk.Label(root, text="YouTube video URL:")
url_label.pack(anchor="w", padx=10, pady=(10, 0))

url_entry = tk.Entry(root, textvariable=url_var, width=80)
url_entry.pack(anchor="w", padx=10, pady=5)

# Folder label + entry + button
folder_label = tk.Label(root, text="Output Folder:")
folder_label.pack(anchor="w", padx=10, pady=(10, 0))

folder_frame = tk.Frame(root)
folder_frame.pack(anchor="w", padx=10, pady=5, fill="x")

folder_entry = tk.Entry(folder_frame, textvariable=output_path_var, width=60)
folder_entry.pack(side="left", expand=True, fill="x")

folder_button = tk.Button(folder_frame, text="Browse...", command=choose_folder)
folder_button.pack(side="left", padx=5)

# Progress bar
progress_label = tk.Label(root, text="Progress:")
progress_label.pack(anchor="w", padx=10, pady=(10, 0))

progress_bar = ttk.Progressbar(
    root,
    variable=progress_var,
    orient="horizontal",
    length=500,
    mode="determinate",
    maximum=100,
)
progress_bar.pack(anchor="w", padx=10, pady=5)

# Status
status_label = tk.Label(root, textvariable=status_var)
status_label.pack(anchor="w", padx=10, pady=(0, 10))

# Buttons
buttons_frame = tk.Frame(root)
buttons_frame.pack(pady=10)

fetch_button = tk.Button(buttons_frame, text="Convert", width=12, command=fetch_video)
fetch_button.pack(side="left", padx=10)

close_button = tk.Button(buttons_frame, text="Close", width=12, command=close_app)
close_button.pack(side="left", padx=10)

root.mainloop()
