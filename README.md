LCG Jukebox PC v22 (GitHub Actions EXE)
=======================================

Pembaruan v22:
- Memperbaiki crash / force close saat Save As Skin (.json) dengan mengganti dialog pywebview.create_file_dialog ke tkinter.filedialog.asksaveasfilename yang lebih aman.
- Menambahkan folder otomatis skins/ di samping EXE (dengan fallback ke folder home user) agar penyimpanan tidak gagal.
- Menghentikan fallback <a download> saat berjalan di dalam pywebview agar WebView2 tidak memicu penutupan/error.
