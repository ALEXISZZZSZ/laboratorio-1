import os
import random
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
from datetime import datetime

from logica import servicio_boletas as servicio
from logica.servicio_autenticacion import (
    obtener_lista_usuarios,
    registrar_trabajador,
    cambiar_contrasena_usuario,
    quitar_trabajador,
)
from logica.modelo_boleta import EMISOR, MEDIOS_PAGO

try:
    from PIL import Image, ImageTk
    TIENE_PIL = True
except ImportError:
    TIENE_PIL = False

CATEGORIAS_PRODUCTOS = [
    "Embutidos y carnes procesadas",
    "Conservas de pescado",
    "Conservas de frutas y verduras",
    "Abarrotes procesados",
    "Snacks y productos de piqueo",
    "Salsas y condimentos procesados",
    "Postres instantáneos",
]


class VentanaPrincipal(tk.Tk):
    def __init__(self, vendedor_activo):
        super().__init__()
        self.vendedor_activo = vendedor_activo
        self.es_admin = (
            vendedor_activo.strip().upper() == "FERNANDA CUEVA TAFUR"
            or vendedor_activo.strip().lower() == "admin"
        )
        rol_txt = "Admin" if self.es_admin else "Vendedor"
        self.title(f"{EMISOR['razon_social']} (RUC: {EMISOR['ruc']}) - {vendedor_activo} [{rol_txt}]")
        self.geometry("1260x620")
        self._construir()

    def _construir(self):
        marco_superior = tk.Frame(self)
        marco_superior.pack(fill="x", padx=10, pady=8)

        tk.Button(marco_superior, text="+ Nueva Venta",
                  bg="#d9ead3", font=("Arial", 9, "bold"),
                  command=self._abrir_emision).pack(side="left", padx=4)
        tk.Button(marco_superior, text="Inventario / Stock",
                  bg="#fff2cc", font=("Arial", 9, "bold"),
                  command=self._abrir_inventario).pack(side="left", padx=4)
        tk.Button(marco_superior, text="Cierres de Caja",
                  bg="#cfe2f3", font=("Arial", 9, "bold"),
                  command=self._abrir_cierre_caja).pack(side="left", padx=4)

        if self.es_admin:
            tk.Button(marco_superior, text="Gestionar Usuarios",
                      bg="#ead1dc", font=("Arial", 9, "bold"),
                      command=self._abrir_usuarios).pack(side="left", padx=4)
            tk.Button(marco_superior, text="Cambiar Contraseña",
                      bg="#d0e0e3", font=("Arial", 9, "bold"),
                      command=self._cambiar_clave_admin).pack(side="left", padx=4)

        tk.Button(marco_superior, text="Ver Ticket",
                  command=self._ver_comprobante).pack(side="left", padx=4)
        tk.Button(marco_superior, text="Anular Comprobante",
                  command=self._anular).pack(side="left", padx=4)
        tk.Button(marco_superior, text="Refrescar",
                  command=self._refrescar).pack(side="left", padx=4)
        tk.Button(marco_superior, text="Salir",
                  command=self.destroy).pack(side="right", padx=4)

        marco_busqueda = tk.Frame(self)
        marco_busqueda.pack(fill="x", padx=10, pady=4)
        tk.Label(marco_busqueda, text="Buscar N° Documento (ej. B001-000001 o F001-000001):").pack(side="left", padx=5)
        self.entrada_busqueda = tk.Entry(marco_busqueda, width=22)
        self.entrada_busqueda.pack(side="left")
        tk.Button(marco_busqueda, text="Buscar",
                  command=self._buscar).pack(side="left", padx=5)
        tk.Button(marco_busqueda, text="Mostrar Todos",
                  command=self._refrescar).pack(side="left")

        columnas = ("tipo", "serie_numero", "fecha", "dni", "ruc", "cliente",
                    "vendedor", "descripcion", "cant", "subtotal", "igv", "total", "pago", "estado")
        self.tabla = ttk.Treeview(self, columns=columnas, show="headings")

        encabezados = {
            "tipo": ("Tipo", 115),
            "serie_numero": ("N° Doc.", 95),
            "fecha": ("Fecha Emisión", 110),
            "dni": ("DNI", 70),
            "ruc": ("RUC Mayorista", 90),
            "cliente": ("Cliente / Razón Social", 165),
            "vendedor": ("Vendedor", 140),
            "descripcion": ("Productos", 160),
            "cant": ("Cant.", 45),
            "subtotal": ("Op. Grav.", 75),
            "igv": ("IGV", 65),
            "total": ("Total (S/)", 75),
            "pago": ("Pago", 75),
            "estado": ("Estado", 65),
        }

        for col, (texto, ancho) in encabezados.items():
            self.tabla.heading(col, text=texto)
            self.tabla.column(col, width=ancho, anchor="center" if col in ("serie_numero", "dni", "ruc", "cant", "pago", "estado") else "w")

        self.tabla.pack(fill="both", expand=True, padx=10, pady=10)
        self._refrescar()

    def _insertar_fila(self, b):
        cliente_completo = f"{b['cliente_nombres']} {b['cliente_apellidos']}".strip()
        self.tabla.insert("", "end", values=(
            b["tipo_comprobante"],
            b["serie_numero"],
            b["fecha_emision"],
            b["cliente_dni"],
            b["cliente_ruc"],
            cliente_completo,
            b["vendedor"],
            b["descripcion"],
            b["cantidad"],
            f"S/ {b['subtotal']:.2f}",
            f"S/ {b['igv']:.2f}",
            f"S/ {b['total']:.2f}",
            b["medio_pago"],
            b["estado"],
        ))

    def _refrescar(self):
        for item in self.tabla.get_children():
            self.tabla.delete(item)
        for boleta in servicio.listar_boletas():
            self._insertar_fila(boleta)

    def _buscar(self):
        try:
            boleta = servicio.buscar_boleta(self.entrada_busqueda.get())
        except ValueError as error:
            messagebox.showerror("Error", str(error))
            return
        if not boleta:
            messagebox.showinfo("Sin resultados", "No se encontró el documento indicado.")
            return
        for item in self.tabla.get_children():
            self.tabla.delete(item)
        self._insertar_fila(boleta)

    def _abrir_emision(self):
        FormularioBoleta(self, self.vendedor_activo, self._on_boleta_emitida)

    def _on_boleta_emitida(self, boleta):
        self._refrescar()
        VistaPreviaBoleta(self, boleta)

    def _abrir_inventario(self):
        VentanaInventario(self, self.es_admin)

    def _abrir_usuarios(self):
        VentanaUsuarios(self, self.es_admin)

    def _cambiar_clave_admin(self):
        nueva = simpledialog.askstring(
            "Cambiar Contraseña de Admin",
            "Ingrese la nueva contraseña para Admin (mínimo 4 caracteres):",
            show="*",
            parent=self,
        )
        if nueva is None:
            return
        try:
            cambiar_contrasena_usuario("Admin", nueva, self.es_admin)
            messagebox.showinfo("Listo", "La contraseña de Admin fue actualizada correctamente.")
        except ValueError as error:
            messagebox.showerror("Error", str(error))

    def _ver_comprobante(self):
        seleccion = self.tabla.selection()
        if not seleccion:
            messagebox.showwarning("Atención", "Seleccione un comprobante de la tabla.")
            return
        serie_num = self.tabla.item(seleccion[0], "values")[1]
        boleta = servicio.buscar_boleta(serie_num)
        if boleta:
            VistaPreviaBoleta(self, boleta)

    def _anular(self):
        seleccion = self.tabla.selection()
        if not seleccion:
            messagebox.showwarning("Atención", "Seleccione un comprobante para anular.")
            return
        serie_num = self.tabla.item(seleccion[0], "values")[1]
        if messagebox.askyesno("Confirmar", f"¿Desea anular el comprobante {serie_num}?\n(El stock de los productos será devuelto)"):
            try:
                servicio.anular_boleta(serie_num)
                messagebox.showinfo("Anulado", f"El comprobante {serie_num} fue anulado y el stock repuesto.")
                self._refrescar()
            except ValueError as error:
                messagebox.showerror("Error", str(error))

    def _abrir_cierre_caja(self):
        VentanaCierreCaja(self)


