import os
import psycopg2
from flask import Flask, render_template, request, redirect, url_for, session, flash
from psycopg2.extras import RealDictCursor
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

app = Flask(__name__)
app.secret_key = "pepox_clave_secreta"

# --- CONEXIÓN HÍBRIDA (NUBE + CASA) ---
def get_db_connection():
    database_url = os.environ.get('DATABASE_URL')
    if database_url:
        # Estamos en la Nube (Render/Neon)
        conn = psycopg2.connect(database_url, client_encoding='UTF8')
    else:
        # Estamos en Casa (Local)
        conn = psycopg2.connect(
            host="localhost",
            database="restaurante_db",
            user="postgres",
            password="America12", # <-- Tu contraseña local
            client_encoding='UTF8'
        )
    return conn

# --- DECORADOR DE LOGIN ---
def login_required(role=None):
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            if 'user' not in session:
                return redirect(url_for('login'))
            return f(*args, **kwargs)
        return wrapped
    return decorator

# --- RUTAS ---

@app.route('/setup_admin')
def setup_admin():
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        # Crear Tablas Mínimas para Login
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                username TEXT UNIQUE,
                password_hash TEXT,
                role TEXT
            );
            CREATE TABLE IF NOT EXISTS Clientes (
                id_cliente SERIAL PRIMARY KEY,
                nombre VARCHAR(150),
                telefono VARCHAR(50),
                correo VARCHAR(100),
                direccion TEXT,
                activo BOOLEAN DEFAULT TRUE
            );
            -- (Aquí se deberían agregar el resto de tus tablas: Platillos, Pedidos, etc.)
        """)
        # Crear Admin
        pwd = generate_password_hash("admin123")
        cur.execute("INSERT INTO users (username, password_hash, role) VALUES ('admin', %s, 'admin') ON CONFLICT DO NOTHING;", (pwd,))
        conn.commit()
        cur.close(); conn.close()
        return "<h1>Instalación Lista.</h1> <a href='/login'>Ir al Login</a>"
    except Exception as e:
        return f"Error: {e}"

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT password_hash FROM users WHERE username=%s", (username,))
        user = cur.fetchone()
        cur.close(); conn.close()
        
        if user and check_password_hash(user[0], password):
            session['user'] = username
            return redirect(url_for('index'))
        else:
            flash("Datos incorrectos")
            
    return render_template('login.html') # <-- Busca en la carpeta templates

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/')
@login_required()
def index():
    return render_template('index.html') # <-- Busca en la carpeta templates

@app.route('/clientes', methods=['GET', 'POST'])
@login_required()
def clientes():
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    
    if request.method == 'POST':
        if 'delete_id' in request.form:
            cur.execute("DELETE FROM Clientes WHERE id_cliente=%s", (request.form['delete_id'],))
        else:
            cur.execute("INSERT INTO Clientes (nombre, telefono, correo, direccion) VALUES (%s,%s,%s,%s)",
                        (request.form['nombre'], request.form['telefono'], request.form['correo'], request.form['direccion']))
        conn.commit()
    
    cur.execute("SELECT * FROM Clientes ORDER BY id_cliente DESC")
    data = cur.fetchall()
    cur.close(); conn.close()
    
    return render_template('clientes.html', clientes=data) # <-- Busca en la carpeta templates

if __name__ == '__main__':
    app.run(debug=True, port=5000)