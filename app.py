import os
from dotenv import load_dotenv
from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from functools import wraps
import re
import psycopg2
from psycopg2.extras import RealDictCursor
from werkzeug.security import generate_password_hash, check_password_hash
from decimal import Decimal, InvalidOperation


load_dotenv()

app = Flask(__name__)

app.secret_key = os.environ.get("SECRET_KEY", "clave_local_desarrollo")

def obtener_conexion():
    database_url = os.environ.get("DATABASE_URL")

    if database_url:
        return psycopg2.connect(database_url, sslmode="require")

    return psycopg2.connect(
        host=os.environ.get("DB_HOST"),
        database=os.environ.get("DB_NAME"),
        user=os.environ.get("DB_USER"),
        password=os.environ.get("DB_PASSWORD"),
        port=os.environ.get("DB_PORT")
    )

def requiere_admin(funcion):
    @wraps(funcion)
    def wrapper(*args, **kwargs):
        if "id_usuario" not in session:
            return redirect(url_for("login"))

        if session.get("rol_nombre") != "Administrador":
            return redirect(url_for("inicio"))

        return funcion(*args, **kwargs)

    return wrapper



@app.route("/registro", methods=["GET", "POST"])
def registro():
    mensaje = None

    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        correo = request.form.get("correo", "").strip().lower()
        telefono = request.form.get("telefono", "").strip()
        contrasena = request.form.get("contrasena", "")
        confirmar_contrasena = request.form.get("confirmar_contrasena", "")

        if not nombre or not correo or not contrasena:
            mensaje = "Completa los campos obligatorios."
            return render_template("registro.html", mensaje=mensaje)

        if contrasena != confirmar_contrasena:
            mensaje = "Las contraseñas no coinciden."
            return render_template("registro.html", mensaje=mensaje)

        conexion = None
        cursor = None

        try:
            conexion = obtener_conexion()
            cursor = conexion.cursor(cursor_factory=RealDictCursor)

            cursor.execute("""
                SELECT id_usuario
                FROM usuarios
                WHERE correo = %s
            """, (correo,))

            usuario_existente = cursor.fetchone()

            if usuario_existente:
                mensaje = "Ese correo ya está registrado."
                return render_template("registro.html", mensaje=mensaje)

            cursor.execute("""
                SELECT id_rol
                FROM roles
                WHERE nombre = 'Cliente'
            """)

            rol_cliente = cursor.fetchone()

            if not rol_cliente:
                mensaje = "No existe el rol Cliente en la base de datos."
                return render_template("registro.html", mensaje=mensaje)

            contrasena_segura = generate_password_hash(contrasena)

            cursor.execute("""
                INSERT INTO usuarios(nombre, correo, telefono, contrasena, id_rol)
                VALUES (%s, %s, %s, %s, %s)
            """, (
                nombre,
                correo,
                telefono,
                contrasena_segura,
                rol_cliente["id_rol"]
            ))

            conexion.commit()

            return redirect(url_for("login"))

        except Exception as error:
            if conexion:
                conexion.rollback()

            mensaje = "Error al registrar usuario: " + str(error)

        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    return render_template("registro.html", mensaje=mensaje)


@app.route("/login", methods=["GET", "POST"])
def login():
    mensaje = None

    if request.method == "POST":
        correo = request.form.get("correo", "").strip().lower()
        contrasena = request.form.get("contrasena", "")

        conexion = None
        cursor = None

        try:
            conexion = obtener_conexion()
            cursor = conexion.cursor(cursor_factory=RealDictCursor)

            cursor.execute("""
                SELECT 
                    u.id_usuario,
                    u.nombre,
                    u.correo,
                    u.contrasena,
                    r.nombre AS rol
                FROM usuarios u
                INNER JOIN roles r
                    ON u.id_rol = r.id_rol
                WHERE u.correo = %s
            """, (correo,))

            usuario = cursor.fetchone()

            if not usuario:
                mensaje = "Correo o contraseña incorrectos."
                return render_template("login.html", mensaje=mensaje)

            if not check_password_hash(usuario["contrasena"], contrasena):
                mensaje = "Correo o contraseña incorrectos."
                return render_template("login.html", mensaje=mensaje)

            session["id_usuario"] = usuario["id_usuario"]
            session["usuario_nombre"] = usuario["nombre"]
            session["usuario_correo"] = usuario["correo"]
            session["rol_nombre"] = usuario["rol"]

            return redirect(url_for("inicio"))

        except Exception as error:
            mensaje = "Error al iniciar sesión: " + str(error)

        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    return render_template("login.html", mensaje=mensaje)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("inicio"))

