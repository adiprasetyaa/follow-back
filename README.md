<img src="icon.svg" width="64" height="64" alt="">

# Follow Back?

Bookmarklet untuk Instagram di Chrome atau Edge desktop. Ia mencari akun yang kamu follow tapi tidak follow balik, lalu meng-unfollow akun yang kamu centang, pelan-pelan. Tidak perlu install aplikasi atau ekstensi.

## Install

1. Buka `index.html` di Chrome atau Edge di laptop.
2. Tampilkan bookmark bar dengan `Ctrl+Shift+B` (Windows) atau `Cmd+Shift+B` (Mac).
3. Drag tombol **Follow Back?** ke bookmark bar.

Kalau tidak bisa di-drag, buka bagian "Tidak bisa di-drag?" di halaman itu, lalu salin kodenya ke bookmark baru.

## Cara pakai

1. Buka instagram.com dan login.
2. Klik **Follow Back?** di bookmark bar. Panel muncul di kanan atas.
3. Klik **Cek yang tidak follow balik**, atau paste daftar username sendiri.
4. Hapus centang akun yang masih mau kamu follow. Akun terverifikasi tidak dicentang dari awal.
5. Klik **Unfollow yang dicentang**, lalu **Ya, mulai unfollow**. Biarkan jendela popup dan tab Instagram terbuka sampai selesai.

## Batas dan risiko

- Jeda sekitar 20 detik per akun, maksimal 60 akun per hari.
- Kalau muncul "Aksi diblokir Instagram", berhenti dan tunggu 24 sampai 48 jam.
- Tool ini tidak resmi. Instagram bisa membatasi akunmu, dan risikonya kamu tanggung sendiri.
- Bookmarklet berjalan dengan login Instagram-mu. Install hanya dari sumber yang kamu percaya, dan baca kodenya di `index.html`.

## Cara kerja

- Daftar followers dan following diambil dari API web Instagram, memakai sesi login di browser-mu.
- Unfollow dilakukan dengan membuka profil di jendela popup lalu mengklik **Following** dan **Unfollow**, sama seperti kalau kamu melakukannya manual.
- Pembuat tool ini tidak mengambil, menerima, atau menyimpan data apa pun dari penggunanya. Satu-satunya permintaan jaringan dari bookmarklet ini menuju instagram.com. Progres disimpan di `localStorage` instagram.com: `igu-done` berisi akun yang sudah diproses, `igu-day` berisi jumlah unfollow hari ini.

## Tes

`test_bookmarklet.py` menjalankan bookmarklet di Instagram palsu, jadi tidak menyentuh akun asli.

```sh
python3 -m venv .venv
.venv/bin/pip install playwright
.venv/bin/playwright install chromium
.venv/bin/python test_bookmarklet.py [folder-screenshot]
```