class FormularioBoleta(tk.Toplevel):
    def __init__(self, padre, vendedor_default, callback):
        super().__init__(padre)
        self.vendedor_default = vendedor_default
        self.callback = callback
        self.title(f"Emitir Comprobante - {EMISOR['razon_social']}")
        self.geometry("675x705")
        self.resizable(False, False)
        self.tipo_venta = tk.StringVar(value="MENOR")
        self.campos = {}
        self.items_agregados = []
        self.total_actual = 0.0

        self.catalogo_bd = {p["nombre"]: p for p in servicio.listar_productos()}

        self._vcmd_cant = (self.register(self._validar_cantidad_tecla), "%P")
        self._construir()

    def _validar_cantidad_tecla(self, nuevo_texto):
        if nuevo_texto == "":
            return True
        return nuevo_texto.isdigit() and len(nuevo_texto) <= 3 and int(nuevo_texto) <= 999

    def _crear_var_controlada(self, clave):
        var = tk.StringVar()

        def al_escribir(*_):
            texto = var.get()
            filtrado = texto

            if clave == "cliente_ruc":
                filtrado = "".join(c for c in texto if c.isdigit())[:11]
                if len(filtrado) >= 1 and filtrado[0] not in ("1", "2"):
                    filtrado = ""
                elif len(filtrado) >= 2 and filtrado[:2] not in ("10", "20"):
                    filtrado = filtrado[0]

            elif clave == "cliente_dni":
                filtrado = "".join(c for c in texto if c.isdigit())[:8]

            elif clave == "telefono":
                filtrado = "".join(c for c in texto if c.isdigit())[:9]
                if len(filtrado) >= 1 and filtrado[0] != "9":
                    filtrado = ""

            elif clave in ("razon_social", "nombre_completo"):
                filtrado = "".join(c for c in texto if c.isalpha() or c.isspace())[:40]

            else:
                filtrado = texto[:40]

            if filtrado != texto:
                var.set(filtrado)

        var.trace_add("write", al_escribir)
        return var

    def _construir(self):
        marco_tipo = tk.LabelFrame(self, text="Tipo de Venta", font=("Arial", 9, "bold"), padx=10, pady=5)
        marco_tipo.pack(fill="x", padx=12, pady=(8, 4))

        tk.Radiobutton(
            marco_tipo,
            text="Venta por Menor (Boleta)",
            variable=self.tipo_venta,
            value="MENOR",
            font=("Arial", 9, "bold"),
            command=self._actualizar_campos_cliente,
        ).pack(side="left", padx=40)

        tk.Radiobutton(
            marco_tipo,
            text="Venta por Mayor (Factura)",
            variable=self.tipo_venta,
            value="MAYOR",
            font=("Arial", 9, "bold"),
            command=self._actualizar_campos_cliente,
        ).pack(side="right", padx=40)

        self.marco_cliente = tk.LabelFrame(self, text="Datos del Cliente", font=("Arial", 9, "bold"), padx=10, pady=5)
        self.marco_cliente.pack(fill="x", padx=12, pady=4)
        self._actualizar_campos_cliente()

        marco_general = tk.LabelFrame(self, text="Datos de Caja", font=("Arial", 9, "bold"), padx=10, pady=5)
        marco_general.pack(fill="x", padx=12, pady=4)

        tk.Label(marco_general, text="Vendedor:").grid(row=0, column=0, sticky="e", padx=5, pady=4)
        lista_vendedores = list(dict.fromkeys([self.vendedor_default, "DESPACHO MAYORISTA"]))
        combo_vendedor = ttk.Combobox(marco_general, values=lista_vendedores, state="readonly", width=26)
        combo_vendedor.set(self.vendedor_default)
        combo_vendedor.grid(row=0, column=1, padx=5, pady=4)
        self.campos["vendedor"] = combo_vendedor

        tk.Label(marco_general, text="Pago:").grid(row=0, column=2, sticky="e", padx=5, pady=4)
        self.combo_pago = ttk.Combobox(marco_general, values=MEDIOS_PAGO, state="readonly", width=11)
        self.combo_pago.set(MEDIOS_PAGO[0])
        self.combo_pago.grid(row=0, column=3, padx=5, pady=4)
        self.combo_pago.bind("<<ComboboxSelected>>", self._al_cambiar_pago)
        self.campos["medio_pago"] = self.combo_pago

        self.btn_qr_yape = tk.Button(
            marco_general,
            text="Ver QR Yape",
            bg="#e1bee7",
            fg="#4a148c",
            font=("Arial", 8, "bold"),
            command=self._mostrar_qr_yape,
        )
        self.btn_qr_yape.grid(row=0, column=4, padx=5, pady=4)

        marco_productos = tk.LabelFrame(self, text="Agregar Productos (Embutidos / Abarrotes)",
                                        font=("Arial", 9, "bold"), padx=10, pady=6)
        marco_productos.pack(fill="both", expand=True, padx=12, pady=4)

        fila_ingreso = tk.Frame(marco_productos)
        fila_ingreso.pack(fill="x", pady=(0, 6))

        tk.Label(fila_ingreso, text="Producto:").grid(row=0, column=0, sticky="w", padx=3)
        self.combo_producto = ttk.Combobox(
            fila_ingreso, values=list(self.catalogo_bd.keys()), state="readonly", width=29
        )
        self.combo_producto.grid(row=1, column=0, padx=3)
        self.combo_producto.bind("<<ComboboxSelected>>", self._al_seleccionar_producto)

        tk.Label(fila_ingreso, text="Stock:").grid(row=0, column=1, sticky="w", padx=3)
        self.lbl_stock_disp = tk.Label(fila_ingreso, text="-", width=6, font=("Arial", 9, "bold"), fg="#0b5394")
        self.lbl_stock_disp.grid(row=1, column=1, padx=3)

        tk.Label(fila_ingreso, text="Cant. (1-999):").grid(row=0, column=2, sticky="w", padx=3)
        self.entrada_cant = tk.Entry(fila_ingreso, width=8, validate="key", validatecommand=self._vcmd_cant)
        self.entrada_cant.grid(row=1, column=2, padx=3)

        tk.Label(fila_ingreso, text="P. Unit. (S/):").grid(row=0, column=3, sticky="w", padx=3)
        self.entrada_precio = tk.Entry(fila_ingreso, width=9, state="readonly")
        self.entrada_precio.grid(row=1, column=3, padx=3)

        tk.Button(fila_ingreso, text="+ Agregar", bg="#cfe2f3", font=("Arial", 9, "bold"),
                  width=10, command=self._agregar_producto).grid(row=1, column=4, padx=5)

        cols_items = ("producto", "cant", "p_unit", "importe")
        self.tabla_items = ttk.Treeview(marco_productos, columns=cols_items, show="headings", height=6)
        self.tabla_items.heading("producto", text="Producto")
        self.tabla_items.heading("cant", text="Cant.")
        self.tabla_items.heading("p_unit", text="P. Unit. (S/)")
        self.tabla_items.heading("importe", text="Importe (S/)")

        self.tabla_items.column("producto", width=300, anchor="w")
        self.tabla_items.column("cant", width=65, anchor="center")
        self.tabla_items.column("p_unit", width=105, anchor="e")
        self.tabla_items.column("importe", width=110, anchor="e")
        self.tabla_items.pack(fill="both", expand=True, pady=4)

        barra_inferior_items = tk.Frame(marco_productos)
        barra_inferior_items.pack(fill="x", pady=(2, 0))

        tk.Button(barra_inferior_items, text="Quitar seleccionado",
                  command=self._quitar_producto).pack(side="left")

        self.etiqueta_total = tk.Label(
            barra_inferior_items,
            text="TOTAL A PAGAR: S/ 0.00",
            font=("Arial", 10, "bold"),
            fg="#1b5e20",
        )
        self.etiqueta_total.pack(side="right", padx=5)

        tk.Button(self, text="Emitir Comprobante", bg="#d9ead3", font=("Arial", 10, "bold"),
                  width=26, command=self._guardar).pack(pady=10)

    def _al_cambiar_pago(self, _evento=None):
        if self.combo_pago.get() == "YAPE":
            self.btn_qr_yape.config(state="normal")
        else:
            self.btn_qr_yape.config(state="disabled")

    def _mostrar_qr_yape(self):
        VentanaQRYape(self, self.total_actual)

    def _al_seleccionar_producto(self, _evento=None):
        nombre = self.combo_producto.get()
        prod = self.catalogo_bd.get(nombre)
        if prod:
            ya_en_lista = sum(
                it["cantidad"] for it in self.items_agregados if it["descripcion"] == nombre
            )
            disponible = prod["stock"] - ya_en_lista
            self.lbl_stock_disp.config(
                text=str(disponible),
                fg="#cc0000" if disponible <= 5 else "#0b5394",
            )
            self.entrada_precio.config(state="normal")
            self.entrada_precio.delete(0, tk.END)
            self.entrada_precio.insert(0, f"{prod['precio']:.2f}")
            self.entrada_precio.config(state="readonly")

            self.entrada_cant.delete(0, tk.END)
            self.entrada_cant.insert(0, "1")
            self.entrada_cant.focus()

    def _actualizar_campos_cliente(self):
        for widget in self.marco_cliente.winfo_children():
            widget.destroy()

        for clave in ("razon_social", "cliente_ruc", "direccion_fiscal", "nombre_comercial",
                      "nombre_completo", "cliente_dni", "correo", "telefono"):
            self.campos.pop(clave, None)

        if self.tipo_venta.get() == "MAYOR":
            etiquetas = [
                ("razon_social", "Razón social o nombre del negocio *"),
                ("cliente_ruc", "RUC (11 dígitos, inicia con 10 o 20) *"),
                ("direccion_fiscal", "Dirección fiscal *"),
                ("nombre_comercial", "Nombre comercial (si corresponde)"),
            ]
        else:
            etiquetas = [
                ("nombre_completo", "Nombre completo (opcional)"),
                ("cliente_dni", "DNI (8 dígitos - opcional)"),
                ("correo", "Correo electrónico (opcional)"),
                ("telefono", "Teléfono (9 dígitos, inicia con 9 - opcional)"),
            ]

        for fila, (clave, etiqueta) in enumerate(etiquetas):
            tk.Label(self.marco_cliente, text=etiqueta + ":").grid(
                row=fila, column=0, sticky="e", padx=8, pady=3)

            var_controlada = self._crear_var_controlada(clave)
            entrada = tk.Entry(self.marco_cliente, width=38, textvariable=var_controlada)
            entrada.grid(row=fila, column=1, padx=8, pady=3)
            self.campos[clave] = entrada

    def _agregar_producto(self):
        try:
            item = servicio.validar_item_producto(
                self.combo_producto.get(),
                self.entrada_cant.get(),
                self.entrada_precio.get(),
                self.items_agregados,
            )
        except ValueError as error:
            messagebox.showerror("Dato inválido", str(error))
            return

        self.items_agregados.append(item)
        self._refrescar_tabla_items()

        self.combo_producto.set("")
        self.lbl_stock_disp.config(text="-", fg="#0b5394")
        self.entrada_cant.delete(0, tk.END)
        self.entrada_precio.config(state="normal")
        self.entrada_precio.delete(0, tk.END)
        self.entrada_precio.config(state="readonly")
        self.combo_producto.focus()

    def _quitar_producto(self):
        seleccion = self.tabla_items.selection()
        if not seleccion:
            messagebox.showwarning("Atención", "Seleccione un producto de la lista para quitarlo.")
            return
        indice = self.tabla_items.index(seleccion[0])
        self.items_agregados.pop(indice)
        self._refrescar_tabla_items()
        self._al_seleccionar_producto()

    def _refrescar_tabla_items(self):
        for fila in self.tabla_items.get_children():
            self.tabla_items.delete(fila)

        total = 0.0
        for item in self.items_agregados:
            total += item["importe"]
            self.tabla_items.insert("", "end", values=(
                item["descripcion"],
                item["cantidad"],
                f"{item['precio_unitario']:.2f}",
                f"{item['importe']:.2f}",
            ))

        self.total_actual = round(total, 2)
        self.etiqueta_total.config(text=f"TOTAL A PAGAR: S/ {self.total_actual:.2f}")

    def _guardar(self):
        datos = {clave: widget.get() for clave, widget in self.campos.items()}
        datos["tipo_venta"] = self.tipo_venta.get()
        datos["items"] = self.items_agregados
        try:
            boleta_creada = servicio.emitir_boleta(datos)
            self.destroy()
            self.callback(boleta_creada)
        except ValueError as error:
            messagebox.showerror("Error de validación", str(error))