@app.route("/")
def inicio():
    productos = []

    conexion = None
    cursor = None

    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            SELECT 
                p.id_producto,
                p.nombre,
                p.descripcion,
                p.precio,
                p.stock,
                p.imagen,
                c.nombre AS categoria
            FROM productos p
            INNER JOIN categorias c
                ON p.id_categoria = c.id_categoria
            ORDER BY p.id_producto ASC
        """)

        productos = cursor.fetchall()

        for producto in productos:
            producto["precio_formateado"] = f"${producto['precio']:,.2f} MXN"

    except Exception as error:
        print("Error al obtener productos:", error)

    finally:
        if cursor:
            cursor.close()
        if conexion:
            conexion.close()

    return render_template("index.html", productos=productos)


@app.route("/producto/<int:id_producto>")
def detalle_producto(id_producto):
    producto = None
    colores = []

    conexion = None
    cursor = None

    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            SELECT 
                p.id_producto,
                p.nombre,
                p.descripcion,
                p.precio,
                p.stock,
                p.imagen,
                c.nombre AS categoria
            FROM productos p
            INNER JOIN categorias c
                ON p.id_categoria = c.id_categoria
            WHERE p.id_producto = %s
        """, (id_producto,))

        producto = cursor.fetchone()

        if producto:
            producto["precio_formateado"] = f"${producto['precio']:,.2f} MXN"
            cursor.execute("""
                SELECT id_color, nombre, codigo_hex, descripcion
                FROM colores
                ORDER BY id_color ASC
            """)

            colores = cursor.fetchall()

        

    except Exception as error:
        print("Error al obtener el detalle del producto:", error)

    finally:
        if cursor:
            cursor.close()
        if conexion:
            conexion.close()

    return render_template(
        "producto_detalle.html",
        producto=producto,
        colores=colores
)



@app.route("/carrito")
def ver_carrito():
    return render_template("carrito.html")


