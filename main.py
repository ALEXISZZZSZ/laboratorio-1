from datos.conexion import crear_tablas
from presentacion.ventana_login import VentanaLogin
from presentacion.ventana_principal import VentanaPrincipal


def main():
    crear_tablas()

    login = VentanaLogin()
    login.mainloop()

    if login.usuario_autenticado:
        app = VentanaPrincipal(login.usuario_autenticado)
        app.mainloop()


if __name__ == "__main__":
    main()