class VentanaQRYape(tk.Toplevel):
    """Muestra la imagen oficial del QR de Yape junto al monto a cobrar."""
    def __init__(self, padre, monto):
        super().__init__(padre)
        self.title("Pago con YAPE - Representaciones Gamaliel")
        self.geometry("350x475")
        self.resizable(False, False)
        self.configure(bg="#742384")
        self.qr_img = None

        tk.Label(self, text="PAGA CON YAPE", bg="#742384", fg="white",
                 font=("Arial", 13, "bold")).pack(pady=(12, 2))
        tk.Label(self, text=EMISOR["razon_social"], bg="#742384", fg="#f3e5f5",
                 font=("Arial", 9, "bold")).pack(pady=(0, 6))

        ruta_qr = self._buscar_archivo_qr()
        if ruta_qr:
            try:
                if TIENE_PIL:
                    img_pil = Image.open(ruta_qr).resize((245, 315), Image.Resampling.LANCZOS)
                    self.qr_img = ImageTk.PhotoImage(img_pil)
                else:
                    img = tk.PhotoImage(file=ruta_qr)
                    while img.width() > 260 or img.height() > 330:
                        img = img.subsample(2, 2)
                    self.qr_img = img

                tk.Label(self, image=self.qr_img, bg="#742384").pack(pady=4)
            except Exception:
                self._dibujar_qr_respaldo()
        else:
            self._dibujar_qr_respaldo()

        tk.Label(self, text=f"MONTO A COBRAR: S/ {monto:.2f}", bg="#742384", fg="#00e676",
                 font=("Arial", 13, "bold")).pack(pady=(8, 4))

        tk.Button(self, text="Listo / Cerrar", width=16, command=self.destroy).pack(pady=(2, 10))

    def _buscar_archivo_qr(self):
        base = os.path.join(os.path.dirname(__file__), "..")
        for nombre in ("qr_yape.jpg", "qr_yape.jpeg", "qr_yape.png"):
            ruta = os.path.join(base, nombre)
            if os.path.exists(ruta):
                return ruta
        return None

    def _dibujar_qr_respaldo(self):
        marco_blanco = tk.Frame(self, bg="white", padx=12, pady=12)
        marco_blanco.pack(padx=20, pady=6)
        tam = 190
        canvas = tk.Canvas(marco_blanco, width=tam, height=tam, bg="white", highlightthickness=0)
        canvas.pack()
        celda = 10
        filas = tam // celda
        rng = random.Random(20604307571)
        for r in range(filas):
            for c in range(filas):
                en_esquina = (
                    (r < 5 and c < 5)
                    or (r < 5 and c >= filas - 5)
                    or (r >= filas - 5 and c < 5)
                )
                if en_esquina or rng.random() > 0.52:
                    x0, y0 = c * celda, r * celda
                    canvas.create_rectangle(x0, y0, x0 + celda, y0 + celda, fill="#742384", outline="")
        tk.Label(self, text="Alois Jeshua Alcantara Huaripata", bg="#742384", fg="white",
                 font=("Arial", 9, "bold")).pack(pady=2)


