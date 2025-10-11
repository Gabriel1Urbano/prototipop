import mysql.connector
import hashlib
import datetime
import tkinter as tk
from tkinter import messagebox, simpledialog

# ==========================
# 🔐 Funciones de seguridad
# ==========================

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# ==========================
# 💾 Conexión y base de datos
# ==========================

def get_connection():
    try:
        conexion = mysql.connector.connect(
            host="localhost",
            user="root",
            password="root",
            database="prueba",
            port="3306"
        )
        return conexion
    except mysql.connector.Error as err:
        messagebox.showerror("Error de conexion", f"No se pudo conectar a la base de datos:\n{err}")
        return None

def inicializar_bd():
    try:
        conexion = get_connection()
        if not conexion:
            return

        cursor = conexion.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS Usuario (
                id_usuario INT AUTO_INCREMENT PRIMARY KEY,
                nombre VARCHAR(100),
                correo VARCHAR(100) UNIQUE,
                tipo VARCHAR(50),
                fecha_registro DATE,
                password_hash VARCHAR(255)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS Libro (
                id_libro INT AUTO_INCREMENT PRIMARY KEY,
                titulo VARCHAR(255),
                genero VARCHAR(100),
                disponible BOOLEAN DEFAULT TRUE
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS Prestamo (
                id_prestamo INT AUTO_INCREMENT PRIMARY KEY,
                id_usuario INT,
                id_libro INT,
                fecha_prestamo DATETIME,
                FOREIGN KEY (id_usuario) REFERENCES Usuario(id_usuario),
                FOREIGN KEY (id_libro) REFERENCES Libro(id_libro)
            )
        """)

        conexion.commit()
        cursor.close()
        conexion.close()
    except mysql.connector.Error as err:
        messagebox.showerror("Error al inicializar BD", f"Ocurrio un error:\n{err}")

# ==========================
# 👤 Funciones de usuarios
# ==========================

def registrar_usuario(nombre, correo, tipo, password):
    try:
        conexion = get_connection()
        if not conexion:
            return
        cursor = conexion.cursor()

        query = """
            INSERT INTO Usuario (nombre, correo, tipo, fecha_registro, password_hash)
            VALUES (%s, %s, %s, CURDATE(), %s)
        """
        cursor.execute(query, (nombre, correo, tipo, hash_password(password)))
        conexion.commit()
        cursor.close()
        conexion.close()
        messagebox.showinfo("Exito", "Usuario registrado correctamente.")
    except mysql.connector.Error as err:
        messagebox.showerror("Error", f"Error al registrar usuario:\n{err}")

def login_usuario(correo, password):
    try:
        conexion = get_connection()
        if not conexion:
            return
        cursor = conexion.cursor()
        cursor.execute("SELECT id_usuario, nombre, tipo, password_hash FROM Usuario WHERE correo=%s", (correo,))
        usuario = cursor.fetchone()
        cursor.close()
        conexion.close()

        if usuario and usuario[3] == hash_password(password):
            messagebox.showinfo("Exito", f"Bienvenido {usuario[1]} ({usuario[2]})")
            mostrar_panel_usuario(usuario)
        else:
            messagebox.showerror("Error", "Credenciales incorrectas.")
    except mysql.connector.Error as err:
        messagebox.showerror("Error", f"Ocurrió un problema con la base de datos:\n{err}")

# ==========================
# 📚 Funciones de libros
# ==========================

def registrar_libro(titulo, genero):
    try:
        conexion = get_connection()
        if not conexion:
            return
        cursor = conexion.cursor()
        cursor.execute("INSERT INTO Libro (titulo, genero) VALUES (%s, %s)", (titulo, genero))
        conexion.commit()
        cursor.close()
        conexion.close()
        messagebox.showinfo("Exito", "Libro registrado con éxito.")
    except mysql.connector.Error as err:
        messagebox.showerror("Error", f"Error al registrar libro:\n{err}")

def prestar_libro(id_usuario, id_libro):
    try:
        conexion = get_connection()
        if not conexion:
            return
        cursor = conexion.cursor()
        cursor.execute("""
            INSERT INTO Prestamo (id_usuario, id_libro, fecha_prestamo)
            VALUES (%s, %s, NOW())
        """, (id_usuario, id_libro))
        conexion.commit()
        cursor.close()
        conexion.close()
        messagebox.showinfo("Exito", "Libro prestado correctamente.")
    except mysql.connector.Error as err:
        messagebox.showerror("Error", f"Error al registrar préstamo:\n{err}")

# ==========================
# 📈 Análisis
# ==========================

def analisis_biblioteca(usuario_activo):
    try:
        conexion = get_connection()
        if not conexion:
            return
        cursor = conexion.cursor()
        user_id = usuario_activo[0]

        resultados = " ANALISIS DE BIBLIOTECA\n\n"

        cursor.execute("""
            SELECT l.titulo, COUNT(p.id_libro) AS total
            FROM Prestamo p
            JOIN Libro l ON p.id_libro = l.id_libro
            GROUP BY p.id_libro
            ORDER BY total DESC
            LIMIT 5
        """)
        resultados += " Libros más prestados:\n"
        for titulo, total in cursor.fetchall():
            resultados += f"- {titulo} ({total} prestamos)\n"

        cursor.execute("""
            SELECT HOUR(fecha_prestamo) AS hora, COUNT(*) AS total
            FROM Prestamo
            GROUP BY hora
            ORDER BY total DESC
            LIMIT 1
        """)
        fila = cursor.fetchone()
        if fila:
            resultados += f"\n Hora mas activa: {fila[0]}h con {fila[1]} préstamos\n"

        cursor.execute("""
            SELECT l.genero, COUNT(*) AS total
            FROM Prestamo p
            JOIN Libro l ON p.id_libro = l.id_libro
            WHERE p.id_usuario = %s
            GROUP BY l.genero
            ORDER BY total DESC
            LIMIT 1
        """, (user_id,))
        preferencia = cursor.fetchone()

        if preferencia:
            genero_preferido = preferencia[0]
            resultados += f"\n🎯 Tu genero preferido: {genero_preferido}\n"
            cursor.execute("SELECT titulo FROM Libro WHERE genero = %s LIMIT 3", (genero_preferido,))
            for titulo, in cursor.fetchall():
                resultados += f"- {titulo}\n"
        else:
            resultados += "\nEste usuario aún no tiene prestamos registrados."

        cursor.close()
        conexion.close()
        messagebox.showinfo("Analisis de Biblioteca", resultados)
    except mysql.connector.Error as err:
        messagebox.showerror("Error", f"Ocurrio un error en el analisis:\n{err}")

# ==========================
# 🧭 Interfaz Gráfica
# ==========================

def mostrar_panel_usuario(usuario):
    panel = tk.Toplevel(root)
    panel.title("Panel de Usuario")

    tk.Label(panel, text=f"Bienvenido {usuario[1]}", font=("Arial", 14)).pack(pady=10)
    tk.Button(panel, text=" Ver análisis de biblioteca", command=lambda: analisis_biblioteca(usuario)).pack(pady=5)
    tk.Button(panel, text=" Prestar libro", command=lambda: ventana_prestar_libro(usuario[0])).pack(pady=5)

def ventana_registrar_usuario():
    def enviar():
        registrar_usuario(entry_nombre.get(), entry_correo.get(), entry_tipo.get(), entry_password.get())

    ventana = tk.Toplevel(root)
    ventana.title("Registrar Usuario")

    tk.Label(ventana, text="Nombre:").pack()
    entry_nombre = tk.Entry(ventana)
    entry_nombre.pack()

    tk.Label(ventana, text="Correo:").pack()
    entry_correo = tk.Entry(ventana)
    entry_correo.pack()

    tk.Label(ventana, text="Tipo:").pack()
    entry_tipo = tk.Entry(ventana)
    entry_tipo.pack()

    tk.Label(ventana, text="Contraseña:").pack()
    entry_password = tk.Entry(ventana, show="*")
    entry_password.pack()

    tk.Button(ventana, text="Registrar", command=enviar).pack(pady=5)

def ventana_login():
    def enviar():
        login_usuario(entry_correo.get(), entry_password.get())

    ventana = tk.Toplevel(root)
    ventana.title("Iniciar Sesion")

    tk.Label(ventana, text="Correo:").pack()
    entry_correo = tk.Entry(ventana)
    entry_correo.pack()

    tk.Label(ventana, text="Contraseña:").pack()
    entry_password = tk.Entry(ventana, show="*")
    entry_password.pack()

    tk.Button(ventana, text="Iniciar sesion", command=enviar).pack(pady=5)

def ventana_registrar_libro():
    def enviar():
        registrar_libro(entry_titulo.get(), entry_genero.get())

    ventana = tk.Toplevel(root)
    ventana.title("Registrar Libro")

    tk.Label(ventana, text="Titulo del libro:").pack()
    entry_titulo = tk.Entry(ventana)
    entry_titulo.pack()

    tk.Label(ventana, text="Genero:").pack()
    entry_genero = tk.Entry(ventana)
    entry_genero.pack()

    tk.Button(ventana, text="Registrar", command=enviar).pack(pady=5)

def ventana_prestar_libro(id_usuario):
    id_libro = simpledialog.askinteger("Prestar libro", "Ingrese ID del libro:")
    if id_libro:
        prestar_libro(id_usuario, id_libro)

# ==========================
# 🚀 Programa principal
# ==========================

inicializar_bd()
root = tk.Tk()
root.title(" Sistema de Biblioteca (MySQL)")

tk.Label(root, text="Bienvenido al Sistema de Biblioteca", font=("Arial", 16)).pack(pady=10)

tk.Button(root, text="Registrar Usuario", width=25, command=ventana_registrar_usuario).pack(pady=5)
tk.Button(root, text="Iniciar Sesión", width=25, command=ventana_login).pack(pady=5)
tk.Button(root, text="Registrar Libro", width=25, command=ventana_registrar_libro).pack(pady=5)

root.mainloop()


