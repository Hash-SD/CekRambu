# Rancangan Antarmuka Rambu Nusantara

## Tujuan halaman

Pengguna memilih satu foto, melihat objek yang terdeteksi, dan memeriksa lokasi serta keyakinan tiap deteksi tanpa harus membaca panel yang padat. Nama aplikasi adalah **Rambu Nusantara**; **Deteksi Gambar** adalah nama model yang ditampilkan. Bobot dasar saat ini mengenali 80 kelas umum. Identitas visual tidak boleh memberi kesan bahwa model tersebut sudah dilatih untuk 30 kelas rambu Indonesia.

## Arah visual

Antarmuka mengambil logika Apple: bidang putih sebagai ruang kerja, sidebar abu muda untuk kontrol, tipografi ringkas, garis pemisah tipis, dan satu warna biru untuk tindakan atau fokus. Warna kategori rambu hanya muncul pada lencana yang memang menyampaikan kategori. Hindari gradien, bayangan tebal, serta kartu bertumpuk untuk setiap objek.

| Peran | Warna |
| --- | --- |
| Halaman dan panel hasil | `#FFFFFF` |
| Sidebar | `#F5F5F7` |
| Area input dan angka | `#F6F7F9` |
| Teks utama | `#1D1D1F` |
| Teks pendukung | `#6E6E73` |
| Aksi dan fokus | `#0066CC` |
| Garis pemisah | `#E5E5EA` |

Gunakan font sistem Apple bila tersedia, dengan Inter sebagai pengganti. Angka ID kelas memakai JetBrains Mono. Bidang konten memiliki lebar maksimum 1440px dan jarak tepi yang menyesuaikan lebar layar.

## Urutan konten

1. **Header singkat:** tujuan aplikasi dan tindakan utama, tanpa angka performa yang belum terukur.
2. **Area input:** tab unggah JPG/PNG dan kamera; ambang keyakinan berada di sidebar.
3. **Ringkasan hasil:** jumlah objek, keyakinan tertinggi, dan rata-rata keyakinan dihitung dari semua deteksi.
4. **Satu panel daftar hasil:** tiga jenis objek dengan keyakinan tertinggi langsung terlihat. Label sama digabung menjadi satu baris, misalnya `car · 3 objek`. Ikon panah membuka kartu detail terpisah untuk tiap kotak; nama kelas tidak diulang di tombol. Tombol **Lihat lainnya** menampilkan jenis keempat dan seterusnya.
5. **Dua gambar:** gambar asli dan gambar dengan kotak deteksi berdampingan di layar lebar, lalu bertumpuk pada layar kecil.
6. **Metadata berkas:** nama, resolusi, ukuran, ambang, dan waktu proses berada di bawah gambar.

Kontrol yang hanya memakai ikon harus tetap memiliki petunjuk untuk pembaca layar dan pengguna keyboard. Fokus keyboard terlihat jelas. Ketika belum ada gambar atau deteksi, pesan menjelaskan tindakan berikutnya.

## Sumber implementasi

- [`.streamlit/config.toml`](.streamlit/config.toml) menentukan warna dasar agar latar putih konsisten pada komponen Streamlit.
- [`app/styles.css`](app/styles.css) mengatur layout dan detail visual.
- [`app/main.py`](app/main.py) mengatur urutan komponen dan perilaku interaksi.
