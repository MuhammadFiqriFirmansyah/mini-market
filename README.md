# Mini Market POS

Aplikasi kasir dan administrasi toko berbasis Flask, SQLite, HTML, CSS, dan JavaScript.

## Fitur

- Login dengan peran Admin dan Kasir.
- Dashboard admin berisi ringkasan penjualan, grafik, dan peringatan stok.
- Pengelolaan katalog, kategori, harga, stok, dan restock.
- Pencarian produk dan alur checkout kasir.
- Pembayaran tunai atau QRIS, validasi stok, dan struk transaksi.
- Riwayat transaksi, pembatalan transaksi, dan ekspor laporan Excel.
- Antarmuka responsif untuk desktop dan ponsel.

## Menjalankan secara lokal

Gunakan Python 3.13 atau versi yang kompatibel dengan dependensi proyek.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Buka `http://127.0.0.1:5000`. Pada konfigurasi demo lokal, akun awalnya adalah `admin` atau `kasir`, dengan kata sandi `12345`. Ganti konfigurasi sebelum aplikasi dipublikasikan atau digunakan dengan data nyata.

## Pengujian

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

## Berkas proyek

- `app.py`: route Flask, aturan bisnis, akses SQLite, dan checkout.
- `templates/`: halaman antarmuka.
- `static/`: CSS dan JavaScript.
- `tests/`: pengujian fungsi utama dan alur checkout.
- `docs/`: laporan, panduan penggunaan, dan jurnal refleksi.
- `presentasi/`: slide presentasi proyek.

Database lokal, virtual environment, dan berkas ekspor tidak untuk diunggah ke repositori.