class VentanaUsuarios(tk.Toplevel):
    """Permite al Admin agregar vendedores, cambiar contraseñas y eliminar cuentas."""
    def __init__(self, padre, es_admin):
        super().__init__(padre)
        self.es_admin = es_admin
        self.title(f"Gestión de Usuarios y Contraseñas - {EMISOR['razon_social']}")
        self.geometry("600x430")
        self.resizable(False, False)
        self._construir()

    def _construir(self):
        marco_form = tk.LabelFrame(self, text="Agregar Nuevo Vendedor",
                                   font=("Arial", 9, "bold"), padx=10, pady=8)
        marco_form.pack(fill="x", padx=12, pady=(10, 6))

        tk.Label(marco_form, text="Nombre para Boleta:").grid(row=0, column=0, sticky="e", padx=5, pady=4)
        self.ent_nombre = tk.Entry(marco_form, width=34)
        self.ent_nombre.grid(row=0, column=1, columnspan=3, sticky="w", padx=5, pady=4)

        tk.Label(marco_form, text="Usuario Login:").grid(row=1, column=0, sticky="e", padx=5, pady=4)
        self.ent_usuario = tk.Entry(marco_form, width=16)
        self.ent_usuario.grid(row=1, column=1, sticky="w", padx=5, pady=4)

        tk.Label(marco_form, text="Contraseña:").grid(row=1, column=2, sticky="e", padx=5, pady=4)
        self.ent_clave = tk.Entry(marco_form, width=16)
        self.ent_clave.grid(row=1, column=3, sticky="w", padx=5, pady=4)

        tk.Button(
            marco_form,
            text="+ Agregar Vendedor",
            bg="#d9ead3",
            font=("Arial", 9, "bold"),
            width=20,
            command=self._agregar,
        ).grid(row=2, column=0, columnspan=4, pady=8)

        cols = ("id", "usuario", "nombre")
        self.tabla = ttk.Treeview(self, columns=cols, show="headings", height=8)
        self.tabla.heading("id", text="ID")
        self.tabla.heading("usuario", text="Usuario Login")
        self.tabla.heading("nombre", text="Nombre en Comprobante")

        self.tabla.column("id", width=45, anchor="center")
        self.tabla.column("usuario", width=135, anchor="w")
        self.tabla.column("nombre", width=375, anchor="w")
        self.tabla.pack(fill="both", expand=True, padx=12, pady=4)

        barra_inf = tk.Frame(self)
        barra_inf.pack(fill="x", padx=12, pady=(4, 10))

        tk.Button(
            barra_inf,
            text="Cambiar Contraseña",
            bg="#cfe2f3",
            font=("Arial", 9, "bold"),
            command=self._cambiar_clave,
        ).pack(side="left", padx=(0, 6))

        tk.Button(
            barra_inf,
            text="Eliminar Seleccionado",
            bg="#f4cccc",
            command=self._eliminar,
        ).pack(side="left")

        tk.Button(barra_inf, text="Cerrar", width=14,
                  command=self.destroy).pack(side="right")

        self._refrescar()

    def _refrescar(self):
        for item in self.tabla.get_children():
            self.tabla.delete(item)
        for u in obtener_lista_usuarios():
            self.tabla.insert("", "end", values=(u["id"], u["usuario"], u["nombre_completo"]))

    def _agregar(self):
        try:
            registrar_trabajador(
                self.ent_usuario.get(),
                self.ent_clave.get(),
                self.ent_nombre.get(),
                self.es_admin,
            )
            messagebox.showinfo("Registrado", "Vendedor añadido. Ya puede ingresar desde el Login.")
            self.ent_nombre.delete(0, tk.END)
            self.ent_usuario.delete(0, tk.END)
            self.ent_clave.delete(0, tk.END)
            self._refrescar()
        except ValueError as error:
            messagebox.showerror("Error", str(error))

    def _cambiar_clave(self):
        sel = self.tabla.selection()
        if not sel:
            messagebox.showwarning("Atención", "Seleccione un usuario de la tabla para cambiar su contraseña.")
            return
        usuario = self.tabla.item(sel[0], "values")[1]

        nueva_clave = simpledialog.askstring(
            "Cambiar Contraseña",
            f"Ingrese la nueva contraseña para '{usuario}' (mínimo 4 caracteres):",
            show="*",
            parent=self,
        )
        if nueva_clave is None:
            return
        try:
            cambiar_contrasena_usuario(usuario, nueva_clave, self.es_admin)
            messagebox.showinfo("Actualizada", f"Contraseña actualizada correctamente para '{usuario}'.")
        except ValueError as error:
            messagebox.showerror("Error", str(error))

    def _eliminar(self):
        sel = self.tabla.selection()
        if not sel:
            messagebox.showwarning("Atención", "Seleccione un usuario de la tabla.")
            return
        usuario = self.tabla.item(sel[0], "values")[1]
        if messagebox.askyesno("Confirmar", f"¿Eliminar al usuario '{usuario}'?"):
            try:
                quitar_trabajador(usuario, self.es_admin)
                self._refrescar()
            except ValueError as error:
                messagebox.showerror("Error", str(error))


