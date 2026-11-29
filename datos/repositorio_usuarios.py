from datos.conexion import obtener_conexion


def listar_usuarios():
    """Devuelve todos los usuarios registrados ordenados por ID."""
    with obtener_conexion() as conexion:
        filas = conexion.execute(
            "SELECT id, usuario, nombre_completo FROM usuarios ORDER BY id ASC"
        ).fetchall()
        return [dict(f) for f in filas]


def insertar_usuario(usuario, contrasena, nombre_completo):
    """Registra un nuevo usuario/vendedor en la base de datos."""
    with obtener_conexion() as conexion:
        existe = conexion.execute(
            "SELECT id FROM usuarios WHERE LOWER(usuario) = LOWER(?)",
            (usuario.strip(),),
        ).fetchone()
        if existe:
            raise ValueError(f"El usuario '{usuario.strip()}' ya existe.")

        conexion.execute(
            "INSERT INTO usuarios (usuario, contrasena, nombre_completo) VALUES (?, ?, ?)",
            (usuario.strip(), contrasena.strip(), nombre_completo.strip().upper()),
        )
        conexion.commit()


def actualizar_contrasena(usuario, nueva_contrasena):
    """Actualiza la contraseña del usuario indicado."""
    with obtener_conexion() as conexion:
        cursor = conexion.execute(
            "UPDATE usuarios SET contrasena = ? WHERE LOWER(usuario) = LOWER(?)",
            (nueva_contrasena.strip(), usuario.strip()),
        )
        conexion.commit()
        return cursor.rowcount > 0


def eliminar_usuario(usuario):
    """Elimina un trabajador (protege al Admin principal)."""
    if usuario.strip().lower() == "admin":
        raise ValueError("No se puede eliminar al usuario Admin principal.")
    with obtener_conexion() as conexion:
        cursor = conexion.execute(
            "DELETE FROM usuarios WHERE LOWER(usuario) = LOWER(?)",
            (usuario.strip(),),
        )
        conexion.commit()
        return cursor.rowcount > 0


def validar_credenciales(usuario, contrasena):
    """Valida usuario y contraseña y devuelve el nombre completo interno para boletas."""
    with obtener_conexion() as conexion:
        fila = conexion.execute(
            "SELECT nombre_completo FROM usuarios WHERE LOWER(usuario) = LOWER(?) AND contrasena = ?",
            (usuario.strip(), contrasena),
        ).fetchone()
        return fila["nombre_completo"] if fila else None