@app.route("/finalizar_pedido", methods=["POST"])
def finalizar_pedido():
    datos = request.get_json()
    carrito = datos.get("carrito", [])

    if not carrito:
        return jsonify({
            "ok": False,
            "mensaje": "El carrito está vacío."
        }), 400

    if "id_usuario" not in session:
        return jsonify({
            "ok": False,
            "mensaje": "Debes iniciar sesión para finalizar el pedido."
        }), 401

    conexion = None
    cursor = None

    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor(cursor_factory=RealDictCursor)

        id_usuario = session["id_usuario"]

        total_pedido = 0
        productos_validos = []

        for item in carrito:
            id_producto = int(item["id"])
            cantidad = int(item["cantidad"])
            id_color = int(item["id_color"])

            cursor.execute("""
                SELECT id_producto, nombre, precio, stock
                FROM productos
                WHERE id_producto = %s
            """, (id_producto,))

            producto_bd = cursor.fetchone()

            if not producto_bd:
                raise Exception("Uno de los productos no existe.")

            cursor.execute("""
                SELECT id_color, nombre
                FROM colores
                WHERE id_color = %s
            """, (id_color,))

            color_bd = cursor.fetchone()

            if not color_bd:
                raise Exception("Uno de los colores seleccionados no existe.")

            if cantidad <= 0:
                raise Exception("La cantidad debe ser mayor a cero.")

            if cantidad > producto_bd["stock"]:
                raise Exception(f"No hay suficiente stock para {producto_bd['nombre']}.")

            precio_unitario = producto_bd["precio"]
            subtotal = precio_unitario * cantidad

            total_pedido += subtotal

            productos_validos.append({
                "id_producto": id_producto,
                "id_color": id_color,
                "cantidad": cantidad,
                "precio_unitario": precio_unitario,
                "subtotal": subtotal
            })

        cursor.execute("""
            INSERT INTO pedidos(estado, total, id_usuario)
            VALUES (%s, %s, %s)
            RETURNING id_pedido
        """, (
            "Pendiente",
            total_pedido,
            id_usuario
        ))

        pedido = cursor.fetchone()
        id_pedido = pedido["id_pedido"]

        for producto in productos_validos:
            cursor.execute("""
                INSERT INTO detalle_pedido(
                    id_pedido,
                    id_producto,
                    id_color,
                    cantidad,
                    precio_unitario,
                    subtotal
                )
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (
                id_pedido,
                producto["id_producto"],
                producto["id_color"],
                producto["cantidad"],
                producto["precio_unitario"],
                producto["subtotal"]
            ))

            cursor.execute("""
                UPDATE productos
                SET stock = stock - %s
                WHERE id_producto = %s
            """, (
                producto["cantidad"],
                producto["id_producto"]
            ))

        conexion.commit()

        return jsonify({
            "ok": True,
            "mensaje": "Pedido guardado correctamente.",
            "id_pedido": id_pedido,
            "total": float(total_pedido)
        })

    except Exception as error:
        if conexion:
            conexion.rollback()

        return jsonify({
            "ok": False,
            "mensaje": str(error)
        }), 400

    finally:
        if cursor:
            cursor.close()
        if conexion:
            conexion.close()

@app.route("/admin")
@requiere_admin
def admin_dashboard():
    resumen = {
        "clientes": 0,
        "administradores": 0,
        "pedidos_totales": 0,
        "pedidos_pendientes": 0,
        "pedidos_pagados": 0,
        "ventas_totales": 0
    }

    pedidos_recientes = []

    conexion = None
    cursor = None

    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor(cursor_factory=RealDictCursor)

        # Total de clientes
        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM usuarios u
            INNER JOIN roles r
                ON u.id_rol = r.id_rol
            WHERE r.nombre = 'Cliente'
        """)
        resumen["clientes"] = cursor.fetchone()["total"]

        # Total de administradores
        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM usuarios u
            INNER JOIN roles r
                ON u.id_rol = r.id_rol
            WHERE r.nombre = 'Administrador'
        """)
        resumen["administradores"] = cursor.fetchone()["total"]

        # Total de pedidos
        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM pedidos
        """)
        resumen["pedidos_totales"] = cursor.fetchone()["total"]

        # Pedidos pendientes
        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM pedidos
            WHERE estado = 'Pendiente'
        """)
        resumen["pedidos_pendientes"] = cursor.fetchone()["total"]

        # Pedidos pagados
        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM pedidos
            WHERE estado = 'Pagado'
        """)
        resumen["pedidos_pagados"] = cursor.fetchone()["total"]

        # Ventas totales reales: pedidos pagados o enviados
        cursor.execute("""
            SELECT COALESCE(SUM(total), 0) AS total
            FROM pedidos
            WHERE estado IN ('Pagado', 'Enviado')
        """)
        resumen["ventas_totales"] = cursor.fetchone()["total"]

        resumen["ventas_totales_formateado"] = f"${resumen['ventas_totales']:,.2f} MXN"

        # Últimos pedidos
        cursor.execute("""
            SELECT 
                p.id_pedido,
                p.fecha,
                p.estado,
                p.total,
                u.nombre AS cliente,
                u.correo
            FROM pedidos p
            INNER JOIN usuarios u
                ON p.id_usuario = u.id_usuario
            ORDER BY p.fecha DESC
            LIMIT 5
        """)

        pedidos_recientes = cursor.fetchall()

        for pedido in pedidos_recientes:
            pedido["total_formateado"] = f"${pedido['total']:,.2f} MXN"

    except Exception as error:
        print("Error en dashboard admin:", error)

    finally:
        if cursor:
            cursor.close()
        if conexion:
            conexion.close()

    return render_template(
        "admin.html",
        resumen=resumen,
        pedidos_recientes=pedidos_recientes
    )


