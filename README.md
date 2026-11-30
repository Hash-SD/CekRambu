# Rambu Nusantara

**Deteksi Gambar** adalah aplikasi Streamlit untuk mengunggah foto atau mengambil gambar dari kamera, lalu melihat objek yang ditemukan model YOLO beserta lokasi dan tingkat keyakinannya. Proyek ini menargetkan **30 kelas rambu lalu lintas Indonesia** menggunakan YOLOv8 Nano.

> **Status model saat ini:** `yolov8n.pt` di direktori proyek adalah checkpoint deteksi dengan **30 kelas rambu Indonesia**. Nama dan urutan kelas pada checkpoint cocok dengan katalog di [`app/config.py`](app/config.py).

## Yang bisa dilakukan aplikasi

- Mengunggah **satu gambar JPG/PNG** berukuran paling besar **5 MB**, atau mengambil foto dengan kamera.
- Mengatur ambang keyakinan dari **10% sampai 90%**; nilai awalnya **25%**.
- Menampilkan jumlah deteksi, keyakinan tertinggi, rata-rata keyakinan, label, dan koordinat kotak `[x1, y1, x2, y2]`. Tiga jenis dengan keyakinan tertinggi terlihat langsung; jenis lainnya dapat dibuka dengan tombol. Deteksi dengan label yang sama dirangkum dalam satu baris, dengan rincian tiap objek yang dapat dibuka.
- Membandingkan gambar asli dengan gambar beranotasi, lalu mengunduh hasilnya sebagai PNG.
- Menampilkan nama berkas, resolusi, ukuran, ambang yang dipakai, dan waktu inferensi.
- Mencari daftar target 30 kelas rambu di sidebar. Gambar dan hasil inferensi yang sama disimpan sementara dalam cache aplikasi.

## Mulai cepat di Windows

Jalankan perintah berikut di PowerShell dari folder proyek. Python **3.11** direkomendasikan sesuai [`.python-version`](.python-version) dan [`runtime.txt`](runtime.txt).

```powershell
cd D:\CekRambu
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py
```

Buka **http://localhost:8501**. Untuk menghentikan server, tekan `Ctrl+C` di terminal. Jika port 8501 sedang dipakai, tambahkan `--server.port 8502` pada perintah terakhir dan buka `http://localhost:8502`.

Di macOS atau Linux, aktifkan lingkungan virtual dengan `source .venv/bin/activate`, lalu jalankan `python -m pip install -r requirements.txt` dan `python -m streamlit run streamlit_app.py`.

## Mencoba satu gambar

1. Buka tab **Unggah gambar** dan pilih satu file JPG atau PNG.
2. Atur **Ambang keyakinan** di sidebar jika ingin menyaring hasil. Ambang lebih rendah dapat menampilkan lebih banyak kandidat, termasuk prediksi yang kurang yakin.
3. Baca ringkasan deteksi di atas gambar. Periksa kotak dan label pada gambar hasil; informasi berkas ada di bawah kedua gambar.
4. Klik **Unduh Hasil PNG** jika ingin menyimpan gambar beranotasi.

Jika tidak ada rambu yang terdeteksi, coba gambar yang lebih jelas atau turunkan ambang. Hasil kosong pada satu gambar belum berarti alur unggah gagal.

## Model dan evaluasi

| Komponen | Kondisi saat ini |
| --- | --- |
| Berkas yang dibaca aplikasi | `yolov8n.pt`, checkpoint deteksi YOLOv8 Nano |
| Jumlah kelas model | 30 kelas rambu Indonesia |
| Dataset dan anotasi | Belum disertakan di repositori |
| Skrip dan data evaluasi | Belum disertakan di repositori |

Pemilik model melaporkan hasil evaluasi berikut pada **data test**. Dataset, pembagian data, dan skrip evaluasinya belum tersedia di repositori, sehingga angka ini belum dapat diverifikasi ulang dari kode proyek.

| Metrik data test | Nilai yang dilaporkan |
| --- | ---: |
| Precision | 0,9874 |
| Recall | 0,9954 |
| mAP50 | 0,9897 |
| mAP50–95 | 0,9713 |

Checkpoint juga menyimpan metrik validasi saat training yang berbeda: precision 0,99369; recall 0,991; mAP50 0,99232; dan mAP50–95 0,97745. Angka pada halaman hasil deteksi adalah keyakinan prediksi per gambar, bukan metrik evaluasi model.

<details>
<summary><strong>Lihat 30 kelas rambu yang ditargetkan</strong></summary>

| ID | Kelas | ID | Kelas |
| ---: | --- | ---: | --- |
| 0 | Balai Pertolongan Pertama | 15 | Larangan Kendaraan MST > 10 Ton |
| 1 | Banyak Anak-Anak | 16 | Masjid |
| 2 | Dilarang Belok Kanan | 17 | Pemberhentian Bus |
| 3 | Dilarang Berhenti | 18 | Perintah Ikuti Bundaran |
| 4 | Dilarang Berjalan Terus | 19 | Perintah Jalur Sepeda |
| 5 | Dilarang Masuk | 20 | Perintah Lajur Kiri |
| 6 | Dilarang Mendahului | 21 | Perintah Pilih Satu Jalur |
| 7 | Dilarang Parkir | 22 | Persimpangan 3 Prioritas |
| 8 | Dilarang Putar Balik | 23 | Persimpangan 3 Sisi Kanan Prioritas |
| 9 | Gereja | 24 | Persimpangan 3 Sisi Kiri Prioritas |
| 10 | Hati-Hati | 25 | Persimpangan Empat |
| 11 | Jalur Penyebrangan | 26 | Putar Balik |
| 12 | Lampu Lalu Lintas | 27 | Rumah Sakit |
| 13 | Larangan Kecepatan > 30km/jam | 28 | SPBU |
| 14 | Larangan Kecepatan > 40km/jam | 29 | Tempat Parkir |

</details>

## Struktur singkat

```text
app/
  config.py          Nama aplikasi, path model, dan katalog kelas
  detector.py        Muat checkpoint dan baca hasil deteksi YOLO
  image_input.py     Validasi dan dekode gambar
  main.py            Antarmuka Streamlit
tests/               Tes unit dan alur unggah satu gambar
streamlit_app.py     Titik masuk aplikasi
yolov8n.pt           Checkpoint deteksi 30 kelas rambu Indonesia
```

## Menjalankan tes

```powershell
.\.venv\Scripts\python.exe -m pip install pytest
.\.venv\Scripts\python.exe -m pytest tests -q
```

Tes alur unggah menggunakan checkpoint lokal `yolov8n.pt`; tes tersebut dilewati jika berkas model tidak tersedia.
