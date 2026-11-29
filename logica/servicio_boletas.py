import csv
from datetime import datetime
from datos import repositorio_boletas as repo
from logica.modelo_boleta import MEDIOS_PAGO, TASA_IGV, CAMPOS_OBLIGATORIOS, EMISOR


def listar_productos():
    return repo.listar_productos()


def obtener_producto(nombre):
    return repo.obtener_producto_por_nombre(nombre)


def agregar_nuevo_producto(nombre, categoria, precio_str, stock_str, es_admin):
    if not es_admin:
        raise ValueError("Solo el administrador puede añadir nuevos productos al catálogo.")
    if not nombre.strip():
        raise ValueError("Ingrese el nombre del nuevo producto.")
    if not categoria.strip():
        raise ValueError("Seleccione o ingrese una categoría.")

    try:
        precio = float(precio_str)
        if precio <= 0 or precio > 9999:
            raise ValueError
    except ValueError:
        raise ValueError("El precio debe ser mayor a 0 y máximo S/ 9999.")

    try:
        stock = int(stock_str)
        if stock < 0 or stock > 99999:
            raise ValueError
    except ValueError:
        raise ValueError("El stock inicial debe ser un número entero entre 0 y 99999.")

    repo.insertar_producto(nombre, categoria, round(precio, 2), stock)


def actualizar_producto(nombre, precio_str, stock_str, es_admin):
    if not nombre.strip():
        raise ValueError("Seleccione un producto.")

    prod_actual = repo.obtener_producto_por_nombre(nombre)
    if not prod_actual:
        raise ValueError("No se encontró el producto seleccionado.")

    try:
        precio = float(precio_str)
        if precio <= 0 or precio > 9999:
            raise ValueError
    except ValueError:
        raise ValueError("El precio debe ser mayor a 0 y máximo S/ 9999.")

    # Si no es admin, impedir que cambie el precio respecto al registrado
    if not es_admin and round(precio, 2) != round(prod_actual["precio"], 2):
        raise ValueError("Solo el usuario ADMIN puede modificar el precio de los productos.")

    try:
        stock = int(stock_str)
        if stock < 0 or stock > 99999:
            raise ValueError
    except ValueError:
        raise ValueError("El stock debe ser un número entero válido.")

    if not repo.actualizar_producto(nombre, round(precio, 2), stock):
        raise ValueError("No se pudo actualizar el producto.")


def listar_boletas():
    return repo.listar_boletas()


def buscar_boleta(serie_numero):
    if not serie_numero.strip():
        raise ValueError("Ingrese el número de comprobante (ej. B001-000001 o F001-000001).")
    return repo.obtener_por_serie_numero(serie_numero)


def validar_item_producto(descripcion, cantidad_str, precio_str, items_actuales=None):
    """Valida un ítem individual con límite máximo de 999 unidades y precio hasta 9999."""
    nombre_limpio = str(descripcion).strip()
    if not nombre_limpio:
        raise ValueError("Seleccione un producto de la lista.")

    producto_bd = repo.obtener_producto_por_nombre(nombre_limpio)
    if not producto_bd:
        raise ValueError("Seleccione un producto válido del catálogo.")

    try:
        cantidad = int(cantidad_str)
        if cantidad <= 0 or cantidad > 999:
            raise ValueError
    except ValueError:
        raise ValueError("La cantidad debe ser un número entero entre 1 y 999.")

    # Usar siempre el precio oficial de BD para evitar alteraciones
    precio_unitario = round(float(producto_bd["precio"]), 2)
    if precio_unitario <= 0 or precio_unitario > 9999:
        raise ValueError("El precio unitario debe estar entre S/ 0.01 y S/ 9999.00.")

    ya_en_lista = sum(
        it["cantidad"]
        for it in (items_actuales or [])
        if it["descripcion"].upper() == producto_bd["nombre"].upper()
    )
    disponible = producto_bd["stock"] - ya_en_lista
    if cantidad > disponible:
        raise ValueError(
            f"Stock insuficiente para '{producto_bd['nombre']}'. "
            f"Disponible: {disponible} unid."
        )

    importe = round(cantidad * precio_unitario, 2)
    return {
        "descripcion": producto_bd["nombre"],
        "cantidad": cantidad,
        "precio_unitario": precio_unitario,
        "importe": importe,
    }