class VentanaInventario(tk.Toplevel):
    """Ventana para consultar y editar Stock (todos) y Precios / Nuevos Productos (solo Admin)."""
    def __init__(self, padre, es_admin):
        super().__init__(padre)
        self.es_admin = es_admin
        self.title(f"Inventario y Precios - {EMISOR['razon_social']}")
        self.geometry("790x540")
        self.resizable(False, False)

        self._vcmd_precio = (self.register(self._validar_precio_tecla), "%P")
        self._vcmd_stock = (self.register(self._validar_stock_tecla), "%P")
        self._construir()

    def _validar_precio_tecla(self, nuevo_texto):
        if nuevo_texto == "":
            return True
        try:
            val = float(nuevo_texto)
            return val >= 0 and val <= 9999 and len(nuevo_texto) <= 7
        except ValueError:
            return False

    def _validar_stock_tecla(self, nuevo_texto):
        return nuevo_texto == "" or (nuevo_texto.isdigit() and len(nuevo_texto) <= 5)

    def _construir(self):
        barra_top = tk.Frame(self)
        barra_top.pack(fill="x", padx=12, pady=(8, 4))

        tk.Label(
            barra_top,
            text="Modo Admin: Puede editar precios, stock y añadir nuevos productos."
            if self.es_admin
            else "Modo Vendedor: Solo puede actualizar stock (edición de precios exclusiva de Admin).",
            font=("Arial", 8, "bold"),
            fg="#1b5e20" if self.es_admin else "#7f6000",
        ).pack(side="left")

        if self.es_admin:
            tk.Button(
                barra_top,
                text="+ Añadir Nuevo Producto",
                bg="#cfe2f3",
                font=("Arial", 9, "bold"),
                command=self._abrir_nuevo_producto,
            ).pack(side="right")

        columnas = ("id", "categoria", "nombre", "precio", "stock")
        self.tabla = ttk.Treeview(self, columns=columnas, show="headings", height=16)
        self.tabla.heading("id", text="ID")
        self.tabla.heading("categoria", text="Categoría")
        self.tabla.heading("nombre", text="Producto")
        self.tabla.heading("precio", text="Precio Unit. (S/)")
        self.tabla.heading("stock", text="Stock (Unid.)")

        self.tabla.column("id", width=40, anchor="center")
        self.tabla.column("categoria", width=215, anchor="w")
        self.tabla.column("nombre", width=285, anchor="w")
        self.tabla.column("precio", width=110, anchor="e")
        self.tabla.column("stock", width=100, anchor="center")
        self.tabla.pack(fill="both", expand=True, padx=12, pady=4)
        self.tabla.bind("<<TreeviewSelect>>", self._cargar_seleccion)

        marco_edicion = tk.LabelFrame(self, text="Actualizar Producto Seleccionado",
                                      font=("Arial", 9, "bold"), padx=10, pady=8)
        marco_edicion.pack(fill="x", padx=12, pady=(4, 10))

        tk.Label(marco_edicion, text="Producto:").grid(row=0, column=0, padx=5)
        self.lbl_producto = tk.Label(marco_edicion, text="(Seleccione de la tabla)", width=28,
                                     anchor="w", font=("Arial", 9, "bold"))
        self.lbl_producto.grid(row=0, column=1, padx=5)

        tk.Label(marco_edicion, text="Precio (max 9999):").grid(row=0, column=2, padx=5)
        self.ent_precio = tk.Entry(
            marco_edicion,
            width=10,
            validate="key",
            validatecommand=self._vcmd_precio,
            state="normal" if self.es_admin else "readonly",
        )
        self.ent_precio.grid(row=0, column=3, padx=5)

        tk.Label(marco_edicion, text="Stock Total:").grid(row=0, column=4, padx=5)
        self.ent_stock = tk.Entry(marco_edicion, width=8, validate="key", validatecommand=self._vcmd_stock)
        self.ent_stock.grid(row=0, column=5, padx=5)

        tk.Button(marco_edicion, text="Guardar Cambios", bg="#d9ead3", font=("Arial", 9, "bold"),
                  command=self._guardar_cambios).grid(row=0, column=6, padx=8)

        self._refrescar()

    def _refrescar(self):
        for item in self.tabla.get_children():
            self.tabla.delete(item)
        for p in servicio.listar_productos():
            self.tabla.insert("", "end", values=(
                p["id"],
                p["categoria"],
                p["nombre"],
                f"{p['precio']:.2f}",
                p["stock"],
            ))

    def _cargar_seleccion(self, _evento=None):
        sel = self.tabla.selection()
        if not sel:
            return
        valores = self.tabla.item(sel[0], "values")
        self.lbl_producto.config(text=valores[2])

        self.ent_precio.config(state="normal")
        self.ent_precio.delete(0, tk.END)
        self.ent_precio.insert(0, valores[3])
        if not self.es_admin:
            self.ent_precio.config(state="readonly")

        self.ent_stock.delete(0, tk.END)
        self.ent_stock.insert(0, valores[4])

    def _guardar_cambios(self):
        nombre = self.lbl_producto.cget("text")
        if nombre == "(Seleccione de la tabla)":
            messagebox.showwarning("Atención", "Seleccione un producto de la tabla.")
            return
        try:
            servicio.actualizar_producto(nombre, self.ent_precio.get(), self.ent_stock.get(), self.es_admin)
            messagebox.showinfo("Actualizado", f"Se actualizó '{nombre}'.")
            self._refrescar()
        except ValueError as error:
            messagebox.showerror("Error", str(error))

    def _abrir_nuevo_producto(self):
        DialogoNuevoProducto(self, self.es_admin, self._refrescar)


