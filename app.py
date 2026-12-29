from flask import Flask, flash, render_template, request, redirect, url_for, send_file, session
import sqlite3
import pandas as pd
from datetime import datetime
import math
import os

app = Flask(__name__)
app.secret_key = os.environ.get('MINIMARKET_SECRET_KEY') or os.urandom(32)
app.config['ADMIN_USERNAME'] = os.environ.get('MINIMARKET_ADMIN_USERNAME', 'admin')
app.config['ADMIN_PASSWORD'] = os.environ.get('MINIMARKET_ADMIN_PASSWORD', '12345')
app.config['CASHIER_USERNAME'] = os.environ.get('MINIMARKET_CASHIER_USERNAME', 'kasir')
app.config['CASHIER_PASSWORD'] = os.environ.get('MINIMARKET_CASHIER_PASSWORD', '12345')
app.config['ALLOW_DEMO_CREDENTIALS'] = (
    os.environ.get('MINIMARKET_ALLOW_DEMO_CREDENTIALS', 'true').lower() == 'true'
)
app.config['SESSION_COOKIE_SECURE'] = (
    os.environ.get('MINIMARKET_COOKIE_SECURE', 'false').lower() == 'true'
)
app.config['DATABASE'] = os.environ.get(
    'MINIMARKET_DATABASE',
    os.path.join(app.root_path, 'toko_kelontong.db')
)

def get_db_connection():
    conn = sqlite3.connect(app.config['DATABASE'])
    conn.row_factory = sqlite3.Row
    return conn

