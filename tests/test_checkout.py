import os
import sqlite3
import tempfile
import unittest

from app import app, init_db


class CheckoutTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        app.config['DATABASE'] = os.path.join(self.temp_dir.name, 'test.db')
        app.config['TESTING'] = True
        init_db()

        conn = sqlite3.connect(app.config['DATABASE'])
        conn.execute('DELETE FROM products')
        conn.execute(
            "INSERT INTO products (id, nama_barang, kategori, stok, harga_jual) "
            "VALUES (1, 'Beras', 'Sembako', 5, 10000)"
        )
        conn.execute(
            "INSERT INTO products (id, nama_barang, kategori, stok, harga_jual) "
            "VALUES (2, 'Susu', 'Minuman', 1, 15000)"
        )
        conn.commit()
        conn.close()

        self.client = app.test_client()
        with self.client.session_transaction() as session:
            session['logged_in'] = True
            session['username'] = 'kasir'
            session['role'] = 'kasir'

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_empty_database_gets_demo_products_without_duplicate_seed(self):
        seed_database = os.path.join(self.temp_dir.name, 'seeded.db')
        previous_database = app.config['DATABASE']
        app.config['DATABASE'] = seed_database
        try:
            init_db()
            conn = sqlite3.connect(seed_database)
            initial_count = conn.execute('SELECT COUNT(*) FROM products').fetchone()[0]
            conn.execute(
                "UPDATE products SET stok = 3 WHERE nama_barang = 'Mi instan goreng'"
            )
            conn.commit()
            conn.close()

            init_db()
            conn = sqlite3.connect(seed_database)
            count_after_reinit = conn.execute('SELECT COUNT(*) FROM products').fetchone()[0]
            preserved_stock = conn.execute(
                "SELECT stok FROM products WHERE nama_barang = 'Mi instan goreng'"
            ).fetchone()[0]
            conn.close()
        finally:
            app.config['DATABASE'] = previous_database

        self.assertEqual(initial_count, 20)
        self.assertEqual(count_after_reinit, initial_count)
        self.assertEqual(preserved_stock, 3)

    def test_existing_products_are_preserved_and_missing_demo_items_are_added(self):
        seed_database = os.path.join(self.temp_dir.name, 'existing.db')
        previous_database = app.config['DATABASE']
        conn = sqlite3.connect(seed_database)
        conn.execute('''
            CREATE TABLE products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nama_barang TEXT NOT NULL,
                kategori TEXT DEFAULT 'Umum',
                stok INTEGER NOT NULL,
                harga_jual REAL NOT NULL
            )
        ''')
        conn.executemany(
            "INSERT INTO products (nama_barang, kategori, stok, harga_jual) VALUES (?, ?, ?, ?)",
            [
                ('Mi instan goreng', 'Produk lama', 2, 1234),
                ('Produk lama 1', 'Lainnya', 7, 8000),
                ('Produk lama 2', 'Lainnya', 8, 9000),
                ('Produk lama 3', 'Lainnya', 9, 10000),
            ]
        )
        conn.commit()
        conn.close()

        app.config['DATABASE'] = seed_database
        try:
            init_db()
            conn = sqlite3.connect(seed_database)
            count_after_seed = conn.execute('SELECT COUNT(*) FROM products').fetchone()[0]
            old_product = conn.execute(
                "SELECT kategori, stok, harga_jual FROM products "
                "WHERE nama_barang = 'Mi instan goreng'"
            ).fetchone()
            conn.close()

            init_db()
            conn = sqlite3.connect(seed_database)
            count_after_reinit = conn.execute('SELECT COUNT(*) FROM products').fetchone()[0]
            conn.close()
        finally:
            app.config['DATABASE'] = previous_database

        self.assertEqual(count_after_seed, 23)
        self.assertEqual(old_product, ('Produk lama', 2, 1234.0))
        self.assertEqual(count_after_reinit, count_after_seed)

    def test_admin_dashboard_renders_as_separate_page(self):
        with self.client.session_transaction() as session:
            session['role'] = 'admin'
            session['username'] = 'admin'

        response = self.client.get('/dashboard')

        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Dashboard Admin', response.data)
        self.assertIn(b'Tren pendapatan', response.data)
        self.assertIn(b'Pendapatan hari ini', response.data)
        self.assertIn(b'dashboard-hero', response.data)
        self.assertIn(b'/static/css/style.css', response.data)
        self.assertIn(b'href="/produk"', response.data)
        self.assertIn(b'href="/transaksi"', response.data)

    def test_admin_tools_render_on_separate_routes(self):
        with self.client.session_transaction() as session:
            session['role'] = 'admin'
            session['username'] = 'admin'

        products_page = self.client.get('/produk')
        transactions_page = self.client.get('/transaksi')

        self.assertEqual(products_page.status_code, 200)
        self.assertIn(b'Tambah Produk', products_page.data)
        self.assertEqual(transactions_page.status_code, 200)
        self.assertIn(b'Daftar Penjualan', transactions_page.data)
        self.assertNotIn(b'Tren Pendapatan Harian', products_page.data)

    def test_cashier_landing_and_admin_pages_are_role_separated(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.headers['Location'].endswith('/kasir'))

        restricted_page = self.client.get('/produk', follow_redirects=True)
        self.assertEqual(restricted_page.status_code, 200)
        self.assertIn(b'class="cashier-main"', restricted_page.data)
        self.assertIn(b'id="kasir-product-search"', restricted_page.data)
        self.assertIn(b'data-catalog-group', restricted_page.data)
        self.assertIn(b'class="catalog-category-nav"', restricted_page.data)
        self.assertIn(b'href="/keranjang"', restricted_page.data)
        self.assertNotIn(b'TRANSAKSI BARU', restricted_page.data)
        self.assertNotIn(b'<details', restricted_page.data)
        self.assertNotIn(b'class="sidebar"', restricted_page.data)
        self.assertNotIn(b'Dashboard</span>', restricted_page.data)

    def test_cart_page_retains_items_after_underpayment(self):
        self.client.post('/add_to_cart', data={'product_id': '1', 'qty': '2'})
        cart_page = self.client.get('/keranjang')

        self.assertEqual(cart_page.status_code, 200)
        self.assertIn(b'class="cashier-cart-document"', cart_page.data)
        self.assertIn(b'class="cashier-cart-mobile-title">Keranjang', cart_page.data)
        self.assertIn(b'Keranjang', cart_page.data)
        self.assertIn(b'Beras', cart_page.data)
        self.assertIn(b'name="return_to" value="keranjang"', cart_page.data)

        response = self.client.post(
            '/checkout_cart',
            data={
                'return_to': 'keranjang',
                'payment_method': 'Tunai',
                'cash_paid': '10000'
            },
            follow_redirects=True
        )

        self.assertEqual(response.request.path, '/keranjang')
        self.assertIn(b'Uang yang dibayarkan kurang', response.data)
        with self.client.session_transaction() as session:
            self.assertEqual(session['cart'][0]['qty'], 2)

    def test_login_page_renders(self):
        response = self.client.get('/login')

        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Mini Market POS', response.data)
        self.assertIn(b'username', response.data)

    def test_configured_login_credentials_can_disable_demo_accounts(self):
        config_before = {
            key: app.config[key]
            for key in (
                'ADMIN_USERNAME',
                'ADMIN_PASSWORD',
                'CASHIER_USERNAME',
                'CASHIER_PASSWORD',
                'ALLOW_DEMO_CREDENTIALS'
            )
        }
        app.config.update(
            ADMIN_USERNAME='owner',
            ADMIN_PASSWORD='private-admin-password',
            CASHIER_USERNAME='staff',
            CASHIER_PASSWORD='private-cashier-password',
            ALLOW_DEMO_CREDENTIALS=False
        )
        try:
            response = self.client.post(
                '/login',
                data={'username': 'owner', 'password': 'private-admin-password'}
            )
            self.assertEqual(response.status_code, 302)
            with self.client.session_transaction() as session:
                self.assertEqual(session['role'], 'admin')
                session.clear()

            response = self.client.post(
                '/login',
                data={'username': 'admin', 'password': '12345'}
            )
            self.assertEqual(response.status_code, 200)
            self.assertNotIn(b'Akun demo', response.data)
            self.assertIn(b'Username atau password salah.', response.data)
        finally:
            app.config.update(config_before)

    def test_cash_checkout_saves_stock_and_shows_change(self):
        self.client.post('/add_to_cart', data={'product_id': '1', 'qty': '2'})
        cashier_page = self.client.get('/kasir')
        self.assertIn(b'name="cash_paid"', cashier_page.data)
        response = self.client.post(
            '/checkout_cart',
            data={'payment_method': 'Tunai', 'cash_paid': '25000'}
        )

        self.assertEqual(response.status_code, 302)
        receipt = self.client.get('/receipt')
        self.assertEqual(receipt.status_code, 200)
        self.assertIn(b'Kasir: kasir', receipt.data)
        self.assertIn(b'5.000', receipt.data)

        conn = sqlite3.connect(app.config['DATABASE'])
        stock = conn.execute('SELECT stok FROM products WHERE id = 1').fetchone()[0]
        transaction_count = conn.execute('SELECT COUNT(*) FROM transactions').fetchone()[0]
        conn.close()
        self.assertEqual(stock, 3)
        self.assertEqual(transaction_count, 1)

    def test_underpayment_keeps_cart_and_does_not_change_stock(self):
        self.client.post('/add_to_cart', data={'product_id': '1', 'qty': '2'})
        response = self.client.post(
            '/checkout_cart',
            data={'payment_method': 'Tunai', 'cash_paid': '10000'},
            follow_redirects=True
        )

        self.assertIn('Uang yang dibayarkan kurang'.encode(), response.data)
        with self.client.session_transaction() as session:
            self.assertEqual(session['cart'][0]['qty'], 2)

        conn = sqlite3.connect(app.config['DATABASE'])
        stock = conn.execute('SELECT stok FROM products WHERE id = 1').fetchone()[0]
        transaction_count = conn.execute('SELECT COUNT(*) FROM transactions').fetchone()[0]
        conn.close()
        self.assertEqual(stock, 5)
        self.assertEqual(transaction_count, 0)

    def test_insufficient_stock_prevents_partial_checkout(self):
        with self.client.session_transaction() as session:
            session['cart'] = [
                {'product_id': 1, 'nama_barang': 'Beras', 'qty': 2, 'harga_jual': 10000, 'subtotal': 20000},
                {'product_id': 2, 'nama_barang': 'Susu', 'qty': 2, 'harga_jual': 15000, 'subtotal': 30000},
            ]

        response = self.client.post(
            '/checkout_cart',
            data={'payment_method': 'Tunai', 'cash_paid': '50000'},
            follow_redirects=True
        )

        self.assertIn('transaksi belum disimpan'.encode(), response.data)
        conn = sqlite3.connect(app.config['DATABASE'])
        stocks = conn.execute('SELECT stok FROM products ORDER BY id').fetchall()
        transaction_count = conn.execute('SELECT COUNT(*) FROM transactions').fetchone()[0]
        conn.close()
        self.assertEqual([row[0] for row in stocks], [5, 1])
        self.assertEqual(transaction_count, 0)


if __name__ == '__main__':
    unittest.main()
