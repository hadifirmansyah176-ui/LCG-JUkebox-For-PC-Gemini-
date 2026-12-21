LCG Jukebox PC v23 (GitHub Actions EXE)
=======================================

Pembaruan v23:
- Menghilangkan pemanggilan tk.Tk() / filedialog di dalam save_skin_file (sumber crash/force close pada pywebview).
- Menyimpan skin secara langsung dan aman ke folder skins/ di samping EXE (dengan fallback ke Documents/LCGJukebox_Skins).
- Menambahkan guard anti-double-click (isSavingSkin) dan timestamp pada nama file skin.