class DialogoNuevoProducto(tk.Toplevel):
    """Ventana modal para que el Admin añada nuevos productos cuando llega mercadería nueva."""
    def __init__(self, padre, es_admin, callback_refrescar):
        super().__init__(padre)
        self.es_admin = es_admin
        self.callback_refrescar = callback_refrescar
        self.title("Añadir Nuevo Producto al Catálogo")
        self.geometry("430x250")
        self.resizable(False, False)

        self._vcmd_precio = (self.register(self._validar_precio_tecla), "%P")
        self._vcmd_stock = (self.register(self._validar_stock_tecla), "%P")
        self._construir()

    def _validar_precio_tecla(self, nuevo_texto):
        if nuevo_texto == "":
            return True
        try:
            val = float(nuevo_texto)
            return val >= 0 and val <= 9999 and len(nuevo_texto) <= 7
        except ValueError:
            return False

    def _validar_stock_tecla(self, nuevo_texto):
        return nuevo_texto == "" or (nuevo_texto.isdigit() and len(nuevo_texto) <= 5)

    def _construir(self):
        marco = tk.Frame(self, padx=15, pady=15)
        marco.pack(fill="both", expand=True)

        tk.Label(marco, text="Nombre del Producto:").grid(row=0, column=0, sticky="e", padx=6, pady=6)
        self.ent_nombre = tk.Entry(marco, width=30)
        self.ent_nombre.grid(row=0, column=1, padx=6, pady=6)
        self.ent_nombre.focus()

        tk.Label(marco, text="Categoría:").grid(row=1, column=0, sticky="e", padx=6, pady=6)
        self.combo_cat = ttk.Combobox(marco, values=CATEGORIAS_PRODUCTOS, state="readonly", width=27)
        self.combo_cat.set(CATEGORIAS_PRODUCTOS[0])
        self.combo_cat.grid(row=1, column=1, padx=6, pady=6)

        tk.Label(marco, text="Precio Unit. (max 9999):").grid(row=2, column=0, sticky="e", padx=6, pady=6)
        self.ent_precio = tk.Entry(marco, width=15, validate="key", validatecommand=self._vcmd_precio)
        self.ent_precio.grid(row=2, column=1, sticky="w", padx=6, pady=6)

        tk.Label(marco, text="Stock Inicial:").grid(row=3, column=0, sticky="e", padx=6, pady=6)
        self.ent_stock = tk.Entry(marco, width=15, validate="key", validatecommand=self._vcmd_stock)
        self.ent_stock.grid(row=3, column=1, sticky="w", padx=6, pady=6)

        tk.Button(
            marco,
            text="Guardar Nuevo Producto",
            bg="#d9ead3",
            font=("Arial", 9, "bold"),
            width=24,
            command=self._guardar,
        ).grid(row=4, column=0, columnspan=2, pady=14)

    def _guardar(self):
        try:
            servicio.agregar_nuevo_producto(
                self.ent_nombre.get(),
                self.combo_cat.get(),
                self.ent_precio.get(),
                self.ent_stock.get(),
                self.es_admin,
            )
            messagebox.showinfo("Registrado", "El nuevo producto se agregó al inventario.")
            self.destroy()
            self.callback_refrescar()
        except ValueError as error:
            messagebox.showerror("Error", str(error))


