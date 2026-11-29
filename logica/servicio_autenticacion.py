from datos.repositorio_usuarios import (
    validar_credenciales,
    listar_usuarios,
    insertar_usuario,
    actualizar_contrasena,
    eliminar_usuario,
)


def obtener_lista_usuarios():
    return listar_usuarios()


def registrar_trabajador(usuario, contrasena, nombre_completo, es_admin):
    if not es_admin:
        raise ValueError("Solo el Admin puede registrar nuevos trabajadores.")
    if not usuario.strip() or not contrasena.strip() or not nombre_completo.strip():
        raise ValueError("Complete el usuario de acceso, contraseña y nombre completo.")
    if len(usuario.strip()) < 3 or " " in usuario.strip():
        raise ValueError("El usuario debe tener al menos 3 caracteres y no llevar espacios.")
    if len(contrasena.strip()) < 4:
        raise ValueError("La contraseña debe tener al menos 4 caracteres.")
    if not all(c.isalpha() or c.isspace() for c in nombre_completo.strip()):
        raise ValueError("El nombre completo solo debe contener letras y espacios.")

    insertar_usuario(usuario, contrasena, nombre_completo)


def cambiar_contrasena_usuario(usuario, nueva_contrasena, es_admin):
    if not es_admin:
        raise ValueError("Solo el Admin puede cambiar contraseñas.")
    if not usuario.strip():
        raise ValueError("Seleccione un usuario.")
    if len(nueva_contrasena.strip()) < 4:
        raise ValueError("La nueva contraseña debe tener al menos 4 caracteres.")
    if not actualizar_contrasena(usuario, nueva_contrasena):
        raise ValueError("No se pudo actualizar la contraseña.")


def quitar_trabajador(usuario, es_admin):
    if not es_admin:
        raise ValueError("Solo el Admin puede eliminar trabajadores.")
    if not eliminar_usuario(usuario):
        raise ValueError("No se pudo eliminar el usuario seleccionado.")


def iniciar_sesion(usuario, contrasena):
    if not usuario.strip() or not contrasena.strip():
        raise ValueError("Seleccione un usuario e ingrese su contraseña.")
    nombre_completo = validar_credenciales(usuario, contrasena)
    if not nombre_completo:
        raise ValueError("Contraseña incorrecta.")
    return nombre_completo