import sqlite3
import os
from logica.modelo_boleta import PRODUCTOS_INICIALES

RUTA_BD = os.path.join(os.path.dirname(__file__), "..", "gamaliel_caja.db")


def obtener_conexion():
    """Devuelve una conexión a la base de datos SQLite."""
    conexion = sqlite3.connect(RUTA_BD)
    conexion.row_factory = sqlite3.Row
    conexion.execute("PRAGMA foreign_keys = ON")
    return conexion


def crear_tablas():
    """Crea las tablas e inserta únicamente al usuario Admin y los productos iniciales."""
    with obtener_conexion() as conexion:
        cursor = conexion.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario TEXT NOT NULL UNIQUE,
                contrasena TEXT NOT NULL,
                nombre_completo TEXT NOT NULL
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS productos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL UNIQUE,
                categoria TEXT NOT NULL,
                precio REAL NOT NULL,
                stock INTEGER NOT NULL DEFAULT 0
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS boletas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tipo_comprobante TEXT NOT NULL,
                serie_numero TEXT NOT NULL UNIQUE,
                fecha_emision TEXT NOT NULL,
                cliente_nombres TEXT NOT NULL,
                cliente_apellidos TEXT NOT NULL,
                cliente_dni TEXT NOT NULL,
                cliente_ruc TEXT NOT NULL,
                direccion_fiscal TEXT NOT NULL DEFAULT '-',
                nombre_comercial TEXT NOT NULL DEFAULT '-',
                correo TEXT NOT NULL DEFAULT '-',
                telefono TEXT NOT NULL DEFAULT '-',
                vendedor TEXT NOT NULL,
                descripcion TEXT NOT NULL,
                cantidad INTEGER NOT NULL,
                precio_unitario REAL NOT NULL,
                subtotal REAL NOT NULL,
                igv REAL NOT NULL,
                total REAL NOT NULL,
                medio_pago TEXT NOT NULL,
                estado TEXT NOT NULL DEFAULT 'Emitida'
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS detalle_boletas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                boleta_id INTEGER NOT NULL,
                descripcion TEXT NOT NULL,
                cantidad INTEGER NOT NULL,
                precio_unitario REAL NOT NULL,
                importe REAL NOT NULL,
                FOREIGN KEY (boleta_id) REFERENCES boletas(id) ON DELETE CASCADE
            )
        """)

        for nombre, categoria, precio, stock in PRODUCTOS_INICIALES:
            cursor.execute(
                "INSERT OR IGNORE INTO productos (nombre, categoria, precio, stock) VALUES (?, ?, ?, ?)",
                (nombre, categoria, precio, stock),
            )

        # Limpiar usuarios de prueba y normalizar el usuario principal como 'Admin'
        cursor.execute("DELETE FROM usuarios WHERE LOWER(usuario) = 'mcueva'")
        cursor.execute("UPDATE usuarios SET usuario = 'Admin' WHERE LOWER(usuario) = 'admin'")
        cursor.execute(
            "INSERT OR IGNORE INTO usuarios (usuario, contrasena, nombre_completo) VALUES (?, ?, ?)",
            ("Admin", "admin123", "FERNANDA CUEVA TAFUR"),
        )
        conexion.commit()