class VistaPreviaBoleta(tk.Toplevel):
    """Muestra el ticket de Boleta (B001) o Factura Mayorista (F001) con todos sus productos."""
    def __init__(self, padre, boleta):
        super().__init__(padre)
        self.title(f"Comprobante {boleta['serie_numero']}")
        self.geometry("430x610")
        self.resizable(False, False)

        cliente = f"{boleta['cliente_nombres']} {boleta['cliente_apellidos']}".strip()
        es_factura = boleta["tipo_comprobante"] == "FACTURA MAYORISTA"
        titulo_doc = (
            "FACTURA ELECTRÓNICA MAYORISTA"
            if es_factura
            else "BOLETA DE VENTA ELECTRÓNICA"
        )

        lineas_cliente = [f"Cliente       : {cliente[:28]}"]
        if es_factura:
            lineas_cliente.append(f"RUC           : {boleta['cliente_ruc']}")
            if boleta.get("nombre_comercial") and boleta["nombre_comercial"] != "-":
                lineas_cliente.append(f"Nom. Comercial: {boleta['nombre_comercial'][:28]}")
            if boleta.get("direccion_fiscal") and boleta["direccion_fiscal"] != "-":
                lineas_cliente.append(f"Dir. Fiscal   : {boleta['direccion_fiscal'][:28]}")
        else:
            lineas_cliente.append(f"DNI           : {boleta['cliente_dni']}")
            if boleta.get("correo") and boleta["correo"] != "-":
                lineas_cliente.append(f"Correo        : {boleta['correo'][:28]}")
            if boleta.get("telefono") and boleta["telefono"] != "-":
                lineas_cliente.append(f"Teléfono      : {boleta['telefono'][:28]}")

        bloque_cliente = "\n".join(lineas_cliente)

        items = boleta.get("items", [{
            "descripcion": boleta["descripcion"],
            "cantidad": boleta["cantidad"],
            "importe": boleta["total"],
        }])
        lineas_items = "\n".join(
            f"{it['cantidad']:<6} {it['descripcion'][:24]:<24} S/ {it['importe']:>7.2f}"
            for it in items
        )

        ticket = (
            f"============================================\n"
            f"{EMISOR['razon_social'].upper().center(44)}\n"
            f"{('RUC: ' + EMISOR['ruc']).center(44)}\n"
            f"{EMISOR['direccion'].center(44)}\n"
            f"============================================\n"
            f"{titulo_doc.center(44)}\n"
            f"{boleta['serie_numero'].center(44)}\n"
            f"============================================\n"
            f"Fecha Emisión : {boleta['fecha_emision']}\n"
            f"{bloque_cliente}\n"
            f"Método Pago   : {boleta['medio_pago']}\n"
            f"Vendedor      : {boleta['vendedor'][:28]}\n"
            f"Estado        : {boleta['estado'].upper()}\n"
            f"--------------------------------------------\n"
            f"CANT.  DESCRIPCIÓN                 IMPORTE\n"
            f"--------------------------------------------\n"
            f"{lineas_items}\n"
            f"--------------------------------------------\n"
            f"{'OP. GRAVADA :':>30} S/ {boleta['subtotal']:>7.2f}\n"
            f"{'I.G.V. (18%):':>30} S/ {boleta['igv']:>7.2f}\n"
            f"{'IMPORTE TOTAL:':>30} S/ {boleta['total']:>7.2f}\n"
            f"============================================\n"
            f" Representación impresa de Comprobante      \n"
            f" Electrónico - Validado SUNAT Perú          \n"
            f"============================================"
        )

        texto = tk.Text(self, font=("Courier", 9), bg="#fdfdfd", padx=10, pady=10)
        texto.insert("1.0", ticket)
        texto.config(state="disabled")
        texto.pack(fill="both", expand=True, padx=10, pady=10)

        tk.Button(self, text="Cerrar", width=15, command=self.destroy).pack(pady=(0, 10))