@app.route("/admin/clientes")
@requiere_admin
def admin_clientes():
    clientes = []

    conexion = None
    cursor = None

    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            SELECT 
                u.id_usuario,
                u.nombre,
                u.correo,
                u.telefono,
                r.nombre AS rol
            FROM usuarios u
            INNER JOIN roles r
                ON u.id_rol = r.id_rol
            WHERE r.nombre = 'Cliente'
            ORDER BY u.id_usuario ASC
        """)

        clientes = cursor.fetchall()

    except Exception as error:
        print("Error al obtener clientes:", error)

    finally:
        if cursor:
            cursor.close()
        if conexion:
            conexion.close()

    return render_template("admin_clientes.html", clientes=clientes)

@app.route("/admin/pedidos")
@requiere_admin
def admin_pedidos():
    pedidos = []
    estado_filtro = request.args.get("estado", "Todos")

    estados_validos = ["Todos", "Pendiente", "Pagado", "Enviado", "Cancelado"]

    if estado_filtro not in estados_validos:
        estado_filtro = "Todos"

    conexion = None
    cursor = None

    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor(cursor_factory=RealDictCursor)

        if estado_filtro == "Todos":
            cursor.execute("""
                SELECT 
                    p.id_pedido,
                    p.fecha,
                    p.estado,
                    p.total,
                    u.nombre AS cliente,
                    u.correo,
                    COALESCE(SUM(dp.cantidad), 0) AS articulos
                FROM pedidos p
                INNER JOIN usuarios u
                    ON p.id_usuario = u.id_usuario
                LEFT JOIN detalle_pedido dp
                    ON p.id_pedido = dp.id_pedido
                GROUP BY 
                    p.id_pedido,
                    p.fecha,
                    p.estado,
                    p.total,
                    u.nombre,
                    u.correo
                ORDER BY p.fecha DESC
            """)
        else:
            cursor.execute("""
                SELECT 
                    p.id_pedido,
                    p.fecha,
                    p.estado,
                    p.total,
                    u.nombre AS cliente,
                    u.correo,
                    COALESCE(SUM(dp.cantidad), 0) AS articulos
                FROM pedidos p
                INNER JOIN usuarios u
                    ON p.id_usuario = u.id_usuario
                LEFT JOIN detalle_pedido dp
                    ON p.id_pedido = dp.id_pedido
                WHERE p.estado = %s
                GROUP BY 
                    p.id_pedido,
                    p.fecha,
                    p.estado,
                    p.total,
                    u.nombre,
                    u.correo
                ORDER BY p.fecha DESC
            """, (estado_filtro,))

        pedidos = cursor.fetchall()

        for pedido in pedidos:
            pedido["total_formateado"] = f"${pedido['total']:,.2f} MXN"

            if pedido["fecha"]:
                pedido["fecha_formateada"] = pedido["fecha"].strftime("%d/%m/%Y %H:%M")
            else:
                pedido["fecha_formateada"] = "Sin fecha"

    except Exception as error:
        print("Error al obtener pedidos:", error)

    finally:
        if cursor:
            cursor.close()
        if conexion:
            conexion.close()

    return render_template(
        "admin_pedidos.html",
        pedidos=pedidos,
        estado_filtro=estado_filtro,
        estados_validos=estados_validos
    )


@app.route("/admin/pedidos/<int:id_pedido>")
@requiere_admin
def admin_detalle_pedido(id_pedido):
    pedido = None
    detalles = []

    conexion = None
    cursor = None

    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            SELECT 
                p.id_pedido,
                p.fecha,
                p.estado,
                p.total,
                u.nombre AS cliente,
                u.correo,
                u.telefono
            FROM pedidos p
            INNER JOIN usuarios u
                ON p.id_usuario = u.id_usuario
            WHERE p.id_pedido = %s
        """, (id_pedido,))

        pedido = cursor.fetchone()

        if pedido:
            pedido["total_formateado"] = f"${pedido['total']:,.2f} MXN"

            if pedido["fecha"]:
                pedido["fecha_formateada"] = pedido["fecha"].strftime("%d/%m/%Y %H:%M")
            else:
                pedido["fecha_formateada"] = "Sin fecha"

            cursor.execute("""
                SELECT
                    dp.id_producto,
                    pr.nombre AS producto,
                    pr.imagen,
                    c.nombre AS color,
                    c.codigo_hex,
                    dp.cantidad,
                    dp.precio_unitario,
                    dp.subtotal
                FROM detalle_pedido dp
                INNER JOIN productos pr
                    ON dp.id_producto = pr.id_producto
                INNER JOIN colores c
                    ON dp.id_color = c.id_color
                WHERE dp.id_pedido = %s
                ORDER BY pr.nombre ASC
            """, (id_pedido,))

            detalles = cursor.fetchall()

            for detalle in detalles:
                detalle["precio_unitario_formateado"] = f"${detalle['precio_unitario']:,.2f} MXN"
                detalle["subtotal_formateado"] = f"${detalle['subtotal']:,.2f} MXN"

    except Exception as error:
        print("Error al obtener detalle del pedido:", error)

    finally:
        if cursor:
            cursor.close()
        if conexion:
            conexion.close()

    return render_template(
        "admin_detalle_pedido.html",
        pedido=pedido,
        detalles=detalles
    )


