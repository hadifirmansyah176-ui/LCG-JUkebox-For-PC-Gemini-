import json
import os
import string
import sys
import threading
import tkinter as tk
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
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            return
        qs = urllib.parse.parse_qs(parsed.query)
        file_path = qs.get("path", [""])[0]
        if not file_path or not os.path.isfile(file_path):
            self.send_response(404)
            self.send_header("Access-Control-Allow-Origin", "*")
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
                self.send_header("Access-Control-Allow-Origin", "*")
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
        self.send_header("Access-Control-Allow-Origin", "*")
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

def scan_with_progress_dialog(roots, port, icon_path=None, max_files=3000):
    state = {"cancelled": False, "tracks": [], "done": False}
    root = tk.Tk()
    root.title("Mencari lagu...")
    root.geometry("420x155")
    root.resizable(False, False)
    root.configure(bg="#b8bff0")
    try:
        root.attributes("-topmost", True)
    except Exception:
        pass
    if icon_path and os.path.exists(icon_path):
        try:
            root.iconbitmap(icon_path)
        except Exception:
            pass

    lbl_count = tk.Label(
        root, text="Ditemukan: 0 lagu", bg="#b8bff0", fg="#0f172a",
        font=("Trebuchet MS", 13, "bold")
    )
    lbl_count.pack(pady=(16, 6))

    lbl_path = tk.Label(
        root, text="Memulai pemindaian...", bg="#b8bff0", fg="#1e293b",
        font=("Trebuchet MS", 9), wraplength=390
    )
    lbl_path.pack(pady=(0, 12))

    def on_cancel():
        state["cancelled"] = True
        btn_cancel.config(state="disabled", text="Membatalkan...")

    btn_cancel = tk.Button(
        root, text="Batal", bg="#dc2626", fg="#ffffff",
        font=("Trebuchet MS", 10, "bold"), relief="flat", padx=18, pady=4,
        command=on_cancel
    )
    btn_cancel.pack()

    skip_names = {
        "windows", "program files", "program files (x86)", "programdata",
        "$recycle.bin", "system volume information", "appdata"
    }

    def worker():
        seen = set()
        for r in roots:
            if state["cancelled"] or len(state["tracks"]) >= max_files:
                break
            for current_root, dirs, files in os.walk(r, topdown=True):
                if state["cancelled"]:
                    break
                dirs[:] = [d for d in dirs if d.lower() not in skip_names and not d.startswith(".")]
                state["current_path"] = current_root
                for fname in files:
                    if state["cancelled"]:
                        break
                    ext = os.path.splitext(fname)[1].lower()
                    if ext in AUDIO_EXTS:
                        full = os.path.join(current_root, fname)
                        if full not in seen:
                            seen.add(full)
                            url = f"http://127.0.0.1:{port}/audio?path={urllib.parse.quote(full)}"
                            state["tracks"].append({
                                "name": fname, "path": full, "url": url,
                                "ext": ext.lstrip(".").upper()
                            })
                            if len(state["tracks"]) >= max_files:
                                break
        state["done"] = True

    t = threading.Thread(target=worker, daemon=True)
    t.start()

    def poll():
        cnt = len(state["tracks"])
        cur = state.get("current_path", "")
        if len(cur) > 56:
            cur = "..." + cur[-53:]
        lbl_count.config(text=f"Ditemukan: {cnt} lagu")
        lbl_path.config(text=cur)
        if state["done"] or state["cancelled"]:
            root.destroy()
        else:
            root.after(120, poll)

    root.after(100, poll)
    root.mainloop()
    return state["tracks"], state["cancelled"]

def ask_yes_no_dialog(title, message, icon_path=None):
    root = tk.Tk()
    root.title(title)
    root.geometry("430x135")
    root.resizable(False, False)
    root.configure(bg="#ffffff")
    try:
        root.attributes("-topmost", True)
    except Exception:
        pass
    if icon_path and os.path.exists(icon_path):
        try:
            root.iconbitmap(icon_path)
        except Exception:
            pass
    answer = {"yes": False}
    tk.Label(
        root, text=message, bg="#ffffff", fg="#0f172a",
        font=("Trebuchet MS", 10), justify="left", wraplength=390
    ).pack(padx=16, pady=(18, 12), anchor="w")

    bar = tk.Frame(root, bg="#f1f5f9")
    bar.pack(side="bottom", fill="x", padx=0, pady=0)

    def on_yes():
        answer["yes"] = True
        root.destroy()

    def on_no():
        answer["yes"] = False
        root.destroy()

    tk.Button(bar, text="No", width=10, command=on_no).pack(side="right", padx=(6, 12), pady=8)
    tk.Button(bar, text="Yes", width=10, command=on_yes).pack(side="right", padx=0, pady=8)
    root.mainloop()
    return answer["yes"]

class Api:
    def __init__(self, win, port):
        self._win = win
        self._port = port
        self._icon_path = resource_path("icon.ico")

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
            tracks, cancelled = scan_with_progress_dialog([folder], self._port, self._icon_path, max_files=3000)
            return {"ok": True, "folder": folder, "tracks": tracks, "cancelled": cancelled}
        except Exception as e:
            return {"ok": False, "reason": str(e), "tracks": []}

    def scan_device_audio(self):
        try:
            ok = ask_yes_no_dialog(
                "Cari semua lagu",
                "Cari semua file MP3/audio di seluruh drive komputer ini?\nProses bisa memakan waktu beberapa menit.",
                self._icon_path
            )
            if not ok:
                return {"ok": False, "cancelled": True, "tracks": []}
            roots = []
            if os.name == "nt":
                for letter in string.ascii_uppercase:
                    drive = f"{letter}:\\"
                    if os.path.exists(drive):
                        roots.append(drive)
            else:
                roots.append(os.path.expanduser("~"))
            tracks, cancelled = scan_with_progress_dialog(roots, self._port, self._icon_path, max_files=3000)
            return {"ok": True, "tracks": tracks, "cancelled": cancelled}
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
