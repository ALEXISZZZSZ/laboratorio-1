import os
import tkinter as tk
from tkinter import ttk, messagebox
from logica.servicio_autenticacion import iniciar_sesion, obtener_lista_usuarios
from logica.modelo_boleta import EMISOR

try:
    from PIL import Image, ImageTk
    TIENE_PIL = True
except ImportError:
    TIENE_PIL = False


class VentanaLogin(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"Acceso - {EMISOR['razon_social']}")
        self.geometry("430x385")
        self.resizable(False, False)
        self.usuario_autenticado = None
        self.logo_img = None
        self._construir()

    def _buscar_archivo_logo(self):
        base = os.path.join(os.path.dirname(__file__), "..")
        for nombre in ("logo.jpg", "logo.jpeg", "logo.png"):
            ruta = os.path.join(base, nombre)
            if os.path.exists(ruta):
                return ruta
        return None

    def _cargar_o_dibujar_logo(self):
        ruta_logo = self._buscar_archivo_logo()
        if ruta_logo:
            try:
                if TIENE_PIL:
                    img_pil = Image.open(ruta_logo).resize((105, 105), Image.Resampling.LANCZOS)
                    self.logo_img = ImageTk.PhotoImage(img_pil)
                else:
                    img = tk.PhotoImage(file=ruta_logo)
                    while img.width() > 110 or img.height() > 110:
                        img = img.subsample(2, 2)
                    self.logo_img = img

                tk.Label(self, image=self.logo_img).pack(pady=(12, 4))
                return
            except Exception:
                pass

        canvas = tk.Canvas(self, width=88, height=88, highlightthickness=0)
        canvas.pack(pady=(12, 4))
        canvas.create_oval(4, 4, 84, 84, fill="#990000", outline="#111111", width=2)
        canvas.create_oval(16, 16, 72, 72, fill="white", outline="#111111", width=1)
        canvas.create_text(44, 44, text="RG", fill="#0b5394", font=("Arial", 18, "bold"))

    def _construir(self):
        self._cargar_o_dibujar_logo()

        tk.Label(self, text=EMISOR["razon_social"],
                 font=("Arial", 13, "bold")).pack(pady=(2, 2))
        tk.Label(self, text=f"RUC: {EMISOR['ruc']} | {EMISOR['direccion']}",
                 font=("Arial", 9)).pack(pady=(0, 10))

        marco = tk.Frame(self)
        marco.pack(pady=4)

        usuarios = obtener_lista_usuarios()
        # Muestra solo 'Admin' (y los usuarios cortos de nuevos vendedores), sin nombres completos
        lista_usuarios = [u["usuario"] for u in usuarios]

        tk.Label(marco, text="Usuario:").grid(row=0, column=0, sticky="e", padx=5, pady=5)
        self.combo_usuario = ttk.Combobox(marco, values=lista_usuarios, state="readonly", width=28)
        if lista_usuarios:
            self.combo_usuario.set(lista_usuarios[0])
        self.combo_usuario.grid(row=0, column=1, pady=5)

        tk.Label(marco, text="Contraseña:").grid(row=1, column=0, sticky="e", padx=5, pady=5)
        self.entrada_contrasena = tk.Entry(marco, width=31, show="*")
        self.entrada_contrasena.grid(row=1, column=1, pady=5)
        self.entrada_contrasena.focus()

        self.mostrar_clave = tk.BooleanVar(value=False)
        tk.Checkbutton(
            marco,
            text="Mostrar contraseña",
            variable=self.mostrar_clave,
            command=self._alternar_contrasena,
            font=("Arial", 8),
        ).grid(row=2, column=1, sticky="w")

        tk.Button(self, text="Ingresar a Caja", bg="#d9ead3", font=("Arial", 9, "bold"),
                  width=20, command=self._ingresar).pack(pady=14)
        self.bind("<Return>", lambda e: self._ingresar())

    def _alternar_contrasena(self):
        self.entrada_contrasena.config(show="" if self.mostrar_clave.get() else "*")

    def _ingresar(self):
        try:
            nombre_vendedor = iniciar_sesion(
                self.combo_usuario.get(),
                self.entrada_contrasena.get(),
            )
            self.usuario_autenticado = nombre_vendedor
            self.destroy()
        except ValueError as error:
            messagebox.showerror("Acceso denegado", str(error))