from flask import Flask, jsonify, request, render_template, redirect, url_for, session, flash
import sqlite3
from pathlib import Path
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
import os
import re

app = Flask(__name__)
app.secret_key = os.environ.get('STYLEHUB_SECRET_KEY', 'change-this-secret-before-deployment')
DB_PATH = Path(__file__).with_name('stylehub.db')

PRODUCTS = [
    {"id": 1, "name": "Classic White T-Shirt", "category": "Men", "price": 499, "description": "Everyday comfort in soft cotton.", "image": "https://images.unsplash.com/photo-1521572163474-6864f9cf17ab?w=900"},
    {"id": 2, "name": "Casual Denim Jacket", "category": "Men", "price": 1499, "description": "A timeless layer for every season.", "image": "https://images.unsplash.com/photo-1516257984-b1b4d707412e?w=900"},
    {"id": 3, "name": "Relaxed Fit Hoodie", "category": "Men", "price": 999, "description": "A cosy essential for laid-back days.", "image": "https://images.unsplash.com/photo-1556821840-3a63f95609a7?w=900"},
    {"id": 4, "name": "Floral Summer Dress", "category": "Women", "price": 1299, "description": "Lightweight style for sunny days.", "image": "https://images.unsplash.com/photo-1496747611176-843222e1e57c?w=900"},
    {"id": 5, "name": "Everyday Cotton Shirt", "category": "Women", "price": 899, "description": "An easy-to-style wardrobe staple.", "image": "https://images.unsplash.com/photo-1598554747436-c9293d6a588f?w=900"},
    {"id": 6, "name": "Minimal Sneakers", "category": "Accessories", "price": 1799, "description": "Clean design made for daily wear.", "image": "https://images.unsplash.com/photo-154鞋".replace("154鞋", "1542291026-7eec264c27ff") + "?w=900"},
    {"id": 7, "name": "Leather Crossbody Bag", "category": "Accessories", "price": 1199, "description": "A compact companion for essentials.", "image": "https://images.unsplash.com/photo-1548036328-c9fa89d128fa?w=900"},
    {"id": 8, "name": "Everyday Sunglasses", "category": "Accessories", "price": 699, "description": "A simple finishing touch.", "image": "https://images.unsplash.com/photo-151 eyewear".replace("151 eyewear", "1511499767150-a48a237f0083") + "?w=900"}
]

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        conn.execute('''CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )''')
        conn.execute('''CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT NOT NULL,
            email TEXT NOT NULL,
            address TEXT NOT NULL,
            items TEXT NOT NULL,
            total REAL NOT NULL,
            created_at TEXT NOT NULL
        )''')

@app.route('/')
def home():
    return render_template('index.html', user=session.get('user'))

@app.route('/register', methods=['GET', 'POST'], strict_slashes=False)
def register():
    if session.get('user'):
        return redirect(url_for('home'))
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')
        if not name or not email or not password or not confirm:
            flash('Please complete every field.', 'error')
        elif not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', email):
            flash('Enter a valid email address.', 'error')
        elif len(password) < 8:
            flash('Password must contain at least 8 characters.', 'error')
        elif password != confirm:
            flash('Passwords do not match.', 'error')
        else:
            try:
                with get_db() as conn:
                    conn.execute('INSERT INTO users (name,email,password_hash,created_at) VALUES (?,?,?,?)',
                                 (name, email, generate_password_hash(password), datetime.now().isoformat(timespec='seconds')))
                session['user'] = {'name': name, 'email': email}
                flash('Your account has been created. Welcome to StyleHub!', 'success')
                return redirect(url_for('home'))
            except sqlite3.IntegrityError:
                flash('An account with that email already exists. Please log in.', 'error')
    return render_template('auth.html', mode='register')

@app.route('/login', methods=['GET', 'POST'], strict_slashes=False)
def login():
    if session.get('user'):
        return redirect(url_for('home'))
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        with get_db() as conn:
            user = conn.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
        if user and check_password_hash(user['password_hash'], password):
            session['user'] = {'name': user['name'], 'email': user['email']}
            flash('Welcome back!', 'success')
            return redirect(url_for('home'))
        flash('Incorrect email or password.', 'error')
    return render_template('auth.html', mode='login')

@app.get('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'success')
    return redirect(url_for('login'))

@app.get('/api/products')
def products():
    category = request.args.get('category', 'All')
    search = request.args.get('search', '').strip().lower()
    result = PRODUCTS
    if category != 'All':
        result = [p for p in result if p['category'] == category]
    if search:
        result = [p for p in result if search in p['name'].lower() or search in p['description'].lower()]
    return jsonify(result)

@app.post('/api/orders')
def create_order():
    if not session.get('user'):
        return jsonify({"error": "Please log in before placing an order."}), 401
    data = request.get_json(silent=True) or {}
    name = session['user']['name']
    email = session['user']['email']
    address = str(data.get('address', '')).strip()
    items = data.get('items', [])
    if not name or not email or not address or not isinstance(items, list) or not items:
        return jsonify({"error": "Please provide your name, email, address and at least one item."}), 400

    clean_items, total = [], 0
    for item in items:
        try:
            product_id, quantity = int(item.get('product_id')), int(item.get('quantity'))
        except (TypeError, ValueError, AttributeError):
            return jsonify({"error": "Invalid cart item."}), 400
        product = next((p for p in PRODUCTS if p['id'] == product_id), None)
        if not product or quantity < 1 or quantity > 20:
            return jsonify({"error": "One or more cart items are invalid."}), 400
        clean_items.append({"product_id": product_id, "name": product['name'], "quantity": quantity, "unit_price": product['price']})
        total += product['price'] * quantity

    with get_db() as conn:
        cursor = conn.execute(
            'INSERT INTO orders (customer_name,email,address,items,total,created_at) VALUES (?,?,?,?,?,?)',
            (name, email, address, __import__('json').dumps(clean_items), total, datetime.now().isoformat(timespec='seconds'))
        )
        order_id = cursor.lastrowid
    return jsonify({"message": "Order placed successfully!", "order_id": order_id, "total": total}), 201

@app.get('/api/health')
def health():
    return jsonify({"status": "ok", "message": "StyleHub backend is running"})

# Initialize the local database when the application starts.
init_db()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
