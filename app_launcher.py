import json
import os
import string
import sys
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import webview

AUDIO_EXTS = {".mp3", ".wav", ".ogg", ".flac", ".m4a", ".aac", ".wma", ".opus"}

def resource_path(filename):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, filename)

class LocalAudioHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path != "/audio":
            self.send_response(404)
            self.end_headers()
            return
        qs = urllib.parse.parse_qs(parsed.query)
        file_path = qs.get("path", [""])[0]
        if not file_path or not os.path.isfile(file_path):
            self.send_response(404)
            self.end_headers()
            return
        ext = os.path.splitext(file_path)[1].lower()
        mime_map = {
            ".mp3": "audio/mpeg",
            ".wav": "audio/wav",
            ".ogg": "audio/ogg",
            ".flac": "audio/flac",
            ".m4a": "audio/mp4",
            ".aac": "audio/aac",
            ".wma": "audio/x-ms-wma",
            ".opus": "audio/opus",
        }
        mime = mime_map.get(ext, "application/octet-stream")
        file_size = os.path.getsize(file_path)
        range_header = self.headers.get("Range")
        if range_header and range_header.startswith("bytes="):
            try:
                start_s, end_s = range_header.replace("bytes=", "").split("-", 1)
                start = int(start_s) if start_s else 0
                end = int(end_s) if end_s else file_size - 1
                end = min(end, file_size - 1)
                length = max(0, end - start + 1)
                self.send_response(206)
                self.send_header("Content-Type", mime)
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Content-Range", f"bytes {start}-{end}/{file_size}")
                self.send_header("Content-Length", str(length))
                self.end_headers()
                with open(file_path, "rb") as f:
                    f.seek(start)
                    self.wfile.write(f.read(length))
                return
            except Exception:
                pass
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(file_size))
        self.end_headers()
        with open(file_path, "rb") as f:
            while True:
                chunk = f.read(65536)
                if not chunk:
                    break
                self.wfile.write(chunk)

def start_audio_server():
    server = ThreadingHTTPServer(("127.0.0.1", 0), LocalAudioHandler)
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    return port

def collect_audio_from_dir(root_dir, port, max_files=2000):
    results = []
    skip_names = {"windows", "program files", "program files (x86)", "programdata", "$recycle.bin", "system volume information", "appdata"}
    for current_root, dirs, files in os.walk(root_dir, topdown=True):
        dirs[:] = [d for d in dirs if d.lower() not in skip_names and not d.startswith(".")]
        for fname in files:
            ext = os.path.splitext(fname)[1].lower()
            if ext in AUDIO_EXTS:
                full = os.path.join(current_root, fname)
                url = f"http://127.0.0.1:{port}/audio?path={urllib.parse.quote(full)}"
                results.append({"name": fname, "path": full, "url": url, "ext": ext.lstrip(".").upper()})
                if len(results) >= max_files:
                    return results
    return results

class Api:
    def __init__(self, win, port):
        self._win = win
        self._port = port

    def set_list_mode(self, expanded):
        if expanded:
            self._win.resize(375, 595)
        else:
            self._win.resize(375, 565)

    def save_skin_file(self, filename, content):
        try:
            dlg = self._win.create_file_dialog(
                webview.SAVE_DIALOG,
                directory=os.path.expanduser("~"),
                save_filename=filename,
                file_types=("JSON Skin Files (*.json)", "All files (*.*)")
            )
            if not dlg:
                return {"ok": False, "reason": "cancelled"}
            target = dlg[0] if isinstance(dlg, (list, tuple)) else dlg
            if not target.lower().endswith(".json"):
                target += ".json"
            with open(target, "w", encoding="utf-8") as f:
                f.write(content)
            return {"ok": True, "path": target}
        except Exception as e:
            return {"ok": False, "reason": str(e)}

    def scan_folder(self):
        try:
            dlg = self._win.create_file_dialog(
                webview.FOLDER_DIALOG,
                directory=os.path.expanduser("~")
            )
            if not dlg:
                return {"ok": False, "tracks": []}
            folder = dlg[0] if isinstance(dlg, (list, tuple)) else dlg
            tracks = collect_audio_from_dir(folder, self._port, max_files=2000)
            return {"ok": True, "folder": folder, "tracks": tracks}
        except Exception as e:
            return {"ok": False, "reason": str(e), "tracks": []}

    def scan_device_audio(self):
        try:
            roots = []
            if os.name == "nt":
                for letter in string.ascii_uppercase:
                    drive = f"{letter}:\\"
                    if os.path.exists(drive):
                        roots.append(drive)
            else:
                roots.append(os.path.expanduser("~"))
            all_tracks = []
            seen = set()
            for r in roots:
                found = collect_audio_from_dir(r, self._port, max_files=2000 - len(all_tracks))
                for t in found:
                    if t["path"] not in seen:
                        seen.add(t["path"])
                        all_tracks.append(t)
                if len(all_tracks) >= 2000:
                    break
            return {"ok": True, "tracks": all_tracks}
        except Exception as e:
            return {"ok": False, "reason": str(e), "tracks": []}

if __name__ == "__main__":
    audio_port = start_audio_server()
    html_file = resource_path("index.html")
    win = webview.create_window("LCG Jukebox", html_file, width=375, height=565, resizable=True)
    api = Api(win, audio_port)
    win.expose(api.set_list_mode)
    win.expose(api.save_skin_file)
    win.expose(api.scan_folder)
    win.expose(api.scan_device_audio)
    webview.start()
