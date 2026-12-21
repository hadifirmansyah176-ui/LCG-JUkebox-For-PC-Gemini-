LCG Jukebox PC v28 (GitHub Actions EXE)
=======================================

Pembaruan v28 (berdasarkan video_1.mp4):
1. Perbaikan scroll & tampilan lirik:
   - Menghapus transform: scale(1.01) dan scroll-behavior: smooth yang bertabrakan di WebView2 sehingga lirik tidak lagi bertumpuk atau melompat terlalu cepat.
   - Menghitung posisi scroll relatif terhadap kotak lirik (getBoundingClientRect) agar baris aktif selalu tepat di tengah secara bersih.
   - Merapikan baris kosong/jeda (♪) agar lebih ringkas dan tidak memakan layar.
2. Melebarkan & meninggikan kolom lirik:
   - Saat panel Lyrick dibuka, jendela otomatis melebar ke 450x650 px agar teks lirik pas dan tidak terpotong atau menutup layar.
   - Kotak .lyric-view menggunakan flex: 1 dengan min-height: 185px agar mengisi penuh ruang yang tersedia.
