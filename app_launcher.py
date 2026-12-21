import json
import os
import struct
import string
import subprocess
import sys
import threading
import tkinter as tk
import urllib.parse
import urllib.request
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import webview

AUDIO_EXTS = {".mp3", ".wav", ".ogg", ".flac", ".m4a", ".aac", ".wma", ".opus"}

def resource_path(filename):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, filename)

def extract_id3_cover_bytes(file_path):
    try:
        with open(file_path, "rb") as f:
            header = f.read(10)
            if len(header) < 10 or header[0:3] != b"ID3":
                return None, None
            version = header[3]
            tag_size = (
                ((header[6] & 0x7F) << 21)
                | ((header[7] & 0x7F) << 14)
                | ((header[8] & 0x7F) << 7)
                | (header[9] & 0x7F)
            )
            tag_data = f.read(min(tag_size, 8 * 1024 * 1024))
        offset = 0
        limit = len(tag_data)
        while offset + 10 < limit:
            frame_id = tag_data[offset:offset+4]
            if frame_id == b"\x00\x00\x00\x00":
                break
            if version == 4:
                frame_size = (
                    ((tag_data[offset+4] & 0x7F) << 21)
                    | ((tag_data[offset+5] & 0x7F) << 14)
                    | ((tag_data[offset+6] & 0x7F) << 7)
                    | (tag_data[offset+7] & 0x7F)
                )
            else:
                frame_size = struct.unpack(">I", tag_data[offset+4:offset+8])[0]
            if frame_size <= 0 or offset + 10 + frame_size > limit:
                break
            if frame_id == b"APIC":
                frame = tag_data[offset+10:offset+10+frame_size]
                if len(frame) < 4:
                    return None, None
                encoding = frame[0]
                p = 1
                mime_end = frame.find(b"\x00", p)
                if mime_end == -1:
                    return None, None
                mime = frame[p:mime_end].decode("ascii", errors="ignore") or "image/jpeg"
                p = mime_end + 1
                p += 1
                if encoding in (1, 2):
                    while p + 1 < len(frame) and not (frame[p] == 0 and frame[p+1] == 0):
                        p += 2
                    p += 2
                else:
                    desc_end = frame.find(b"\x00", p)
                    if desc_end != -1:
                        p = desc_end + 1
                if p < len(frame):
                    return frame[p:], mime
            offset += 10 + frame_size
    except Exception:
        pass
    return None, None

def find_folder_cover(file_path):
    folder = os.path.dirname(file_path)
    candidates = ["cover.jpg", "cover.jpeg", "cover.png", "folder.jpg", "folder.png", "album.jpg", "album.png"]
    try:
        for name in os.listdir(folder):
            if name.lower() in candidates:
                full = os.path.join(folder, name)
                if os.path.isfile(full):
                    ext = os.path.splitext(name)[1].lower()
                    mime = "image/png" if ext == ".png" else "image/jpeg"
                    with open(full, "rb") as f:
                        return f.read(), mime
    except Exception:
        pass
    return None, None

class LocalAudioHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, format, *args):
        return

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(parsed.query)
        file_path = qs.get("path", [""])[0]

        if parsed.path == "/cover":
            if not file_path or not os.path.isfile(file_path):
                self.send_response(404)
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            img_bytes, mime = extract_id3_cover_bytes(file_path)
            if not img_bytes:
                img_bytes, mime = find_folder_cover(file_path)
            if not img_bytes:
                self.send_response(404)
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            self.send_response(200)
            self.send_header("Content-Type", mime or "image/jpeg")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Content-Length", str(len(img_bytes)))
            self.send_header("Connection", "close")
            self.end_headers()
            try:
                self.wfile.write(img_bytes)
            except Exception:
                pass
            return

        if parsed.path != "/audio":
            self.send_response(404)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return

        if not file_path or not os.path.isfile(file_path):
            self.send_response(404)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", "0")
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

        start = 0
        end = file_size - 1
        status = 200
        if range_header and range_header.startswith("bytes="):
            try:
                parts = range_header.replace("bytes=", "").split("-", 1)
                start = int(parts[0]) if parts[0] else 0
                end = int(parts[1]) if parts[1] else file_size - 1
                start = max(0, min(start, file_size - 1))
                end = max(start, min(end, file_size - 1))
                status = 206
            except Exception:
                start = 0
                end = file_size - 1
                status = 200

        length = max(0, end - start + 1)
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-cache")
        if status == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{file_size}")
        self.send_header("Content-Length", str(length))
        self.send_header("Connection", "close")
        self.end_headers()

        try:
            with open(file_path, "rb") as f:
                f.seek(start)
                remaining = length
                while remaining > 0:
                    chunk = f.read(min(65536, remaining))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    remaining -= len(chunk)
        except Exception:
            pass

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
                            quoted = urllib.parse.quote(full)
                            url = f"http://127.0.0.1:{port}/audio?path={quoted}"
                            cover_url = f"http://127.0.0.1:{port}/cover?path={quoted}"
                            state["tracks"].append({
                                "name": fname,
                                "path": full,
                                "url": url,
                                "coverUrl": cover_url,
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


def get_lyric_path_for_audio(audio_path):
    if audio_path and os.path.isfile(audio_path):
        base, _ = os.path.splitext(audio_path)
        return base + ".txt"
    base_dir = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
    lyric_dir = os.path.join(base_dir, "lyrics")
    os.makedirs(lyric_dir, exist_ok=True)
    return None

def sanitize_filename(name):
    return "".join(c for c in (name or "lyric") if c not in '<>:"/\\|?*').strip() or "lyric"

def fetch_lyrics_online(artist, title):
    clean_artist = (artist or "").strip()
    clean_title = (title or "").strip()
    # Remove bracketed YouTube tags like [Official Video], (Official Music Video), etc.
    clean_title = re.sub(r"\[.*?\]|\(.*?\)", "", clean_title).strip()
    if clean_artist.lower() in ("unknown artist", "belum ada lagu", ""):
        clean_artist = ""

    # 1. lrclib.net: pencocokan persis, lalu pencarian umum
    urls = []
    if clean_artist and clean_title:
        q = urllib.parse.urlencode({"artist_name": clean_artist, "track_name": clean_title})
        urls.append(f"https://lrclib.net/api/get?{q}")
    q = urllib.parse.urlencode({"q": f"{clean_artist} {clean_title}".strip()})
    urls.append(f"https://lrclib.net/api/search?{q}")
    for url in urls:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "LCGJukebox/2.6"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="ignore"))
            for item in (data if isinstance(data, list) else [data]):
                text = item.get("syncedLyrics") or item.get("plainLyrics") or ""
                if text.strip():
                    return text.strip(), "lrclib.net"
        except Exception:
            pass

    # 2. Try api.lyrics.ovh fallback
    try:
        if clean_artist and clean_title:
            a_enc = urllib.parse.quote(clean_artist)
            t_enc = urllib.parse.quote(clean_title)
            url = f"https://api.lyrics.ovh/v1/{a_enc}/{t_enc}"
            req = urllib.request.Request(url, headers={"User-Agent": "LCGJukebox/2.6"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="ignore"))
            if isinstance(data, dict) and data.get("lyrics", "").strip():
                return data["lyrics"].strip(), "lyrics.ovh"
    except Exception:
        pass

    return "", ""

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

    def set_lyric_mode(self, expanded):
        if expanded:
            self._win.resize(450, 650)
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

    def open_files(self):
        try:
            dlg = self._win.create_file_dialog(
                webview.OPEN_DIALOG,
                allow_multiple=True,
                file_types=("Audio (*.mp3;*.wav;*.ogg;*.flac;*.m4a;*.aac;*.wma;*.opus)", "All files (*.*)")
            )
            tracks = []
            for full in dlg or []:
                ext = os.path.splitext(full)[1].lower()
                if ext not in AUDIO_EXTS:
                    continue
                quoted = urllib.parse.quote(full)
                tracks.append({
                    "name": os.path.basename(full),
                    "path": full,
                    "url": f"http://127.0.0.1:{self._port}/audio?path={quoted}",
                    "coverUrl": f"http://127.0.0.1:{self._port}/cover?path={quoted}",
                    "ext": ext.lstrip(".").upper()
                })
            return {"ok": True, "tracks": tracks}
        except Exception as e:
            return {"ok": False, "reason": str(e), "tracks": []}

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


    def download_and_save_lyric(self, artist, title, audio_path=""):
        try:
            text, source = fetch_lyrics_online(artist, title)
            if not text:
                return {"ok": False, "reason": "Lirik tidak ditemukan secara online."}
            saved_path = self._write_lyric_file(artist, title, audio_path, text)
            return {"ok": True, "lyric": text, "source": source, "path": saved_path}
        except Exception as e:
            return {"ok": False, "reason": str(e)}

    def _write_lyric_file(self, artist, title, audio_path, text):
        if audio_path and os.path.isfile(audio_path):
            base, _ = os.path.splitext(audio_path)
            target = base + (".lrc" if os.path.isfile(base + ".lrc") else ".txt")
        else:
            lyric_dir = os.path.join(os.path.expanduser("~"), "Documents", "LCGJukebox_Lyrics")
            os.makedirs(lyric_dir, exist_ok=True)
            fname = sanitize_filename(f"{artist} - {title}" if artist else title) + ".txt"
            target = os.path.join(lyric_dir, fname)
        with open(target, "w", encoding="utf-8") as f:
            f.write(text)
        return target

    def save_lyric_file(self, artist, title, audio_path, text):
        try:
            target = self._write_lyric_file(artist, title, audio_path, text or "")
            return {"ok": True, "path": target}
        except Exception as e:
            return {"ok": False, "reason": str(e)}

    def load_lyric_file(self, artist, title, audio_path=""):
        try:
            candidates = []
            if audio_path:
                raw_path = urllib.parse.unquote(str(audio_path)).strip()
                if raw_path.startswith("file:///"):
                    raw_path = raw_path[8:]
                norm_audio = os.path.normpath(raw_path)
                if os.path.isfile(norm_audio):
                    base, _ = os.path.splitext(norm_audio)
                    candidates.extend([base + ".lrc", base + ".txt"])
            base_dir = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
            names = []
            if artist and title:
                names.append(sanitize_filename(f"{artist} - {title}"))
            if title:
                names.append(sanitize_filename(title))
            for folder in [
                os.path.join(base_dir, "lyrics"),
                os.path.join(os.path.expanduser("~"), "Documents", "LCGJukebox_Lyrics"),
            ]:
                for n in names:
                    candidates.append(os.path.join(folder, n + ".lrc"))
                    candidates.append(os.path.join(folder, n + ".txt"))
            for p in candidates:
                if os.path.isfile(p):
                    with open(p, "r", encoding="utf-8", errors="ignore") as f:
                        content = f.read()
                        if content.strip():
                            return {"ok": True, "lyric": content, "path": p}
            return {"ok": False, "lyric": ""}
        except Exception as e:
            return {"ok": False, "reason": str(e), "lyric": ""}


    def save_as_lyric_file(self, custom_name, text):
        try:
            safe_name = sanitize_filename(custom_name or "lyric")
            if not safe_name.lower().endswith((".txt", ".lrc")):
                safe_name += ".txt"
            base_dir = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
            candidate_dirs = [
                os.path.join(base_dir, "lyrics"),
                os.path.join(os.path.expanduser("~"), "Documents", "LCGJukebox_Lyrics"),
            ]
            target = None
            last_err = None
            for d in candidate_dirs:
                try:
                    os.makedirs(d, exist_ok=True)
                    p = os.path.join(d, safe_name)
                    with open(p, "w", encoding="utf-8") as f:
                        f.write(text or "")
                    target = p
                    break
                except Exception as e:
                    last_err = e
            if not target:
                return {"ok": False, "reason": str(last_err or "write failed")}
            return {"ok": True, "path": target}
        except Exception as e:
            return {"ok": False, "reason": str(e)}

    def delete_lyric_file(self, artist, title, audio_path=""):
        try:
            deleted = []
            candidates = []
            if audio_path and os.path.isfile(audio_path):
                base, _ = os.path.splitext(audio_path)
                candidates.extend([base + ".txt", base + ".lrc"])
            base_dir = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
            fname = sanitize_filename(f"{artist} - {title}" if artist else title)
            for d in (os.path.join(base_dir, "lyrics"), os.path.join(os.path.expanduser("~"), "Documents", "LCGJukebox_Lyrics")):
                candidates.extend([os.path.join(d, fname + ".txt"), os.path.join(d, fname + ".lrc")])
            for p in candidates:
                if os.path.isfile(p):
                    os.remove(p)
                    deleted.append(p)
            return {"ok": True, "deleted": deleted}
        except Exception as e:
            return {"ok": False, "reason": str(e)}


    def delete_track_file(self, file_path):
        try:
            if not file_path or not os.path.isfile(file_path):
                return {"ok": False, "reason": "File asli tidak ditemukan di disk."}
            os.remove(file_path)
            # Also remove matching lyric .txt/.lrc if present
            base, _ = os.path.splitext(file_path)
            for ext in (".txt", ".lrc"):
                lp = base + ext
                if os.path.isfile(lp):
                    try:
                        os.remove(lp)
                    except Exception:
                        pass
            return {"ok": True, "path": file_path}
        except Exception as e:
            return {"ok": False, "reason": str(e)}

    def rename_track_file(self, file_path, new_base_name):
        try:
            if not file_path or not os.path.isfile(file_path):
                return {"ok": False, "reason": "File asli tidak ditemukan di disk."}
            folder = os.path.dirname(file_path)
            _, ext = os.path.splitext(file_path)
            safe_base = sanitize_filename(new_base_name)
            new_path = os.path.join(folder, safe_base + ext)
            if os.path.abspath(new_path).lower() == os.path.abspath(file_path).lower():
                return {"ok": True, "path": new_path, "name": safe_base + ext, "url": None, "coverUrl": None}
            if os.path.exists(new_path):
                return {"ok": False, "reason": "Nama file sudah ada di folder tersebut."}
            os.rename(file_path, new_path)
            # Rename companion lyric files if present
            old_base, _ = os.path.splitext(file_path)
            new_base_full = os.path.join(folder, safe_base)
            for lext in (".txt", ".lrc"):
                if os.path.isfile(old_base + lext):
                    try:
                        os.rename(old_base + lext, new_base_full + lext)
                    except Exception:
                        pass
            quoted = urllib.parse.quote(new_path)
            return {
                "ok": True,
                "path": new_path,
                "name": safe_base + ext,
                "url": f"http://127.0.0.1:{self._port}/audio?path={quoted}",
                "coverUrl": f"http://127.0.0.1:{self._port}/cover?path={quoted}"
            }
        except Exception as e:
            return {"ok": False, "reason": str(e)}

    def locate_track_file(self, file_path):
        try:
            if not file_path:
                return {"ok": False, "reason": "Path file tidak tersedia."}
            raw = urllib.parse.unquote(str(file_path)).strip()
            if raw.startswith("file:///"):
                raw = raw[8:]
            norm_path = os.path.normpath(raw)
            if os.name == "nt":
                if os.path.isfile(norm_path):
                    # Gunakan cmd /c start explorer /select,"path" agar lebih andal di Windows 7/10/11
                    quoted_sel = f'/select,"{norm_path}"'
                    try:
                        subprocess.Popen(f'explorer.exe {quoted_sel}', shell=True)
                    except Exception:
                        os.startfile(os.path.dirname(norm_path))
                    return {"ok": True, "path": norm_path}
                folder = norm_path if os.path.isdir(norm_path) else os.path.dirname(norm_path)
                if os.path.isdir(folder):
                    os.startfile(folder)
                    return {"ok": True, "path": folder}
            else:
                folder = os.path.dirname(norm_path) if os.path.isfile(norm_path) else norm_path
                if os.path.isdir(folder):
                    subprocess.Popen(["xdg-open", folder])
                    return {"ok": True, "path": folder}
            return {"ok": False, "reason": "File atau folder tidak ditemukan."}
        except Exception as e:
            return {"ok": False, "reason": str(e)}

if __name__ == "__main__":
    audio_port = start_audio_server()
    html_file = resource_path("index.html")
    win = webview.create_window("LCG Jukebox", html_file, width=375, height=565, resizable=True)
    api = Api(win, audio_port)
    win.expose(api.set_list_mode)
    win.expose(api.set_lyric_mode)
    win.expose(api.open_files)
    win.expose(api.scan_folder)
    win.expose(api.scan_device_audio)
    win.expose(api.download_and_save_lyric)
    win.expose(api.save_lyric_file)
    win.expose(api.load_lyric_file)
    win.expose(api.save_as_lyric_file)
    win.expose(api.delete_lyric_file)
    win.expose(api.delete_track_file)
    win.expose(api.rename_track_file)
    win.expose(api.locate_track_file)
    webview.start()
