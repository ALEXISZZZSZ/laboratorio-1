from datetime import datetime, timedelta
from datos.conexion import obtener_conexion


def listar_productos():
    with obtener_conexion() as conexion:
        filas = conexion.execute(
            "SELECT * FROM productos ORDER BY id ASC"
        ).fetchall()
        return [dict(f) for f in filas]


def obtener_producto_por_nombre(nombre):
    with obtener_conexion() as conexion:
        fila = conexion.execute(
            "SELECT * FROM productos WHERE UPPER(nombre) = UPPER(?)",
            (nombre.strip(),),
        ).fetchone()
        return dict(fila) if fila else None


def insertar_producto(nombre, categoria, precio, stock):
    with obtener_conexion() as conexion:
        existe = conexion.execute(
            "SELECT id FROM productos WHERE UPPER(nombre) = UPPER(?)",
            (nombre.strip(),),
        ).fetchone()
        if existe:
            raise ValueError(f"El producto '{nombre.strip()}' ya existe en el inventario.")

        conexion.execute(
            "INSERT INTO productos (nombre, categoria, precio, stock) VALUES (?, ?, ?, ?)",
            (nombre.strip(), categoria.strip(), precio, stock),
        )
        conexion.commit()


def actualizar_producto(nombre, precio, stock):
    with obtener_conexion() as conexion:
        cursor = conexion.execute(
            "UPDATE productos SET precio = ?, stock = ? WHERE UPPER(nombre) = UPPER(?)",
            (precio, stock, nombre.strip()),
        )
        conexion.commit()
        return cursor.rowcount > 0


def listar_boletas():
    with obtener_conexion() as conexion:
        filas = conexion.execute(
            "SELECT * FROM boletas ORDER BY id DESC"
        ).fetchall()
        return [dict(f) for f in filas]


def obtener_por_serie_numero(serie_numero):
    with obtener_conexion() as conexion:
        fila = conexion.execute(
            "SELECT * FROM boletas WHERE UPPER(serie_numero) = UPPER(?)",
            (serie_numero.strip(),),
        ).fetchone()
        if not fila:
            return None

        boleta = dict(fila)
        detalles = conexion.execute(
            "SELECT descripcion, cantidad, precio_unitario, importe FROM detalle_boletas WHERE boleta_id = ?",
            (boleta["id"],),
        ).fetchall()

        if detalles:
            boleta["items"] = [dict(d) for d in detalles]
        else:
            boleta["items"] = [{
                "descripcion": boleta["descripcion"],
                "cantidad": boleta["cantidad"],
                "precio_unitario": boleta["precio_unitario"],
                "importe": boleta["total"],
            }]
        return boleta


def insertar_boleta(comprobante):
    """Inserta Boleta (B001) o Factura Mayorista (F001) y descuenta el stock de los productos."""
    with obtener_conexion() as conexion:
        for item in comprobante["items"]:
            prod = conexion.execute(
                "SELECT stock FROM productos WHERE UPPER(nombre) = UPPER(?)",
                (item["descripcion"],),
            ).fetchone()
            if prod and prod["stock"] < item["cantidad"]:
                raise ValueError(
                    f"Stock insuficiente para '{item['descripcion']}'. Disponible: {prod['stock']}."
                )

        es_factura = comprobante["tipo_comprobante"] == "FACTURA MAYORISTA"
        prefijo = "F001" if es_factura else "B001"
        total_tipo = conexion.execute(
            "SELECT COUNT(*) FROM boletas WHERE tipo_comprobante = ?",
            (comprobante["tipo_comprobante"],),
        ).fetchone()[0]
        serie_numero = f"{prefijo}-{total_tipo + 1:06d}"

        cursor = conexion.execute(
            """INSERT INTO boletas
               (tipo_comprobante, serie_numero, fecha_emision, cliente_nombres,
                cliente_apellidos, cliente_dni, cliente_ruc, direccion_fiscal,
                nombre_comercial, correo, telefono, vendedor,
                descripcion, cantidad, precio_unitario, subtotal, igv,
                total, medio_pago, estado)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                comprobante["tipo_comprobante"],
                serie_numero,
                comprobante["fecha_emision"],
                comprobante["cliente_nombres"],
                comprobante["cliente_apellidos"],
                comprobante["cliente_dni"],
                comprobante["cliente_ruc"],
                comprobante.get("direccion_fiscal", "-"),
                comprobante.get("nombre_comercial", "-"),
                comprobante.get("correo", "-"),
                comprobante.get("telefono", "-"),
                comprobante["vendedor"],
                comprobante["descripcion"],
                comprobante["cantidad"],
                comprobante["precio_unitario"],
                comprobante["subtotal"],
                comprobante["igv"],
                comprobante["total"],
                comprobante["medio_pago"],
                "Emitida",
            ),
        )
        boleta_id = cursor.lastrowid

        for item in comprobante["items"]:
            conexion.execute(
                """INSERT INTO detalle_boletas
                   (boleta_id, descripcion, cantidad, precio_unitario, importe)
                   VALUES (?, ?, ?, ?, ?)""",
                (
                    boleta_id,
                    item["descripcion"],
                    item["cantidad"],
                    item["precio_unitario"],
                    item["importe"],
                ),
            )
            conexion.execute(
                "UPDATE productos SET stock = stock - ? WHERE UPPER(nombre) = UPPER(?)",
                (item["cantidad"], item["descripcion"]),
            )

        conexion.commit()
        return serie_numero


def anular_boleta(serie_numero):
    """Anula el comprobante y devuelve el stock al inventario."""
    boleta = obtener_por_serie_numero(serie_numero)
    if not boleta:
        return False

    with obtener_conexion() as conexion:
        cursor = conexion.execute(
            "UPDATE boletas SET estado = 'Anulada' WHERE UPPER(serie_numero) = UPPER(?)",
            (serie_numero.strip(),),
        )
        if cursor.rowcount > 0:
            for item in boleta["items"]:
                conexion.execute(
                    "UPDATE productos SET stock = stock + ? WHERE UPPER(nombre) = UPPER(?)",
                    (item["cantidad"], item["descripcion"]),
                )
        conexion.commit()
        return cursor.rowcount > 0


def obtener_boletas_por_periodo(periodo="DIARIO"):
    """Filtra boletas emitidas según periodo: DIARIO, SEMANAL o MENSUAL."""
    ahora = datetime.now()
    todas = listar_boletas()
    filtradas = []

    for b in todas:
        if b["estado"] != "Emitida":
            continue
        try:
            fecha_doc = datetime.strptime(b["fecha_emision"][:10], "%d/%m/%Y")
        except ValueError:
            continue

        if periodo == "DIARIO":
            if fecha_doc.date() == ahora.date():
                filtradas.append(b)
        elif periodo == "SEMANAL":
            hace_7_dias = (ahora - timedelta(days=6)).date()
            if hace_7_dias <= fecha_doc.date() <= ahora.date():
                filtradas.append(b)
        elif periodo == "MENSUAL":
            if fecha_doc.month == ahora.month and fecha_doc.year == ahora.year:
                filtradas.append(b)

    return filtradas