@app.route("/admin/pedidos/<int:id_pedido>/estado", methods=["POST"])
@requiere_admin
def admin_cambiar_estado_pedido(id_pedido):
    nuevo_estado = request.form.get("estado")

    estados_validos = ["Pendiente", "Pagado", "Enviado", "Cancelado"]

    if nuevo_estado not in estados_validos:
        return redirect(url_for("admin_detalle_pedido", id_pedido=id_pedido))

    conexion = None
    cursor = None

    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            UPDATE pedidos
            SET estado = %s
            WHERE id_pedido = %s
        """, (nuevo_estado, id_pedido))

        conexion.commit()

    except Exception as error:
        if conexion:
            conexion.rollback()

        print("Error al cambiar estado del pedido:", error)

    finally:
        if cursor:
            cursor.close()
        if conexion:
            conexion.close()

    return redirect(url_for("admin_detalle_pedido", id_pedido=id_pedido))


@app.route("/admin/nuevo-admin", methods=["GET", "POST"])
@requiere_admin
def admin_nuevo_admin():
    mensaje = None
    exito = None

    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        correo = request.form.get("correo", "").strip().lower()
        telefono = request.form.get("telefono", "").strip()
        contrasena = request.form.get("contrasena", "")
        confirmar_contrasena = request.form.get("confirmar_contrasena", "")

        if not nombre or not correo or not contrasena:
            mensaje = "Completa los campos obligatorios."
            return render_template("admin_nuevo_admin.html", mensaje=mensaje, exito=exito)

        if contrasena != confirmar_contrasena:
            mensaje = "Las contraseñas no coinciden."
            return render_template("admin_nuevo_admin.html", mensaje=mensaje, exito=exito)

        conexion = None
        cursor = None

        try:
            conexion = obtener_conexion()
            cursor = conexion.cursor(cursor_factory=RealDictCursor)

            cursor.execute("""
                SELECT id_usuario
                FROM usuarios
                WHERE correo = %s
            """, (correo,))

            usuario_existente = cursor.fetchone()

            if usuario_existente:
                mensaje = "Ese correo ya está registrado."
                return render_template("admin_nuevo_admin.html", mensaje=mensaje, exito=exito)

            cursor.execute("""
                SELECT id_rol
                FROM roles
                WHERE nombre = 'Administrador'
            """)

            rol_admin = cursor.fetchone()

            if not rol_admin:
                mensaje = "No existe el rol Administrador en la base de datos."
                return render_template("admin_nuevo_admin.html", mensaje=mensaje, exito=exito)

            contrasena_segura = generate_password_hash(contrasena)

            cursor.execute("""
                INSERT INTO usuarios(nombre, correo, telefono, contrasena, id_rol)
                VALUES (%s, %s, %s, %s, %s)
            """, (
                nombre,
                correo,
                telefono,
                contrasena_segura,
                rol_admin["id_rol"]
            ))

            conexion.commit()

            exito = "Administrador creado correctamente."

        except Exception as error:
            if conexion:
                conexion.rollback()

            mensaje = "Error al crear administrador: " + str(error)

        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    return render_template("admin_nuevo_admin.html", mensaje=mensaje, exito=exito)


@app.route("/admin/administradores")
@requiere_admin
def admin_administradores():
    administradores = []

    conexion = None
    cursor = None

    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            SELECT 
                u.id_usuario,
                u.nombre,
                u.correo,
                u.telefono,
                r.nombre AS rol
            FROM usuarios u
            INNER JOIN roles r
                ON u.id_rol = r.id_rol
            WHERE r.nombre = 'Administrador'
            ORDER BY u.id_usuario ASC
        """)

        administradores = cursor.fetchall()

    except Exception as error:
        print("Error al obtener administradores:", error)

    finally:
        if cursor:
            cursor.close()
        if conexion:
            conexion.close()

    return render_template(
        "admin_administradores.html",
        administradores=administradores
    )