class CheckoutError(Exception):
    pass

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nama_barang TEXT NOT NULL,
            kategori TEXT DEFAULT 'Umum',
            stok INTEGER NOT NULL,
            harga_jual REAL NOT NULL
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tanggal TEXT NOT NULL,
            product_id INTEGER,
            qty INTEGER NOT NULL,
            total_harga REAL NOT NULL,
            kembalian REAL DEFAULT 0,
            FOREIGN KEY (product_id) REFERENCES products (id)
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS app_metadata (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
    ''')
    cursor.execute("SELECT 1 FROM app_metadata WHERE key = 'starter_catalog_v1'")
    if cursor.fetchone() is None:
        starter_products = [
            ('Mi instan goreng', 'Makanan Instan', 30, 3500),
            ('Mi instan rasa ayam', 'Makanan Instan', 24, 3500),
            ('Bubur instan ayam', 'Makanan Instan', 12, 6500),
            ('Keripik kentang', 'Snack', 15, 9000),
            ('Keripik singkong pedas', 'Snack', 14, 7000),
            ('Biskuit cokelat', 'Snack', 18, 8000),
            ('Wafer vanila', 'Snack', 20, 6000),
            ('Roti tawar', 'Roti & Dairy', 8, 18000),
            ('Roti isi cokelat', 'Roti & Dairy', 12, 7000),
            ('Susu UHT 250 ml', 'Roti & Dairy', 16, 8000),
            ('Yogurt 200 ml', 'Roti & Dairy', 8, 10000),
            ('Air mineral 600 ml', 'Minuman', 30, 4000),
            ('Teh melati 350 ml', 'Minuman', 22, 5000),
            ('Kopi susu 250 ml', 'Minuman', 12, 9000),
            ('Minuman jeruk 350 ml', 'Minuman', 15, 6000),
            ('Beras 5 kg', 'Sembako', 6, 72000),
            ('Gula pasir 1 kg', 'Sembako', 10, 16000),
            ('Minyak goreng 1 L', 'Sembako', 4, 18000),
            ('Telur ayam 1 kg', 'Sembako', 5, 29000),
            ('Tisu wajah 250 lembar', 'Kebutuhan Rumah', 12, 12000),
        ]
        for nama_barang, kategori, stok, harga_jual in starter_products:
            cursor.execute(
                "SELECT 1 FROM products WHERE LOWER(nama_barang) = LOWER(?)",
                (nama_barang,)
            )
            if cursor.fetchone() is None:
                cursor.execute(
                    "INSERT INTO products (nama_barang, kategori, stok, harga_jual) "
                    "VALUES (?, ?, ?, ?)",
                    (nama_barang, kategori, stok, harga_jual)
                )
        cursor.execute(
            "INSERT INTO app_metadata (key, value) VALUES ('starter_catalog_v1', 'done')"
        )
    conn.commit()
    conn.close()

@app.before_request
def require_login():
    allowed_routes = ['login', 'static']
    if 'logged_in' not in session and request.endpoint not in allowed_routes:
        return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        username = request.form.get('username', '').strip().lower()
        password = request.form.get('password', '').strip()
        
        if username == app.config['ADMIN_USERNAME'] and password == app.config['ADMIN_PASSWORD']:
            session['logged_in'] = True
            session['username'] = app.config['ADMIN_USERNAME']
            session['role'] = 'admin'
            return redirect(url_for('index'))
        elif username == app.config['CASHIER_USERNAME'] and password == app.config['CASHIER_PASSWORD']:
            session['logged_in'] = True
            session['username'] = app.config['CASHIER_USERNAME']
            session['role'] = 'kasir'
            return redirect(url_for('index'))
        elif app.config['ALLOW_DEMO_CREDENTIALS'] and username == 'admin' and password == '12345':
            session['logged_in'] = True
            session['username'] = 'admin'
            session['role'] = 'admin'
            return redirect(url_for('index'))
        elif app.config['ALLOW_DEMO_CREDENTIALS'] and username == 'kasir' and password == '12345':
            session['logged_in'] = True
            session['username'] = 'kasir'
            session['role'] = 'kasir'
            return redirect(url_for('index'))
        else:
            error = 'Username atau password salah.'
            
    return render_template('login.html', error=error)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/')
def index():
    if session.get('role') == 'admin':
        return redirect(url_for('dashboard'))
    return redirect(url_for('kasir'))

def load_product_data(search_query='', selected_category=''):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT DISTINCT kategori FROM products ORDER BY kategori")
        categories = [row['kategori'] for row in cursor.fetchall()]

        query = "SELECT * FROM products WHERE 1=1"
        params = []
        if search_query:
            query += " AND nama_barang LIKE ?"
            params.append('%' + search_query + '%')
        if selected_category and selected_category != 'Semua':
            query += " AND kategori = ?"
            params.append(selected_category)

        cursor.execute(query + " ORDER BY nama_barang", params)
        products = cursor.fetchall()
        cursor.execute("SELECT * FROM products ORDER BY nama_barang")
        all_products = cursor.fetchall()
        low_stock = [product for product in all_products if product['stok'] <= 5]
        return categories, products, all_products, low_stock
    finally:
        conn.close()

def group_catalog_products(products):
    group_by_category = {
        'makanan instan': 'Makanan',
        'snack': 'Makanan',
        'roti & dairy': 'Makanan',
        'minuman': 'Minuman',
        'sembako': 'Sembako',
        'kebutuhan rumah': 'Rumah Tangga'
    }
    groups = {}
    for product in products:
        group_name = group_by_category.get(product['kategori'].strip().lower(), 'Lainnya')
        groups.setdefault(group_name, []).append(product)

    group_order = ('Makanan', 'Minuman', 'Sembako', 'Rumah Tangga', 'Lainnya')
    return [
        {'name': name, 'products': groups[name]}
        for name in group_order
        if groups.get(name)
    ]

def load_transactions():
    conn = get_db_connection()
    try:
        return conn.execute("""
            SELECT t.id, t.tanggal, p.nama_barang, t.qty, t.total_harga, t.kembalian
            FROM transactions t
            JOIN products p ON t.product_id = p.id
            ORDER BY t.id DESC
        """).fetchall()
    finally:
        conn.close()

@app.route('/dashboard')
def dashboard():
    if session.get('role') != 'admin':
        return redirect(url_for('index'))

    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT SUM(total_harga) FROM transactions")
        total_pendapatan = cursor.fetchone()[0] or 0
        cursor.execute("""
            SELECT COALESCE(SUM(total_harga), 0), COALESCE(SUM(qty), 0)
            FROM transactions
            WHERE date(tanggal) = date('now', 'localtime')
        """)
        pendapatan_hari_ini, barang_terjual_hari_ini = cursor.fetchone()
        cursor.execute("""
            SELECT SUBSTR(tanggal, 1, 10) as tgl, SUM(total_harga) as harian
            FROM transactions
            GROUP BY tgl
            ORDER BY tgl DESC
            LIMIT 7
        """)
        chart_data = list(reversed(cursor.fetchall()))
        chart_labels = [row['tgl'] for row in chart_data]
        chart_values = [row['harian'] for row in chart_data]
        cursor.execute("SELECT * FROM products ORDER BY nama_barang")
        all_products = cursor.fetchall()
        low_stock = sorted(
            (product for product in all_products if product['stok'] <= 5),
            key=lambda product: product['stok']
        )
    finally:
        conn.close()

    return render_template(
        'index.html',
        total_pendapatan=total_pendapatan,
        pendapatan_hari_ini=pendapatan_hari_ini,
        barang_terjual_hari_ini=barang_terjual_hari_ini,
        today_label=datetime.now().strftime('%d-%m-%Y'),
        all_products=all_products,
        low_stock=low_stock,
        chart_labels=chart_labels,
        chart_values=chart_values
    )

@app.route('/produk')
def produk():
    if session.get('role') != 'admin':
        return redirect(url_for('index'))

    search_query = request.args.get('search', '').strip()
    selected_category = request.args.get('category', '').strip()
    categories, products, all_products, low_stock = load_product_data(
        search_query, selected_category
    )
    return render_template(
        'produk.html',
        products=products,
        all_products=all_products,
        low_stock=low_stock,
        search_query=search_query,
        categories=categories,
        selected_category=selected_category
    )

@app.route('/transaksi')
def transaksi():
    if session.get('role') != 'admin':
        return redirect(url_for('index'))
    return render_template('transaksi.html', transactions=load_transactions())

@app.route('/kasir')
def kasir():
    _, _, all_products, _ = load_product_data()
    cart = session.get('cart', [])
    cart_total = sum(item['subtotal'] for item in cart)
    cart_count = sum(item['qty'] for item in cart)
    return render_template(
        'kasir.html',
        product_groups=group_catalog_products(all_products),
        product_positions={
            product['id']: position
            for position, product in enumerate(all_products)
        },
        products=all_products,
        cart=cart,
        cart_total=cart_total,
        cart_count=cart_count
    )

@app.route('/keranjang')
def keranjang():
    cart = session.get('cart', [])
    cart_total = sum(item['subtotal'] for item in cart)
    cart_count = sum(item['qty'] for item in cart)
    return render_template(
        'keranjang.html',
        cart=cart,
        cart_total=cart_total,
        cart_count=cart_count
    )

@app.route('/add_to_cart', methods=['POST'])
def add_to_cart():
    try:
        product_id = int(request.form.get('product_id', ''))
        qty = int(request.form.get('qty', '1'))
    except ValueError:
        flash('Pilih barang dan masukkan jumlah yang valid.', 'error')
        return redirect(url_for('kasir'))

    if qty < 1:
        flash('Jumlah beli minimal 1.', 'error')
        return redirect(url_for('kasir'))

    conn = get_db_connection()
    try:
        prod = conn.execute(
            "SELECT id, nama_barang, stok, harga_jual FROM products WHERE id = ?",
            (product_id,)
        ).fetchone()
    finally:
        conn.close()

    if prod:
        p_id, nama_barang, stok, harga_jual = prod
        cart = session.get('cart', [])
        existing_item = next((item for item in cart if item['product_id'] == p_id), None)
        total_qty = qty + (existing_item['qty'] if existing_item else 0)

        if stok < total_qty:
            flash(f'Stok {nama_barang} tidak mencukupi. Tersedia {stok}.', 'error')
            return redirect(url_for('kasir'))

        if existing_item:
            existing_item['qty'] = total_qty
            existing_item['harga_jual'] = harga_jual
            existing_item['subtotal'] = total_qty * harga_jual
        else:
            cart.append({
                'product_id': p_id,
                'nama_barang': nama_barang,
                'qty': qty,
                'harga_jual': harga_jual,
                'subtotal': qty * harga_jual
            })
        session['cart'] = cart
        flash(f'{nama_barang} ditambahkan ke keranjang.', 'success')
    else:
        flash('Barang tidak ditemukan.', 'error')

    return redirect(url_for('kasir'))

@app.route('/remove_from_cart/<int:index>')
def remove_from_cart(index):
    cart = session.get('cart', [])
    if 0 <= index < len(cart):
        cart.pop(index)
        session['cart'] = cart
    if request.args.get('return_to') == 'keranjang':
        return redirect(url_for('keranjang'))
    return redirect(url_for('kasir'))

@app.route('/checkout_cart', methods=['POST'])
def checkout_cart():
    payment_method = request.form.get('payment_method', 'Tunai')
    cart = session.get('cart', [])
    return_endpoint = (
        'keranjang'
        if request.form.get('return_to') == 'keranjang'
        else 'kasir'
    )
    
    if not cart:
        flash('Keranjang masih kosong.', 'error')
        return redirect(url_for(return_endpoint))

    if payment_method not in ('Tunai', 'QRIS'):
        flash('Metode pembayaran tidak valid.', 'error')
        return redirect(url_for(return_endpoint))

    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute('BEGIN IMMEDIATE')

        updated_cart = []
        cart_total = 0
        for item in cart:
            try:
                product_id = int(item['product_id'])
                qty = int(item['qty'])
            except (KeyError, TypeError, ValueError):
                raise CheckoutError('Data keranjang tidak valid. Susun ulang transaksi.')

            if qty < 1:
                raise CheckoutError('Jumlah barang di keranjang tidak valid.')

            product = cursor.execute(
                "SELECT id, nama_barang, stok, harga_jual FROM products WHERE id = ?",
                (product_id,)
            ).fetchone()
            if product is None:
                raise CheckoutError('Salah satu barang sudah tidak tersedia.')
            if product['stok'] < qty:
                raise CheckoutError(
                    f"Stok {product['nama_barang']} tersisa {product['stok']}; "
                    'transaksi belum disimpan.'
                )

            subtotal = qty * product['harga_jual']
            updated_cart.append({
                'product_id': product_id,
                'nama_barang': product['nama_barang'],
                'qty': qty,
                'harga_jual': product['harga_jual'],
                'subtotal': subtotal
            })
            cart_total += subtotal

        if payment_method == 'Tunai':
            try:
                cash_paid = float(request.form.get('cash_paid', ''))
            except ValueError:
                raise CheckoutError('Masukkan jumlah uang tunai yang dibayarkan.')

            if not math.isfinite(cash_paid) or cash_paid < cart_total:
                raise CheckoutError('Uang yang dibayarkan kurang dari total belanja.')
        else:
            cash_paid = cart_total

        tanggal = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        for index, item in enumerate(updated_cart):
            cursor.execute(
                "UPDATE products SET stok = stok - ? WHERE id = ? AND stok >= ?",
                (item['qty'], item['product_id'], item['qty'])
            )
            if cursor.rowcount != 1:
                raise CheckoutError('Stok berubah saat transaksi diproses. Periksa keranjang.')

            item_kembalian = (
                cash_paid - cart_total
                if index == len(updated_cart) - 1 and payment_method == 'Tunai'
                else 0
            )
            cursor.execute(
                "INSERT INTO transactions (tanggal, product_id, qty, total_harga, kembalian) "
                "VALUES (?, ?, ?, ?, ?)",
                (tanggal, item['product_id'], item['qty'], item['subtotal'], item_kembalian)
            )
        conn.commit()
    except CheckoutError as error:
        conn.rollback()
        flash(str(error), 'error')
        return redirect(url_for(return_endpoint))
    finally:
        conn.close()
    
    session['last_receipt'] = {
        'tanggal': tanggal,
        'cart_items': updated_cart,
        'total': cart_total,
        'payment_method': payment_method,
        'cash_paid': cash_paid,
        'change': (cash_paid - cart_total) if payment_method == 'Tunai' else 0,
        'kasir': session.get('username', 'Kasir')
    }
    
    session['cart'] = []
    flash('Transaksi berhasil disimpan.', 'success')
    return redirect(url_for('print_receipt'))

@app.route('/receipt')
def print_receipt():
    receipt_data = session.get('last_receipt')
    if not receipt_data:
        return redirect(url_for('index'))
    return render_template('struk.html', receipt=receipt_data)

@app.route('/add_product', methods=['POST'])
def add_product():
    if session.get('role') != 'admin':
        return redirect(url_for('index'))
        
    nama_barang = request.form.get('nama_barang', '').strip().lower()
    kategori = request.form.get('kategori', 'Umum').strip()
    stok_tambah = int(request.form.get('stok', 0))
    harga_jual = float(request.form.get('harga_jual', 0))
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, stok FROM products WHERE LOWER(nama_barang) = ?", (nama_barang,))
    existing = cursor.fetchone()
    
    if existing:
        prod_id, current_stok = existing
        new_stok = current_stok + stok_tambah
        cursor.execute("UPDATE products SET stok = ?, harga_jual = ?, kategori = ? WHERE id = ?", (new_stok, harga_jual, kategori, prod_id))
    else:
        cursor.execute("INSERT INTO products (nama_barang, kategori, stok, harga_jual) VALUES (?, ?, ?, ?)", (nama_barang, kategori, stok_tambah, harga_jual))
        
    conn.commit()
    conn.close()
    return redirect(url_for('produk'))

@app.route('/restock/<int:id>', methods=['POST'])
def restock(id):
    if session.get('role') != 'admin':
        return redirect(url_for('index'))
        
    tambah_stok = int(request.form.get('tambah_stok', 0))
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE products SET stok = stok + ? WHERE id = ?", (tambah_stok, id))
    conn.commit()
    conn.close()
    return redirect(url_for('produk'))

@app.route('/delete_transaction/<int:id>', methods=['POST'])
def delete_transaction(id):
    if session.get('role') != 'admin':
        return redirect(url_for('index'))
        
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT product_id, qty FROM transactions WHERE id = ?", (id,))
    trx = cursor.fetchone()
    
    if trx:
        product_id, qty = trx
        cursor.execute("UPDATE products SET stok = stok + ? WHERE id = ?", (qty, product_id))
        cursor.execute("DELETE FROM transactions WHERE id = ?", (id,))
        
    conn.commit()
    conn.close()
    return redirect(url_for('transaksi'))

@app.route('/export_report')
def export_report():
    if session.get('role') != 'admin':
        return redirect(url_for('index'))
        
    conn = get_db_connection()
    query = """
        SELECT t.id AS 'ID Transaksi', t.tanggal AS 'Tanggal & Waktu', 
               p.nama_barang AS 'Nama Barang', t.qty AS 'Jumlah Beli', 
               t.total_harga AS 'Total Harga (Rp)', t.kembalian AS 'Kembalian (Rp)'
        FROM transactions t
        JOIN products p ON t.product_id = p.id
    """
    df = pd.read_sql(query, conn)
    conn.close()
    
    file_path = 'Laporan_Keuangan_Supermarket_Mini.xlsx'
    df.to_excel(file_path, index=False)
    return send_file(file_path, as_attachment=True)

if __name__ == '__main__':
    init_db()
    app.run(debug=False, port=5000)