def emitir_boleta(datos):
    """Valida reglas SUNAT Perú y registra Boleta (Menor) o Factura (Mayor) con 1 o más productos."""
    for campo in CAMPOS_OBLIGATORIOS:
        if not str(datos.get(campo, "")).strip():
            raise ValueError(f"Error: No se pueden dejar campos vacíos ('{campo}').")

    items = datos.get("items", [])
    if not items:
        raise ValueError("Debe agregar al menos un producto a la lista antes de emitir.")

    if datos["medio_pago"] not in MEDIOS_PAGO:
        raise ValueError("Seleccione un método de pago válido (YAPE o EFECTIVO).")

    total = round(sum(item["importe"] for item in items), 2)
    subtotal = round(total / (1 + TASA_IGV), 2)
    igv = round(total - subtotal, 2)

    cantidad_total = sum(item["cantidad"] for item in items)
    if len(items) == 1:
        resumen_descripcion = items[0]["descripcion"]
        precio_ref = items[0]["precio_unitario"]
    else:
        resumen_descripcion = f"{items[0]['descripcion']} (+{len(items) - 1} más)"
        precio_ref = round(total / cantidad_total, 2)

    tipo_venta = datos.get("tipo_venta", "MENOR")

    def es_solo_letras(texto):
        return all(c.isalpha() or c.isspace() for c in texto)

    if tipo_venta == "MAYOR":
        razon_social = datos.get("razon_social", "").strip()
        ruc = datos.get("cliente_ruc", "").strip()
        direccion_fiscal = datos.get("direccion_fiscal", "").strip()
        nombre_comercial = datos.get("nombre_comercial", "").strip()

        if not razon_social:
            raise ValueError("Ingrese la Razón Social o nombre del negocio.")
        if len(razon_social) > 40:
            raise ValueError("La Razón Social no puede exceder los 40 caracteres.")
        if not es_solo_letras(razon_social):
            raise ValueError("La Razón Social solo debe contener letras y espacios.")

        if not (ruc.isdigit() and len(ruc) == 11 and ruc.startswith(("10", "20"))):
            raise ValueError("El RUC debe tener exactamente 11 dígitos numéricos y empezar con 10 o 20.")

        if not direccion_fiscal:
            raise ValueError("Ingrese la Dirección Fiscal del negocio.")

        tipo_comprobante = "FACTURA MAYORISTA"
        cliente_nombres = razon_social.upper()
        cliente_apellidos = ""
        dni_final = "-"
        ruc_final = ruc
        direccion_final = direccion_fiscal.upper()
        comercial_final = nombre_comercial.upper() if nombre_comercial else "-"
        correo_final = "-"
        telefono_final = "-"

    else:
        nombre_completo = datos.get("nombre_completo", "").strip()
        dni = datos.get("cliente_dni", "").strip()
        correo = datos.get("correo", "").strip()
        telefono = datos.get("telefono", "").strip()

        if len(nombre_completo) > 40:
            raise ValueError("El nombre completo no puede exceder los 40 caracteres.")
        if nombre_completo and not es_solo_letras(nombre_completo):
            raise ValueError("El nombre completo solo debe contener letras y espacios.")

        if total > 700.00 and (not nombre_completo or not dni):
            raise ValueError(
                "Regla SUNAT: Para boletas mayores a S/ 700.00 es obligatorio "
                "ingresar Nombre completo y DNI del cliente."
            )

        if dni:
            if not (dni.isdigit() and len(dni) == 8):
                raise ValueError("El DNI debe contener exactamente 8 dígitos numéricos.")
            dni_final = dni
        else:
            dni_final = "-"

        if correo and ("@" not in correo or "." not in correo):
            raise ValueError("Ingrese un correo electrónico válido (ej. cliente@gmail.com).")

        if telefono:
            if not (telefono.isdigit() and len(telefono) == 9 and telefono.startswith("9")):
                raise ValueError("El teléfono debe iniciar con 9 y tener exactamente 9 dígitos numéricos.")
            telefono_final = telefono
        else:
            telefono_final = "-"

        tipo_comprobante = "BOLETA DE VENTA"
        cliente_nombres = nombre_completo.upper() if nombre_completo else "CLIENTES VARIOS"
        cliente_apellidos = ""
        ruc_final = "-"
        direccion_final = "-"
        comercial_final = "-"
        correo_final = correo if correo else "-"

    comprobante_listo = {
        "tipo_comprobante": tipo_comprobante,
        "fecha_emision": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "cliente_nombres": cliente_nombres,
        "cliente_apellidos": cliente_apellidos,
        "cliente_dni": dni_final,
        "cliente_ruc": ruc_final,
        "direccion_fiscal": direccion_final,
        "nombre_comercial": comercial_final,
        "correo": correo_final,
        "telefono": telefono_final,
        "vendedor": datos["vendedor"].strip().upper(),
        "descripcion": resumen_descripcion,
        "cantidad": cantidad_total,
        "precio_unitario": precio_ref,
        "subtotal": subtotal,
        "igv": igv,
        "total": total,
        "medio_pago": datos["medio_pago"],
        "items": items,
    }

    serie_numero = repo.insertar_boleta(comprobante_listo)
    return repo.obtener_por_serie_numero(serie_numero)


