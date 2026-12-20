import json
import os
import sys
import webview

def resource_path(filename):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, filename)

class Api:
    def __init__(self, win):
        self._win = win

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

if __name__ == "__main__":
    html_file = resource_path("index.html")
    win = webview.create_window("LCG Jukebox", html_file, width=375, height=565, resizable=True)
    api = Api(win)
    win.expose(api.set_list_mode)
    win.expose(api.save_skin_file)
    webview.start()