@app.route("/admin/productos")
@requiere_admin
def admin_productos():
    productos = []

    conexion = None
    cursor = None

    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            SELECT 
                p.id_producto,
                p.nombre,
                p.descripcion,
                p.precio,
                p.stock,
                p.imagen,
                c.nombre AS categoria
            FROM productos p
            INNER JOIN categorias c
                ON p.id_categoria = c.id_categoria
            ORDER BY p.id_producto ASC
        """)

        productos = cursor.fetchall()

        for producto in productos:
            producto["precio_formateado"] = f"${producto['precio']:,.2f} MXN"

    except Exception as error:
        print("Error al obtener productos admin:", error)

    finally:
        if cursor:
            cursor.close()
        if conexion:
            conexion.close()

    return render_template("admin_productos.html", productos=productos)



@app.route("/admin/productos/nuevo", methods=["GET", "POST"])
@requiere_admin
def admin_nuevo_producto():
    mensaje = None
    exito = None
    categorias = []

    conexion = None
    cursor = None

    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            SELECT id_categoria, nombre
            FROM categorias
            ORDER BY id_categoria ASC
        """)
        categorias = cursor.fetchall()

        if request.method == "POST":
            nombre = request.form.get("nombre", "").strip()
            descripcion = request.form.get("descripcion", "").strip()
            precio_texto = request.form.get("precio", "").strip()
            stock_texto = request.form.get("stock", "").strip()
            imagen = request.form.get("imagen", "").strip()
            id_categoria = request.form.get("id_categoria", "").strip()

            if not nombre or not descripcion or not precio_texto or not stock_texto or not id_categoria:
                mensaje = "Completa todos los campos obligatorios."
                return render_template(
                    "admin_nuevo_producto.html",
                    mensaje=mensaje,
                    exito=exito,
                    categorias=categorias
                )

            try:
                precio = Decimal(precio_texto)
                stock = int(stock_texto)
                id_categoria = int(id_categoria)
            except (InvalidOperation, ValueError):
                mensaje = "El precio, stock o categoría no tienen un formato válido."
                return render_template(
                    "admin_nuevo_producto.html",
                    mensaje=mensaje,
                    exito=exito,
                    categorias=categorias
                )

            if precio < 0:
                mensaje = "El precio no puede ser negativo."
                return render_template(
                    "admin_nuevo_producto.html",
                    mensaje=mensaje,
                    exito=exito,
                    categorias=categorias
                )

            if stock < 0:
                mensaje = "El stock no puede ser negativo."
                return render_template(
                    "admin_nuevo_producto.html",
                    mensaje=mensaje,
                    exito=exito,
                    categorias=categorias
                )

            cursor.execute("""
                INSERT INTO productos(nombre, descripcion, precio, stock, imagen, id_categoria)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (
                nombre,
                descripcion,
                precio,
                stock,
                imagen,
                id_categoria
            ))

            conexion.commit()

            exito = "Producto creado correctamente."

    except Exception as error:
        if conexion:
            conexion.rollback()

        mensaje = "Error al crear producto: " + str(error)

    finally:
        if cursor:
            cursor.close()
        if conexion:
            conexion.close()

    return render_template(
        "admin_nuevo_producto.html",
        mensaje=mensaje,
        exito=exito,
        categorias=categorias
    )


@app.route("/admin/productos/<int:id_producto>/editar", methods=["GET", "POST"])
@requiere_admin
def admin_editar_producto(id_producto):
    mensaje = None
    exito = None
    producto = None
    categorias = []

    conexion = None
    cursor = None

    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            SELECT id_categoria, nombre
            FROM categorias
            ORDER BY id_categoria ASC
        """)
        categorias = cursor.fetchall()

        cursor.execute("""
            SELECT 
                id_producto,
                nombre,
                descripcion,
                precio,
                stock,
                imagen,
                id_categoria
            FROM productos
            WHERE id_producto = %s
        """, (id_producto,))

        producto = cursor.fetchone()

        if not producto:
            return render_template(
                "admin_editar_producto.html",
                producto=None,
                categorias=categorias,
                mensaje="Producto no encontrado.",
                exito=None
            )

        if request.method == "POST":
            nombre = request.form.get("nombre", "").strip()
            descripcion = request.form.get("descripcion", "").strip()
            precio_texto = request.form.get("precio", "").strip()
            stock_texto = request.form.get("stock", "").strip()
            imagen = request.form.get("imagen", "").strip()
            id_categoria = request.form.get("id_categoria", "").strip()

            if not nombre or not descripcion or not precio_texto or not stock_texto or not id_categoria:
                mensaje = "Completa todos los campos obligatorios."
            else:
                try:
                    precio = Decimal(precio_texto)
                    stock = int(stock_texto)
                    id_categoria = int(id_categoria)

                    if precio < 0:
                        mensaje = "El precio no puede ser negativo."
                    elif stock < 0:
                        mensaje = "El stock no puede ser negativo."
                    else:
                        cursor.execute("""
                            UPDATE productos
                            SET 
                                nombre = %s,
                                descripcion = %s,
                                precio = %s,
                                stock = %s,
                                imagen = %s,
                                id_categoria = %s
                            WHERE id_producto = %s
                        """, (
                            nombre,
                            descripcion,
                            precio,
                            stock,
                            imagen,
                            id_categoria,
                            id_producto
                        ))

                        conexion.commit()

                        exito = "Producto actualizado correctamente."

                        cursor.execute("""
                            SELECT 
                                id_producto,
                                nombre,
                                descripcion,
                                precio,
                                stock,
                                imagen,
                                id_categoria
                            FROM productos
                            WHERE id_producto = %s
                        """, (id_producto,))

                        producto = cursor.fetchone()

                except (InvalidOperation, ValueError):
                    mensaje = "El precio, stock o categoría no tienen un formato válido."

    except Exception as error:
        if conexion:
            conexion.rollback()

        mensaje = "Error al editar producto: " + str(error)

    finally:
        if cursor:
            cursor.close()
        if conexion:
            conexion.close()

    return render_template(
        "admin_editar_producto.html",
        producto=producto,
        categorias=categorias,
        mensaje=mensaje,
        exito=exito
    )


