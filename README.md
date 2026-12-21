LCG Jukebox PC v27 (GitHub Actions EXE)
=======================================

Pembaruan v27:
1. Lirik Karaoke & Auto-Scroll:
   - Memprioritaskan lirik tersinkronisasi (LRC dengan timestamp) dari lrclib.net.
   - Baris lirik yang sedang dinyanyikan otomatis diberi warna highlight berbeda (mengikuti warna aksen skin) dan berjalan naik ke atas secara otomatis mengikuti waktu lagu.
   - Untuk lirik teks biasa (tanpa timestamp), scroll dan highlight tetap berjalan proporsional mengikuti durasi lagu.
   - Tombol Edit / Lihat untuk berpindah antara tampilan karaoke dan kotak teks edit.
2. Tombol Save As Lirik:
   - Menyimpan lirik dengan nama file pilihan Anda ke folder lyrics/ di samping EXE (tanpa dialog tk.Tk() sehingga bebas force close).
