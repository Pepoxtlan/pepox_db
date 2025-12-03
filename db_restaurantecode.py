import os
import psycopg2
from flask import Flask, render_template_string, request, redirect, url_for, session, flash, jsonify
from psycopg2.extras import RealDictCursor
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from datetime import datetime
from decimal import Decimal
import json 

app = Flask(__name__)
app.secret_key = "pepox_secret_key_super_segura"

# --- 1. CONEXIÓN A BASE DE DATOS (MODO HÍBRIDO) ---
def get_db_connection():
    database_url = os.environ.get('DATABASE_URL')
    if database_url:
        # Nube (Neon/Render)
        conn = psycopg2.connect(database_url, client_encoding='UTF8')
    else:
        # Local (Tu PC)
        conn = psycopg2.connect(
            host="localhost",
            database="restaurante_db",
            user="postgres",
            password="America12", # <-- Tu contraseña local
            client_encoding='UTF8'
        )
    return conn

# --- 2. DISEÑO HTML (TODO EN UNO) ---
# Esta plantilla base tiene el menú y los estilos profesionales
BASE_LAYOUT = """
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Pepox Manager - Sistema Restaurante</title>
    <style>
        body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; margin: 0; background-color: #f4f6f9; color: #333; }
        /* Navbar */
        .navbar { background-color: #343a40; overflow: hidden; padding: 0 20px; display: flex; align-items: center; justify-content: space-between; }
        .navbar a { color: #f8f9fa; text-align: center; padding: 14px 16px; text-decoration: none; font-size: 16px; }
        .navbar a:hover { background-color: #495057; color: white; }
        .navbar .brand { font-weight: bold; font-size: 1.2em; color: #ffc107; }
        .nav-links { display: flex; }
        
        /* Contenedor */
        .container { padding: 20px; max-width: 1200px; margin: auto; }
        
        /* Tarjetas y Tablas */
        .card { background: white; padding: 20px; margin-bottom: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        h1, h2 { color: #0056b3; border-bottom: 2px solid #e9ecef; padding-bottom: 10px; }
        
        table { width: 100%; border-collapse: collapse; margin-top: 15px; }
        th, td { padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }
        th { background-color: #007bff; color: white; }
        tr:hover { background-color: #f1f1f1; }
        
        /* Botones y Forms */
        .btn { padding: 8px 12px; border: none; border-radius: 4px; cursor: pointer; text-decoration: none; display: inline-block; font-size: 14px; }
        .btn-primary { background-color: #007bff; color: white; }
        .btn-danger { background-color: #dc3545; color: white; }
        .btn-success { background-color: #28a745; color: white; }
        .btn:hover { opacity: 0.9; }
        
        input, select { padding: 8px; border: 1px solid #ccc; border-radius: 4px; width: 100%; max-width: 300px; box-sizing: border-box; margin-bottom: 10px; }
        label { font-weight: bold; display: block; margin-top: 10px; }
        
        .flash-msg { padding: 10px; background-color: #d4edda; color: #155724; border-radius: 4px; margin-bottom: 15px; border: 1px solid #c3e6cb; }
        .stats-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; }
        .stat-box { background: #fff; padding: 20px; border-radius: 8px; text-align: center; box-shadow: 0 2px 4px rgba(0,0,0,0.1); border-left: 5px solid #007bff; }
        .stat-number { font-size: 2em; font-weight: bold; color: #333; }
        .login-box { max-width: 400px; margin: 100px auto; padding: 40px; background: white; border-radius: 8px; box-shadow: 0 4px 8px rgba(0,0,0,0.2); }
    </style>
</head>
<body>
    {% if session.get('user') %}
    <div class="navbar">
        <a href="/" class="brand">🍔 PepoxManager</a>
        <div class="nav-links">
            <a href="/">Dashboard</a>
            <a href="/clientes">Clientes</a>
            <a href="/pedidos">Pedidos</a>
            <a href="/cocina">Cocina</a>
            <a href="/mesas">Mesas</a>
            <a href="/platillos">Menú</a>
            <a href="/inventario">Inventario</a>
            <a href="/logout" style="color: #ff6b6b;">Salir</a>
        </div>
    </div>
    {% endif %}

    <div class="container">
        {% with messages = get_flashed_messages() %}
            {% if messages %}
                {% for message in messages %}
                    <div class="flash-msg">{{ message }}</div>
                {% endfor %}
            {% endif %}
        {% endwith %}
        
        {% block content %}{% endblock %}
    </div>
</body>
</html>
"""

# --- 3. DECORADORES ---
def login_required(role=None):
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            if 'user' not in session:
                return redirect(url_for('login'))
            return f(*args, **kwargs)
        return wrapped
    return decorator

