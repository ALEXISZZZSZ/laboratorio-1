# Datos oficiales del negocio
EMISOR = {
    "razon_social": "Representaciones Gamaliel",
    "ruc": "20604307571",
    "direccion": "Cajamarca - Perú",
    "giro": "Distribución mayorista y venta minorista de embutidos y abarrotes",
    "encargada_caja": "MARÍA FERNANDA CUEVA TAFUR",
}

VENDEDORES = [
    "MARÍA FERNANDA CUEVA TAFUR",
    "MOSTRADOR 01",
    "DESPACHO MAYORISTA",
]

# Catálogo inicial: (Nombre, Categoría, Precio unitario inc. IGV en S/, Stock inicial)
PRODUCTOS_INICIALES = [
    # 1. Embutidos y carnes procesadas
    ("Mortadela", "Embutidos y carnes procesadas", 14.50, 100),
    ("Jamonada", "Embutidos y carnes procesadas", 15.00, 100),
    ("Hot dog", "Embutidos y carnes procesadas", 12.00, 100),
    ("Salchicha frankfurter", "Embutidos y carnes procesadas", 16.50, 100),
    ("Chorizo parrillero", "Embutidos y carnes procesadas", 22.00, 100),
    ("Chorizo ahumado", "Embutidos y carnes procesadas", 24.00, 100),
    ("Salchicha huachana", "Embutidos y carnes procesadas", 20.00, 100),
    ("Jamón inglés", "Embutidos y carnes procesadas", 28.00, 100),
    ("Jamón de pavita", "Embutidos y carnes procesadas", 30.00, 100),
    ("Jamón del país envasado", "Embutidos y carnes procesadas", 29.00, 100),
    ("Tocino ahumado", "Embutidos y carnes procesadas", 32.00, 100),
    ("Salami", "Embutidos y carnes procesadas", 34.00, 100),
    ("Pepperoni", "Embutidos y carnes procesadas", 35.00, 100),
    ("Salchichón", "Embutidos y carnes procesadas", 19.00, 100),
    ("Paté de hígado", "Embutidos y carnes procesadas", 6.50, 100),
    ("Conserva de pollo", "Embutidos y carnes procesadas", 8.50, 100),
    ("Conserva de carne", "Embutidos y carnes procesadas", 9.50, 100),
    ("Hamburguesas congeladas industriales", "Embutidos y carnes procesadas", 18.00, 100),
    ("Nuggets de pollo", "Embutidos y carnes procesadas", 17.50, 100),
    ("Carne seca envasada (jerky)", "Embutidos y carnes procesadas", 15.00, 100),

    # 2. Conservas de pescado
    ("Atún en aceite", "Conservas de pescado", 6.50, 100),
    ("Atún en agua", "Conservas de pescado", 6.80, 100),
    ("Sardinas en tomate", "Conservas de pescado", 5.50, 100),
    ("Caballa en conserva", "Conservas de pescado", 6.00, 100),
    ("Grated de pescado", "Conservas de pescado", 4.50, 100),
    ("Filete de anchoveta en conserva", "Conservas de pescado", 7.50, 100),

    # 3. Conservas de frutas y verduras
    ("Durazno en almíbar", "Conservas de frutas y verduras", 9.50, 100),
    ("Piña en almíbar", "Conservas de frutas y verduras", 9.00, 100),
    ("Coctel de frutas", "Conservas de frutas y verduras", 10.00, 100),
    ("Choclo en conserva", "Conservas de frutas y verduras", 5.50, 100),

    # 4. Abarrotes procesados
    ("Arroz embolsado", "Abarrotes procesados", 4.80, 100),
    ("Azúcar envasada", "Abarrotes procesados", 4.50, 100),
    ("Fideos spaghetti", "Abarrotes procesados", 3.80, 100),
    ("Fideos codito", "Abarrotes procesados", 3.50, 100),
    ("Fideos canuto", "Abarrotes procesados", 3.50, 100),
    ("Harina preparada", "Abarrotes procesados", 5.20, 100),
    ("Avena instantánea", "Abarrotes procesados", 4.00, 100),
    ("Lentejas embolsadas", "Abarrotes procesados", 6.50, 100),
    ("Frejoles embolsados", "Abarrotes procesados", 7.00, 100),
    ("Quinua envasada", "Abarrotes procesados", 8.50, 100),

    # 5. Snacks y productos de piqueo
    ("Papas fritas embolsadas", "Snacks y productos de piqueo", 5.00, 100),
    ("Chizitos", "Snacks y productos de piqueo", 2.50, 100),
    ("Canchita embolsada", "Snacks y productos de piqueo", 3.00, 100),
    ("Galletas de soda", "Snacks y productos de piqueo", 2.20, 100),
    ("Galletas dulces", "Snacks y productos de piqueo", 2.80, 100),

    # 6. Salsas y condimentos procesados
    ("Mayonesa", "Salsas y condimentos procesados", 6.50, 100),
    ("Kétchup", "Salsas y condimentos procesados", 5.50, 100),
    ("Mostaza", "Salsas y condimentos procesados", 5.00, 100),

    # 7. Postres instantáneos
    ("Gelatina en polvo", "Postres instantáneos", 3.50, 100),
    ("Flan instantáneo", "Postres instantáneos", 3.80, 100),
]

LISTA_PRODUCTOS = [item[0] for item in PRODUCTOS_INICIALES]

# Solo pagos al contado (YAPE y EFECTIVO)
MEDIOS_PAGO = ["YAPE", "EFECTIVO"]
ESTADOS = ["Emitida", "Anulada"]
TASA_IGV = 0.18

CAMPOS_OBLIGATORIOS = ["medio_pago", "vendedor"]