class VentanaCierreCaja(tk.Toplevel):
    """Reporte de Cierre de Caja Diario, Semanal y Mensual con exportación a Excel (.csv)."""
    def __init__(self, padre):
        super().__init__(padre)
        self.title(f"Cierres de Caja - {EMISOR['razon_social']}")
        self.geometry("460x410")
        self.resizable(False, False)
        self.periodo_var = tk.StringVar(value="DIARIO")
        self._construir()

    def _construir(self):
        marco_filtros = tk.LabelFrame(self, text="Seleccionar Periodo", font=("Arial", 9, "bold"), padx=10, pady=6)
        marco_filtros.pack(fill="x", padx=10, pady=(10, 4))

        for texto, valor in [("Diario (Hoy)", "DIARIO"), ("Semanal (7 días)", "SEMANAL"), ("Mensual (Mes actual)", "MENSUAL")]:
            tk.Radiobutton(
                marco_filtros,
                text=texto,
                variable=self.periodo_var,
                value=valor,
                font=("Arial", 9),
                command=self._actualizar_reporte,
            ).pack(side="left", padx=12)

        self.texto = tk.Text(self, font=("Courier", 9), bg="#f4f8fb", padx=10, pady=10, height=14)
        self.texto.pack(fill="both", expand=True, padx=10, pady=6)

        marco_botones = tk.Frame(self)
        marco_botones.pack(fill="x", padx=10, pady=(0, 10))

        tk.Button(
            marco_botones,
            text="Exportar a Excel (.csv)",
            bg="#d9ead3",
            font=("Arial", 9, "bold"),
            width=22,
            command=self._exportar_excel,
        ).pack(side="left", padx=10)

        tk.Button(marco_botones, text="Cerrar", width=15, command=self.destroy).pack(side="right", padx=10)
        self._actualizar_reporte()

    def _actualizar_reporte(self):
        periodo = self.periodo_var.get()
        datos = servicio.generar_cierre_caja(periodo)
        t = datos["totales"]
        c = datos["conteos"]
        fecha_hoy = datetime.now().strftime("%d/%m/%Y %H:%M")

        titulos_periodo = {
            "DIARIO": "REPORTE DE CIERRE DE CAJA DIARIO",
            "SEMANAL": "REPORTE DE CIERRE SEMANAL (7 DÍAS)",
            "MENSUAL": "REPORTE DE CIERRE MENSUAL (MES ACTUAL)",
        }

        reporte = (
            f"============================================\n"
            f"{EMISOR['razon_social'].upper().center(44)}\n"
            f"{('RUC: ' + EMISOR['ruc']).center(44)}\n"
            f"{titulos_periodo[periodo].center(44)}\n"
            f"{('Generado: ' + fecha_hoy).center(44)}\n"
            f"============================================\n\n"
            f"1. Ingreso por YAPE ({c['YAPE']} ops.)     : S/ {t['YAPE']:>9.2f}\n"
            f"2. Ingreso por EFECTIVO ({c['EFECTIVO']} ops.) : S/ {t['EFECTIVO']:>9.2f}\n\n"
            f"--------------------------------------------\n"
            f"TOTAL CAJA ({periodo:<7})         : S/ {datos['total_caja']:>9.2f}\n"
            f"============================================\n"
            f"Encargada: {EMISOR['encargada_caja']}"
        )

        self.texto.config(state="normal")
        self.texto.delete("1.0", tk.END)
        self.texto.insert("1.0", reporte)
        self.texto.config(state="disabled")

    def _exportar_excel(self):
        periodo = self.periodo_var.get()
        fecha_archivo = datetime.now().strftime("%Y%m%d_%H%M")
        ruta = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("Archivo Excel (CSV)", "*.csv")],
            initialfile=f"Cierre_Caja_{periodo}_{fecha_archivo}.csv",
            title="Guardar Cierre de Caja para Excel",
        )
        if not ruta:
            return
        try:
            servicio.exportar_cierre_excel_csv(ruta, periodo)
            messagebox.showinfo(
                "Exportado",
                f"El reporte {periodo} se guardó correctamente.\nPuede abrirlo directamente con Excel.",
            )
        except Exception as error:
            messagebox.showerror("Error al exportar", str(error))