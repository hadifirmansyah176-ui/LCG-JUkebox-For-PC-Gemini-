LCG Jukebox PC v15 (GitHub Actions EXE)
=======================================

Pembaruan v15:
1. Menambahkan header CORS (Access-Control-Allow-Origin: *) pada respons 206, 200, dan 404 di LocalAudioHandler (app_launcher.py).
2. Menghapus atribut crossorigin="anonymous" dari <audio id="audioEl"> dan membungkus ensureAudioGraph() dengan try/catch + fallback volume langsung agar audio hasil import/scan tetap bersuara.