def anular_boleta(serie_numero):
    boleta = repo.obtener_por_serie_numero(serie_numero)
    if not boleta:
        raise ValueError("No se encontró el comprobante.")
    if boleta["estado"] == "Anulada":
        raise ValueError("Este comprobante ya se encuentra anulado.")
    return repo.anular_boleta(serie_numero)


def generar_cierre_caja(periodo="DIARIO"):
    """Calcula totales por YAPE y EFECTIVO para el periodo DIARIO, SEMANAL o MENSUAL."""
    boletas = repo.obtener_boletas_por_periodo(periodo)
    totales = {"YAPE": 0.0, "EFECTIVO": 0.0}
    conteos = {"YAPE": 0, "EFECTIVO": 0}

    for b in boletas:
        metodo = b["medio_pago"]
        if metodo in totales:
            totales[metodo] = round(totales[metodo] + b["total"], 2)
            conteos[metodo] += 1

    total_caja = round(totales["YAPE"] + totales["EFECTIVO"], 2)
    return {
        "periodo": periodo,
        "totales": totales,
        "conteos": conteos,
        "total_caja": total_caja,
        "boletas": boletas,
    }


def exportar_cierre_excel_csv(ruta_archivo, periodo="DIARIO"):
    """Exporta el reporte de cierre de caja (Diario, Semanal o Mensual) a CSV compatible con Excel."""
    datos = generar_cierre_caja(periodo)
    t = datos["totales"]
    c = datos["conteos"]
    fecha_gen = datetime.now().strftime("%d/%m/%Y %H:%M")

    with open(ruta_archivo, mode="w", newline="", encoding="utf-8-sig") as archivo:
        escritor = csv.writer(archivo, delimiter=";")
        escritor.writerow([EMISOR["razon_social"].upper()])
        escritor.writerow([f"RUC: {EMISOR['ruc']}", EMISOR["direccion"]])
        escritor.writerow([f"REPORTE DE CIERRE DE CAJA - {periodo}", f"Generado: {fecha_gen}"])
        escritor.writerow([])
        escritor.writerow(["RESUMEN POR MEDIO DE PAGO", "OPERACIONES", "MONTO TOTAL (S/)"])
        escritor.writerow(["YAPE", c["YAPE"], f"{t['YAPE']:.2f}"])
        escritor.writerow(["EFECTIVO", c["EFECTIVO"], f"{t['EFECTIVO']:.2f}"])
        escritor.writerow(["TOTAL GENERAL", c["YAPE"] + c["EFECTIVO"], f"{datos['total_caja']:.2f}"])
        escritor.writerow([])
        escritor.writerow([
            "TIPO COMPROBANTE", "N° DOCUMENTO", "FECHA EMISIÓN", "CLIENTE",
            "DNI / RUC", "PRODUCTOS", "OP. GRAVADA (S/)", "IGV (S/)", "TOTAL (S/)", "MEDIO PAGO"
        ])
        for b in datos["boletas"]:
            doc_id = b["cliente_ruc"] if b["cliente_ruc"] != "-" else b["cliente_dni"]
            escritor.writerow([
                b["tipo_comprobante"],
                b["serie_numero"],
                b["fecha_emision"],
                b["cliente_nombres"],
                doc_id,
                b["descripcion"],
                f"{b['subtotal']:.2f}",
                f"{b['igv']:.2f}",
                f"{b['total']:.2f}",
                b["medio_pago"],
            ])