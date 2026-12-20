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
            self._win.resize(565, 560)
        else:
            self._win.resize(565, 340)

if __name__ == "__main__":
    html_file = resource_path("index.html")
    win = webview.create_window("LCG Jukebox", html_file, width=565, height=340, resizable=True)
    api = Api(win)
    win.expose(api.set_list_mode)
    webview.start()
