import os
import psycopg2
from flask import Flask, render_template_string, request, redirect, url_for

app = Flask(__name__)

# --- CONFIGURACIÓN INTELIGENTE (CASA vs NUBE) ---
def get_db_connection():
    database_url = os.environ.get('DATABASE_URL')
    
    if database_url:
        # Estamos en Render (Nube)
        conn = psycopg2.connect(database_url, client_encoding='UTF8')
    else:
        # Estamos en tu PC (Local)
        conn = psycopg2.connect(
            host="localhost",
            database="restaurante_db",
            user="postgres",
            password="America12",
            client_encoding='UTF8'
        )
    return conn

# --- RUTA PARA CREAR TABLAS EN LA NUBE (IMPORTANTE) ---
@app.route('/setup_admin')
def setup_admin():
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        # Crear tabla Clientes básica
        cur.execute("""
            CREATE TABLE IF NOT EXISTS Clientes (
                id_cliente SERIAL PRIMARY KEY,
                nombre VARCHAR(150),
                telefono VARCHAR(50),
                correo VARCHAR(100),
                direccion TEXT,
                activo BOOLEAN DEFAULT TRUE
            );
        """)
        
        # Crear tabla Platillos básica
        cur.execute("""
            CREATE TABLE IF NOT EXISTS Platillos (
                id_platillo SERIAL PRIMARY KEY,
                nombre VARCHAR(150),
                precio DECIMAL(10,2),
                activo BOOLEAN DEFAULT TRUE
            );
        """)
        
        conn.commit()
        cur.close()
        conn.close()
        return "<h1>¡Éxito! Tablas creadas.</h1> <a href='/clientes'>Ir a Clientes</a>"
    except Exception as e:
        return f"<h1>Error conectando a la BD:</h1> {str(e)}"

# --- TUS RUTAS ORIGINALES ---

@app.route('/')
def index():
    return """
    <h1>Sistema Restaurante Pepox</h1>
    <ul>
        <li><a href='/clientes'>Ver Clientes</a></li>
        <li><a href='/platillos'>Ver Menú</a></li>
    </ul>
    """

@app.route('/clientes', methods=['GET', 'POST'])
def clientes():
    conn = get_db_connection()
    cur = conn.cursor()

    # Si enviamos el formulario (Agregar)
    if request.method == 'POST':
        if 'delete_id' in request.form:
            # Borrar
            cur.execute("DELETE FROM Clientes WHERE id_cliente = %s", (request.form['delete_id'],))
        else:
            # Agregar
            nombre = request.form['nombre']
            telefono = request.form['telefono']
            correo = request.form['correo']
            cur.execute("INSERT INTO Clientes (nombre, telefono, correo) VALUES (%s, %s, %s)", (nombre, telefono, correo))
        conn.commit()

    cur.execute('SELECT id_cliente, nombre, telefono, correo FROM Clientes;')
    clientes_data = cur.fetchall()
    cur.close()
    conn.close()

    # Tu diseño HTML original simple
    html_table = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Lista de Clientes</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 20px; }
            table { width: 80%; border-collapse: collapse; margin-top: 20px; }
            th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
            th { background-color: #f2f2f2; }
            input { padding: 5px; }
        </style>
    </head>
    <body>
        <h1>Clientes del Restaurante</h1>
        
        <div style="background:#eee; padding:15px; margin-bottom:20px;">
            <h3>Agregar Nuevo:</h3>
            <form method="POST">
                <input type="text" name="nombre" placeholder="Nombre" required>
                <input type="text" name="telefono" placeholder="Teléfono">
                <input type="text" name="correo" placeholder="Correo">
                <button type="submit">Guardar</button>
            </form>
        </div>

        <table>
            <thead>
                <tr>
                    <th>ID</th>
                    <th>Nombre</th>
                    <th>Teléfono</th>
                    <th>Correo</th>
                    <th>Acción</th>
                </tr>
            </thead>
            <tbody>
    """
    for cliente in clientes_data:
        html_table += f"""
        <tr>
            <td>{cliente[0]}</td>
            <td>{cliente[1]}</td>
            <td>{cliente[2]}</td>
            <td>{cliente[3]}</td>
            <td>
                <form method="POST" style="display:inline">
                    <input type="hidden" name="delete_id" value="{cliente[0]}">
                    <button type="submit" style="color:red; cursor:pointer;">Eliminar</button>
                </form>
            </td>
        </tr>
        """

    html_table += """
            </tbody>
        </table>
        <br><a href="/">Volver al Inicio</a>
    </body>
    </html>
    """
    return render_template_string(html_table)

@app.route('/platillos')
def platillos():
    return "<h1>Aquí irían los platillos (En construcción)</h1> <a href='/'>Volver</a>"

if __name__ == '__main__':
    app.run(debug=True, port=5000)