@app.route("/admin/colores")
@requiere_admin
def admin_colores():
    colores = []

    conexion = None
    cursor = None

    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            SELECT 
                id_color,
                nombre,
                codigo_hex,
                descripcion
            FROM colores
            ORDER BY id_color ASC
        """)

        colores = cursor.fetchall()

    except Exception as error:
        print("Error al obtener colores admin:", error)

    finally:
        if cursor:
            cursor.close()
        if conexion:
            conexion.close()

    return render_template("admin_colores.html", colores=colores)


@app.route("/admin/colores/nuevo", methods=["GET", "POST"])
@requiere_admin
def admin_nuevo_color():
    mensaje = None
    exito = None

    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        codigo_hex = request.form.get("codigo_hex", "").strip().upper()
        descripcion = request.form.get("descripcion", "").strip()

        if not nombre or not codigo_hex:
            mensaje = "Completa el nombre y el código HEX."
            return render_template("admin_nuevo_color.html", mensaje=mensaje, exito=exito)

        if not re.fullmatch(r"#[0-9A-F]{6}", codigo_hex):
            mensaje = "El código HEX debe tener formato válido. Ejemplo: #F8F8F2"
            return render_template("admin_nuevo_color.html", mensaje=mensaje, exito=exito)

        conexion = None
        cursor = None

        try:
            conexion = obtener_conexion()
            cursor = conexion.cursor(cursor_factory=RealDictCursor)

            cursor.execute("""
                SELECT id_color
                FROM colores
                WHERE codigo_hex = %s OR LOWER(nombre) = LOWER(%s)
            """, (codigo_hex, nombre))

            color_existente = cursor.fetchone()

            if color_existente:
                mensaje = "Ya existe un color con ese nombre o código HEX."
                return render_template("admin_nuevo_color.html", mensaje=mensaje, exito=exito)

            cursor.execute("""
                INSERT INTO colores(nombre, codigo_hex, descripcion)
                VALUES (%s, %s, %s)
            """, (
                nombre,
                codigo_hex,
                descripcion
            ))

            conexion.commit()

            exito = "Color creado correctamente."

        except Exception as error:
            if conexion:
                conexion.rollback()

            mensaje = "Error al crear color: " + str(error)

        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    return render_template("admin_nuevo_color.html", mensaje=mensaje, exito=exito)




@app.route("/admin/colores/<int:id_color>/editar", methods=["GET", "POST"])
@requiere_admin
def admin_editar_color(id_color):
    mensaje = None
    exito = None
    color = None

    conexion = None
    cursor = None

    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            SELECT 
                id_color,
                nombre,
                codigo_hex,
                descripcion
            FROM colores
            WHERE id_color = %s
        """, (id_color,))

        color = cursor.fetchone()

        if not color:
            return render_template(
                "admin_editar_color.html",
                color=None,
                mensaje="Color no encontrado.",
                exito=None
            )

        if request.method == "POST":
            nombre = request.form.get("nombre", "").strip()
            codigo_hex = request.form.get("codigo_hex", "").strip().upper()
            descripcion = request.form.get("descripcion", "").strip()

            if not nombre or not codigo_hex:
                mensaje = "Completa el nombre y el código HEX."

            elif not re.fullmatch(r"#[0-9A-F]{6}", codigo_hex):
                mensaje = "El código HEX debe tener formato válido. Ejemplo: #F8F8F2"

            else:
                cursor.execute("""
                    SELECT id_color
                    FROM colores
                    WHERE (codigo_hex = %s OR LOWER(nombre) = LOWER(%s))
                    AND id_color <> %s
                """, (codigo_hex, nombre, id_color))

                color_existente = cursor.fetchone()

                if color_existente:
                    mensaje = "Ya existe otro color con ese nombre o código HEX."
                else:
                    cursor.execute("""
                        UPDATE colores
                        SET 
                            nombre = %s,
                            codigo_hex = %s,
                            descripcion = %s
                        WHERE id_color = %s
                    """, (
                        nombre,
                        codigo_hex,
                        descripcion,
                        id_color
                    ))

                    conexion.commit()

                    exito = "Color actualizado correctamente."

                    cursor.execute("""
                        SELECT 
                            id_color,
                            nombre,
                            codigo_hex,
                            descripcion
                        FROM colores
                        WHERE id_color = %s
                    """, (id_color,))

                    color = cursor.fetchone()

    except Exception as error:
        if conexion:
            conexion.rollback()

        mensaje = "Error al editar color: " + str(error)

    finally:
        if cursor:
            cursor.close()
        if conexion:
            conexion.close()

    return render_template(
        "admin_editar_color.html",
        color=color,
        mensaje=mensaje,
        exito=exito
    )

if __name__ == "__main__":
    app.run(debug=True)