# --- 4. RUTAS DEL SISTEMA ---

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("SELECT * FROM users WHERE username=%s", (username,))
        user = cur.fetchone()
        cur.close(); conn.close()
        
        if user and check_password_hash(user['password_hash'], password):
            session['user'] = user['username']
            return redirect(url_for('index'))
        else:
            flash("Usuario o contraseña incorrectos.")
            
    html = BASE_LAYOUT.replace('{% block content %}{% endblock %}', """
        <div class="login-box">
            <h2 style="text-align:center;">Iniciar Sesión</h2>
            <form method="post">
                <label>Usuario</label>
                <input type="text" name="username" required style="width:100%">
                <label>Contraseña</label>
                <input type="password" name="password" required style="width:100%">
                <br><br>
                <button type="submit" class="btn btn-primary" style="width:100%">Entrar</button>
            </form>
            <p style="text-align:center; margin-top:20px; font-size:0.9em; color:#666;">
                ¿Primera vez en la Nube?<br>
                Ve a <a href="/setup_admin">/setup_admin</a> para configurar todo.
            </p>
        </div>
    """)
    return render_template_string(html)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/')
@login_required()
def index():
    # Dashboard simple
    html = BASE_LAYOUT.replace('{% block content %}{% endblock %}', """
        <h1>Panel de Control</h1>
        <div class="stats-grid">
            <div class="stat-box">
                <div>Ventas Hoy</div>
                <div class="stat-number">$0.00</div> </div>
            <div class="stat-box">
                <div>Pedidos Activos</div>
                <div class="stat-number">0</div>
            </div>
            <div class="stat-box">
                <div>Mesas Ocupadas</div>
                <div class="stat-number">0</div>
            </div>
        </div>
        <br>
        <div class="card">
            <h2>Bienvenido, {{ session['user'] }}</h2>
            <p>Selecciona un módulo en la barra superior para comenzar a operar.</p>
        </div>
    """)
    return render_template_string(html)

# --- CLIENTES ---
@app.route('/clientes', methods=['GET', 'POST'])
@login_required()
def clientes():
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    
    if request.method == 'POST':
        # Agregar cliente
        if 'delete_id' in request.form:
            cur.execute("DELETE FROM Clientes WHERE id_cliente=%s", (request.form['delete_id'],))
            flash("Cliente eliminado.")
        else:
            cur.execute("INSERT INTO Clientes (nombre, telefono, correo, direccion) VALUES (%s,%s,%s,%s)",
                        (request.form['nombre'], request.form['telefono'], request.form['correo'], request.form['direccion']))
            flash("Cliente agregado.")
        conn.commit()
    
    cur.execute("SELECT * FROM Clientes ORDER BY id_cliente DESC")
    clientes = cur.fetchall()
    cur.close(); conn.close()
    
    content = """
    <h1>Gestión de Clientes</h1>
    <div class="card">
        <h3>Nuevo Cliente</h3>
        <form method="post" style="display:flex; gap:10px; flex-wrap:wrap; align-items:flex-end;">
            <div><label>Nombre</label><input type="text" name="nombre" required></div>
            <div><label>Teléfono</label><input type="text" name="telefono"></div>
            <div><label>Correo</label><input type="email" name="correo"></div>
            <div><label>Dirección</label><input type="text" name="direccion"></div>
            <button type="submit" class="btn btn-success" style="margin-bottom:10px;">Agregar</button>
        </form>
    </div>
    
    <div class="card">
        <table>
            <thead>
                <tr>
                    <th>ID</th><th>Nombre</th><th>Teléfono</th><th>Correo</th><th>Acción</th>
                </tr>
            </thead>
            <tbody>
                {% for c in clientes %}
                <tr>
                    <td>{{ c.id_cliente }}</td>
                    <td>{{ c.nombre }}</td>
                    <td>{{ c.telefono }}</td>
                    <td>{{ c.correo }}</td>
                    <td>
                        <form method="post" style="display:inline;">
                            <input type="hidden" name="delete_id" value="{{ c.id_cliente }}">
                            <button type="submit" class="btn btn-danger" onclick="return confirm('¿Borrar?')">X</button>
                        </form>
                    </td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
    """
    return render_template_string(BASE_LAYOUT.replace('{% block content %}{% endblock %}', content), clientes=clientes)

# --- RUTA MÁGICA DE INSTALACIÓN ---
@app.route('/setup_admin')
def setup_admin():
    conn = get_db_connection()
    cur = conn.cursor()
    
    # Crear Tablas Básicas
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            username TEXT UNIQUE,
            password_hash TEXT
        );
        CREATE TABLE IF NOT EXISTS Clientes (
            id_cliente SERIAL PRIMARY KEY,
            nombre VARCHAR(150),
            telefono VARCHAR(50),
            correo VARCHAR(100),
            direccion TEXT,
            activo BOOLEAN DEFAULT TRUE
        );
        -- (Agrega aquí el resto de CREATE TABLES si faltan)
    """)
    
    # Crear Admin
    pwd_hash = generate_password_hash("admin123")
    cur.execute("INSERT INTO users (username, password_hash) VALUES (%s, %s) ON CONFLICT DO NOTHING", ('admin', pwd_hash))
    
    conn.commit()
    cur.close(); conn.close()
    return "<h1>¡Instalación Completa!</h1><p>Tablas creadas y usuario 'admin' (pass: admin123) generado. <a href='/login'>Ir al Login</a></p>"

if __name__ == '__main__':
    app.run(debug=True, port=5000)