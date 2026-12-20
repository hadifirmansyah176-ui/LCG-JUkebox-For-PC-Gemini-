import os
import sys
import webview

def resource_path(filename):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, filename)

if __name__ == "__main__":
    html_file = resource_path("index.html")
    webview.create_window("LCG Jukebox", html_file, width=435, height=660, resizable=False)
    webview.start()
