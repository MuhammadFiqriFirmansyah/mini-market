# Panduan hosting gratis di PythonAnywhere

Panduan ini untuk demo/tugas. Free hosting tidak disarankan untuk menjalankan toko sungguhan atau menyimpan data pelanggan.

## 1. Buat akun dan aplikasi

1. Daftar akun Beginner gratis di [PythonAnywhere](https://www.pythonanywhere.com/registration/register/beginner/).
2. Buka tab **Web** lalu pilih **Add a new web app**.
3. Pilih **Manual configuration** dan Python 3.13.
4. URL aplikasi akan berbentuk `https://NAMA_PENGGUNA.pythonanywhere.com`.

## 2. Unggah file proyek

Buat folder proyek di home akun, misalnya `/home/NAMA_PENGGUNA/mini-market`, lalu unggah:

- `app.py`, `wsgi.py`, `requirements.txt`
- folder `templates/` dan `static/`
- `toko_kelontong.db` hanya jika ingin membawa katalog/transaksi demo yang sudah ada

Jangan unggah folder `.venv`. Jangan unggah database yang berisi data pribadi atau transaksi sungguhan.

## 3. Siapkan dependensi

Buka **Consoles** → **Bash**, lalu jalankan:

```bash
mkvirtualenv --python=/usr/bin/python3.13 minimarket-venv
pip install -r /home/NAMA_PENGGUNA/mini-market/requirements.txt
```

Di tab **Web**, isi bagian **Virtualenv** dengan:

```text
/home/NAMA_PENGGUNA/.virtualenvs/minimarket-venv
```

## 4. Atur WSGI dan akun

Di tab **Web**, buka tautan file konfigurasi WSGI. Ganti `NAMA_PENGGUNA` dan path proyek sesuai akunmu, lalu gunakan pola berikut:

```python
import os
import sys

project_dir = '/home/NAMA_PENGGUNA/mini-market'
if project_dir not in sys.path:
    sys.path.insert(0, project_dir)

os.environ['MINIMARKET_SECRET_KEY'] = 'TEMPEL_SECRET_RANDOM_DI_SINI'
os.environ['MINIMARKET_ADMIN_USERNAME'] = 'GANTI_USERNAME_ADMIN'
os.environ['MINIMARKET_ADMIN_PASSWORD'] = 'GANTI_PASSWORD_ADMIN'
os.environ['MINIMARKET_CASHIER_USERNAME'] = 'GANTI_USERNAME_KASIR'
os.environ['MINIMARKET_CASHIER_PASSWORD'] = 'GANTI_PASSWORD_KASIR'
os.environ['MINIMARKET_ALLOW_DEMO_CREDENTIALS'] = 'false'
os.environ['MINIMARKET_COOKIE_SECURE'] = 'true'

from wsgi import application
```

Buat nilai secret acak di Bash dengan:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Tempel hasilnya hanya di konfigurasi WSGI akunmu—jangan masukkan secret atau password ke file proyek yang dibagikan. Dengan pengaturan di atas, akun demo `admin/kasir` dengan password `12345` dinonaktifkan. Database SQLite akan berada di folder proyek dan tersimpan di home akun.

## 5. Jalankan

Kembali ke tab **Web**, tekan **Reload**, lalu buka URL yang diberikan PythonAnywhere. Simpan backup `toko_kelontong.db` secara berkala. Perubahan data pada aplikasi tidak otomatis tersalin ke komputer lokal.

PythonAnywhere menyediakan satu web app pada paket gratis terbatas. Sebagai pembanding, filesystem Render Free bersifat sementara dan file SQLite dapat hilang saat layanan tidur, restart, atau deploy ulang; lihat [batasan Render Free](https://render.com/docs/free).

Dokumentasi resmi: [PythonAnywhere Flask setup](https://help.pythonanywhere.com/pages/Flask/) dan [paket/harga PythonAnywhere](https://www.pythonanywhere.com/pricing/).
