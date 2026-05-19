import subprocess
import json
import os
import platform
import mimetypes
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs, quote
import threading

YT_DLP = "yt-dlp.exe"


def get_system_download_dir():
    """Return the system's native Videos or Downloads folder."""
    system = platform.system()
    home = os.path.expanduser("~")

    if system == "Windows":
        videos = os.path.join(home, "Videos")
        if os.path.isdir(videos):
            return videos
        downloads = os.path.join(home, "Downloads")
        return downloads if os.path.isdir(downloads) else home

    elif system == "Darwin":
        movies = os.path.join(home, "Movies")
        return movies if os.path.isdir(movies) else os.path.join(home, "Downloads")

    else:  # Linux / Android Termux
        for p in ["/sdcard/Movies", "/sdcard/DCIM", "/sdcard/Download"]:
            if os.path.isdir(p):
                return p
        xdg = os.environ.get("XDG_VIDEOS_DIR", "")
        if xdg and os.path.isdir(xdg):
            return xdg
        videos = os.path.join(home, "Videos")
        return videos if os.path.isdir(videos) else os.path.join(home, "Downloads")


DOWNLOAD_DIR = get_system_download_dir()
os.makedirs(DOWNLOAD_DIR, exist_ok=True)


def get_video_info(url):
    try:
        result = subprocess.run(
            [YT_DLP, "--dump-json", "--no-playlist", url],
            capture_output=True, text=True, timeout=30
        )
        if result.returncode != 0:
            return {"error": result.stderr.strip() or "Failed to fetch video info."}
        data = json.loads(result.stdout)

        formats = data.get("formats", [])
        video_qualities = {}
        audio_formats = []

        for f in formats:
            height = f.get("height")
            vcodec = f.get("vcodec", "none")
            acodec = f.get("acodec", "none")
            fmt_id = f.get("format_id")
            ext = f.get("ext", "mp4")
            filesize = f.get("filesize") or f.get("filesize_approx")

            if vcodec != "none" and height:
                key = f"{height}p"
                if key not in video_qualities:
                    video_qualities[key] = {"label": key, "height": height,
                                            "format_id": fmt_id, "ext": ext, "filesize": filesize}
            if acodec != "none" and vcodec == "none":
                abr = f.get("abr", 0)
                audio_formats.append({"label": f"{int(abr)}kbps" if abr else "Audio",
                                      "format_id": fmt_id, "ext": ext,
                                      "filesize": filesize, "abr": abr})

        sorted_video = sorted(video_qualities.values(), key=lambda x: x["height"], reverse=True)
        sorted_audio = sorted(audio_formats, key=lambda x: x.get("abr", 0), reverse=True)

        seen_abr, unique_audio = set(), []
        for a in sorted_audio:
            abr = a.get("abr", 0)
            if abr not in seen_abr:
                seen_abr.add(abr)
                unique_audio.append(a)

        return {
            "title": data.get("title", "Unknown Title"),
            "thumbnail": data.get("thumbnail", ""),
            "duration": data.get("duration", 0),
            "uploader": data.get("uploader", "Unknown"),
            "view_count": data.get("view_count", 0),
            "video_qualities": sorted_video,
            "audio_formats": unique_audio[:5],
            "save_dir": DOWNLOAD_DIR
        }
    except subprocess.TimeoutExpired:
        return {"error": "Request timed out. Check the URL and try again."}
    except Exception as e:
        return {"error": str(e)}


def download_video(url, mode, format_id=None, quality=None):
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)
    output_template = os.path.join(DOWNLOAD_DIR, "%(title)s.%(ext)s")
    cmd = [YT_DLP, "--no-playlist", "--print", "after_move:filepath"]

    if mode == "audio":
        cmd += ["-x", "--audio-format", "mp3", "--audio-quality", "0"]
    elif mode == "video_only":
        cmd += ["-f", format_id] if format_id else ["-f", "bestvideo[ext=mp4]/bestvideo"]
    else:
        if quality and quality != "best":
            h = quality.replace("p", "")
            cmd += ["-f", f"bestvideo[height<={h}][ext=mp4]+bestaudio[ext=m4a]/bestvideo[height<={h}]+bestaudio/best[height<={h}]"]
        else:
            cmd += ["-f", "bestvideo[ext=mp4]+bestaudio[ext=m4a]/bestvideo+bestaudio/best"]

    cmd += ["-o", output_template]
    if mode != "audio":
        cmd += ["--merge-output-format", "mp4"]
    cmd.append(url)

    try:
        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   text=True, bufsize=1)
        output_lines, final_path = [], None
        for line in process.stdout:
            s = line.strip()
            output_lines.append(s)
            if s and os.path.isfile(s):
                final_path = s
        process.wait()

        if process.returncode == 0:
            return {"success": True, "message": "Download complete!",
                    "save_dir": DOWNLOAD_DIR, "filepath": final_path}
        else:
            return {"success": False, "error": "\n".join(output_lines[-10:])}
    except FileNotFoundError:
        return {"success": False, "error": "yt-dlp.exe not found. Place yt-dlp.exe in the same folder."}
    except Exception as e:
        return {"success": False, "error": str(e)}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def send_json(self, data, status=200):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def send_file_content(self, filepath):
        with open(filepath, "rb") as f:
            content = f.read()
        ext = filepath.rsplit(".", 1)[-1].lower()
        mime = {"html": "text/html", "js": "text/javascript", "css": "text/css"}.get(ext, "text/plain")
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def serve_download(self, filepath):
        if not filepath or not os.path.isfile(filepath):
            self.send_response(404)
            self.end_headers()
            return
        filename = os.path.basename(filepath)
        size = os.path.getsize(filepath)
        mime, _ = mimetypes.guess_type(filepath)
        mime = mime or "application/octet-stream"
        encoded_name = quote(filename)
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(size))
        self.send_header("Content-Disposition",
            f'attachment; filename="{filename}"; filename*=UTF-8\'\'{encoded_name}')
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        with open(filepath, "rb") as f:
            while True:
                chunk = f.read(65536)
                if not chunk:
                    break
                self.wfile.write(chunk)

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        if path in ("/", "/index.html"):
            self.send_file_content(
                os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html"))
        elif path == "/api/info":
            url = qs.get("url", [""])[0]
            self.send_json({"error": "No URL"} if not url else get_video_info(url))
        elif path == "/api/savedir":
            self.send_json({"save_dir": DOWNLOAD_DIR, "platform": platform.system()})
        elif path == "/api/fetch_file":
            self.serve_download(qs.get("path", [""])[0])
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        if urlparse(self.path).path == "/api/download":
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length))
            url = body.get("url", "")
            if not url:
                self.send_json({"error": "No URL provided"}, 400)
                return
            self.send_json(download_video(url, body.get("mode", "video_audio"),
                                          body.get("format_id"), body.get("quality", "best")))
        else:
            self.send_response(404)
            self.end_headers()


def run():
    port = 7860
    server = HTTPServer(("0.0.0.0", port), Handler)
    print(f"\n  ╔══════════════════════════════════════╗")
    print(f"  ║    YT Downloader  —  Avijit Roy      ║")
    print(f"  ╚══════════════════════════════════════╝")
    print(f"\n  🌐  Browser  : http://localhost:{port}")
    print(f"  📱  Mobile   : http://<your-pc-ip>:{port}")
    print(f"  📁  Saving to: {DOWNLOAD_DIR}")
    print(f"\n  Press Ctrl+C to stop.\n")
    import webbrowser
    threading.Timer(0.6, lambda: webbrowser.open(f"http://localhost:{port}")).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n  Bye!")


if __name__ == "__main__":
    run()
