<img src="icon.svg" width="64" height="64" alt="">

# Follow Back?

Bookmarklet untuk Instagram di Chrome atau Edge desktop. Ia mencari akun yang kamu follow tapi tidak follow balik, lalu meng-unfollow akun yang kamu centang, pelan-pelan. Ia juga bisa me-remove followers yang kamu pilih. Tidak perlu install aplikasi atau ekstensi.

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

Untuk membersihkan followers, klik **Tampilkan semua followers**. Tidak ada yang dicentang dari awal. Centang akun yang mau di-remove, klik **Remove yang dicentang**, lalu **Ya, mulai remove**. Mereka berhenti mengikutimu, dan kamu tetap mengikuti mereka kalau sebelumnya follow.

## Batas dan risiko

- Jeda sekitar 20 detik per akun, maksimal 60 akun per hari untuk unfollow dan remove digabung.
- Kalau muncul "Aksi diblokir Instagram", berhenti dan tunggu 24 sampai 48 jam.
- Tool ini tidak resmi. Instagram bisa membatasi akunmu, dan risikonya kamu tanggung sendiri.
- Bookmarklet berjalan dengan login Instagram-mu. Install hanya dari sumber yang kamu percaya, dan baca kodenya di `index.html`.

## Cara kerja

- Daftar followers dan following diambil dari API web Instagram, memakai sesi login di browser-mu.
- Unfollow dilakukan dengan membuka profil di jendela popup lalu mengklik **Following** dan **Unfollow**, sama seperti kalau kamu melakukannya manual.
- Remove dilakukan di popup yang membuka profilmu (`/{username-mu}/`), mengklik link followers sampai daftarnya terbuka, mengetik username di kolom pencarian, lalu mengklik **Remove** dan konfirmasinya. Diagram di bawah hanya menggambarkan alur unfollow.
- Pembuat tool ini tidak mengambil, menerima, atau menyimpan data apa pun dari penggunanya. Permintaan jaringan dari bookmarklet ini hanya menuju instagram.com, ditambah foto profil di daftar yang dimuat dari server gambar Instagram (link `profile_pic_url` dari API-nya). Progres disimpan di `localStorage` instagram.com: `igu-done` berisi akun yang sudah diproses, `igu-day` berisi jumlah unfollow hari ini.

### Alur

```mermaid
flowchart TD
  A["Klik bookmark Follow Back?"] --> B{"Di www.instagram.com<br>dan sudah login?"}
  B -- tidak --> B1["alert, berhenti"]
  B -- ya --> C["Panel muncul"]
  C --> D["Cek: GET /api/v1/friendships/{uid}/followers<br>dan /following, 100 per halaman, jeda 1-2,5 detik"]
  C --> D2["Atau paste daftar username"]
  D --> E["following dikurangi followers<br>akun terverifikasi tidak dicentang"]
  D2 --> E2["Parse, buang duplikat<br>dan akun yang ada di igu-done"]
  E --> F["User pilih akun, klik Unfollow, konfirmasi"]
  E2 --> F
  F --> G{"Sisa jatah hari ini<br>(maks 60)?"}
  G -- habis --> G1["Berhenti, lanjut besok"]
  G -- ada --> H{"Popup bisa dibuka?"}
  H -- diblokir --> H1["Minta izinkan popup"]
  H -- ya --> I["Popup buka instagram.com/{username}/"]
  I --> J{"Tombol di profil?<br>(tunggu maks 20 detik)"}
  J -- "Follow / akun tidak ada" --> K1["Dilewati, simpan ke igu-done<br>jeda 3-8 detik"]
  J -- "tidak muncul" --> X["Berhenti dengan pesan error"]
  J -- Following --> L["Klik Following, lalu Unfollow<br>akun privat: klik Unfollow kedua"]
  L --> M{"Hasil?"}
  M -- "Try Again Later" --> X
  M -- "tetap Following" --> X
  M -- "tombol jadi Follow" --> N["Simpan ke igu-done, igu-day + 1<br>jeda 18-22 detik"]
  K1 --> P{"Masih ada akun?"}
  N --> P
  P -- ya --> I
  P -- tidak --> Q["Tutup popup, selesai"]
```

## Tes

`test_bookmarklet.py` menjalankan bookmarklet di Instagram palsu, jadi tidak menyentuh akun asli.

```sh
python3 -m venv .venv
.venv/bin/pip install playwright
.venv/bin/playwright install chromium
.venv/bin/python test_bookmarklet.py [folder-screenshot]
```
