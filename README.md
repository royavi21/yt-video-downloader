# YT Downloader
**Made by [Avijit Roy](https://github.com/royavi21)**

A modern desktop-style YouTube downloader app powered by `yt-dlp`.

---

## Requirements

- **Python 3.8+** — [Download](https://python.org)
- **yt-dlp.exe** — [Download latest release](https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp.exe)
- **FFmpeg** (recommended for merging video+audio) — [Download](https://ffmpeg.org/download.html)
  - Add `ffmpeg.exe` to the same folder OR to your system PATH

---

## Setup

1. Download `yt-dlp.exe` and place it in this folder.
2. Optionally add `ffmpeg.exe` to this folder for best quality merging.
3. Double-click **START.bat** to launch.

Your browser will open automatically at `http://localhost:7860`.

---

## Features

| Feature | Details |
|---|---|
| Download Mode | Video+Audio / Video Only / Audio Only (MP3) |
| Quality Selector | Choose resolution (4K, 1080p, 720p…) or Best |
| Default | Best quality video + audio merged |
| Output Folder | `downloads/video/` (auto-created) |

---

## Folder Structure

```
YT-Downloader/
├── app.py          ← Python backend server
├── index.html      ← Web UI
├── START.bat       ← Windows launcher
├── yt-dlp.exe      ← Place here (download separately)
├── ffmpeg.exe      ← Optional but recommended
└── downloads/
    └── video/      ← Your downloaded files appear here
```

---

*Made by [Avijit Roy](https://github.com/royavi21)*
