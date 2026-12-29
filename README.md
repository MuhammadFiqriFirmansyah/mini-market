# Mini Market POS

Aplikasi **Point of Sale (POS)** berbasis web untuk operasional mini market. Sistem memisahkan alur **Admin** dan **Kasir**, menyimpan data menggunakan SQLite, dan menyesuaikan tampilan untuk desktop maupun ponsel.

## Cuplikan aplikasi

### Web / desktop

| Dashboard Admin | Produk & Stok |
|---|---|
| ![Dashboard Admin desktop](screenshots/dashboard-desktop.png) | ![Produk dan stok desktop](screenshots/products-desktop.png) |

| Terminal Kasir |
|---|
| ![Terminal Kasir desktop](screenshots/cashier-desktop.png) |

### Tampilan ponsel

| Dashboard Admin | Keranjang dan checkout |
|---|---|
| ![Dashboard Admin di ponsel](screenshots/dashboard-mobile.png) | ![Keranjang dan checkout di ponsel](screenshots/cart-mobile.png) |

> Screenshot menggunakan data demo lokal, bukan data transaksi toko sungguhan.

## Fitur

### Admin

- Dashboard ringkasan pendapatan, unit terjual, tren penjualan, dan stok menipis.
- Menambah produk, kategori, harga, serta melakukan restock.
- Mencari dan memfilter produk.
- Melihat atau membatalkan baris transaksi.
- Mengekspor data transaksi ke Excel.

### Kasir

- Mencari produk dan menelusuri kategori.
- Menambahkan produk ke keranjang dan mengatur jumlah belanja.
- Checkout tunai dengan pilihan nominal cepat atau input manual.
- Mencatat pembayaran QRIS.
- Menampilkan dan mencetak struk.
- Layout katalog responsif: grid untuk web/desktop dan rak geser untuk ponsel.

## Teknologi

- **Backend:** Python, Flask
- **Database:** SQLite
- **Frontend:** HTML, Jinja, CSS, JavaScript
- **Ekspor laporan:** Pandas / Excel
- **Pengujian:** `unittest` dan Flask test client

## Menjalankan secara lokal

Python 3.13 digunakan saat pengembangan dan pengujian.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Buka [http://127.0.0.1:5000](http://127.0.0.1:5000).

Untuk demo lokal, kredensial bawaan adalah:

| Peran | Username | Password |
|---|---|---|
| Admin | `admin` | `12345` |
| Kasir | `kasir` | `12345` |

**Jangan gunakan kredensial demo atau database contoh untuk toko sungguhan.** Sebelum deployment, atur kredensial dan secret melalui environment variable serta nonaktifkan akun demo.

## Panduan alur

1. Login sebagai Admin untuk mengelola produk, stok, dan memeriksa dashboard.
2. Login sebagai Kasir untuk mencari barang dan menambahkannya ke keranjang.
3. Pilih metode pembayaran, periksa nominal, lalu selesaikan checkout.
4. Cetak struk dari halaman hasil transaksi.

Panduan hosting demo tersedia di [PANDUAN_DEPLOY_PYTHONANYWHERE.md](PANDUAN_DEPLOY_PYTHONANYWHERE.md).

## Menjalankan pengujian

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

Tes mencakup pembatasan role, halaman utama, inisialisasi katalog, checkout berhasil, validasi pembayaran kurang, dan stok tidak cukup.

## Struktur proyek

```text
.
├── app.py
├── templates/       # Halaman Admin, Kasir, keranjang, login, dan struk
├── static/          # CSS dan JavaScript
├── screenshots/     # Cuplikan UI web dan ponsel untuk README
├── tests/           # Pengujian sistem
├── requirements.txt
└── PANDUAN_DEPLOY_PYTHONANYWHERE.md
```

## Catatan implementasi

- QRIS saat ini hanya dicatat sebagai metode pembayaran di aplikasi; belum terhubung ke payment gateway atau verifikasi eksternal.
- SQLite cocok untuk demo lokal. Penggunaan produksi memerlukan evaluasi penyimpanan persisten, backup, pengamanan akun, dan pengujian tambahan.
- Database lokal, file ekspor, environment, dan virtual environment dikecualikan dari Git melalui `.gitignore`.
