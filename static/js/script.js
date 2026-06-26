document.addEventListener("DOMContentLoaded", function () {
    iniciarBuscador();
    iniciarContadorCarrito();
    iniciarCantidadProducto();
    iniciarSelectorColores();
    iniciarAgregarCarrito();
    iniciarPaginaCarrito();
});


function iniciarBuscador() {
    const buscador = document.getElementById("buscador-productos");
    const tarjetas = document.querySelectorAll(".tarjeta-producto");
    const catalogo = document.querySelector(".catalogo-productos");

    if (!buscador || tarjetas.length === 0 || !catalogo) {
        return;
    }

    const mensajeNoEncontrado = document.createElement("p");
    mensajeNoEncontrado.textContent = "No se encontraron productos con esa búsqueda.";
    mensajeNoEncontrado.classList.add("mensaje-vacio");
    mensajeNoEncontrado.style.display = "none";

    catalogo.appendChild(mensajeNoEncontrado);

    buscador.addEventListener("input", function () {
        const textoBusqueda = buscador.value.toLowerCase().trim();
        let productosVisibles = 0;

        tarjetas.forEach(function (tarjeta) {
            const textoTarjeta = tarjeta.textContent.toLowerCase();

            if (textoTarjeta.includes(textoBusqueda)) {
                tarjeta.style.display = "block";
                productosVisibles++;
            } else {
                tarjeta.style.display = "none";
            }
        });

        mensajeNoEncontrado.style.display =
            productosVisibles === 0 ? "block" : "none";
    });
}


function iniciarCantidadProducto() {
    const btnRestar = document.querySelector(".btn-restar");
    const btnSumar = document.querySelector(".btn-sumar");
    const cantidadTexto = document.getElementById("cantidad-producto");
    const btnAgregar = document.querySelector(".btn-agregar-carrito");

    if (!btnRestar || !btnSumar || !cantidadTexto || !btnAgregar) {
        return;
    }

    const stock = Number(btnAgregar.dataset.stock);
    let cantidad = 1;

    btnSumar.addEventListener("click", function () {
        if (cantidad < stock) {
            cantidad++;
            cantidadTexto.textContent = cantidad;
        } else {
            mostrarNotificacion("No hay más stock disponible.");
        }
    });

    btnRestar.addEventListener("click", function () {
        if (cantidad > 1) {
            cantidad--;
            cantidadTexto.textContent = cantidad;
        }
    });
}

function iniciarSelectorColores() {
    const botonesColor = document.querySelectorAll(".color-opcion");
    const textoColor = document.getElementById("color-seleccionado-texto");

    if (botonesColor.length === 0 || !textoColor) {
        return;
    }

    botonesColor.forEach(function (boton) {
        const circulo = boton.querySelector(".color-circulo");

        if (circulo) {
            circulo.style.backgroundColor = boton.dataset.hex;
        }

        boton.addEventListener("click", function () {
            botonesColor.forEach(function (otroBoton) {
                otroBoton.classList.remove("activo");
            });

            boton.classList.add("activo");

            textoColor.textContent = "Color seleccionado: " + boton.dataset.nombre;
        });
    });
}


function iniciarAgregarCarrito() {
    const btnAgregar = document.querySelector(".btn-agregar-carrito");
    const cantidadTexto = document.getElementById("cantidad-producto");

    if (!btnAgregar || !cantidadTexto) {
        return;
    }

    btnAgregar.addEventListener("click", function () {
        const colorSeleccionado = document.querySelector(".color-opcion.activo");

        if (!colorSeleccionado) {
            mostrarNotificacion("Selecciona un color antes de agregar al carrito.");
            return;
        }

        const producto = {
            id: btnAgregar.dataset.id,
            nombre: btnAgregar.dataset.nombre,
            precio: Number(btnAgregar.dataset.precio),
            stock: Number(btnAgregar.dataset.stock),
            cantidad: Number(cantidadTexto.textContent),
            imagen: btnAgregar.dataset.imagen,
            id_color: colorSeleccionado.dataset.id,
            color_nombre: colorSeleccionado.dataset.nombre,
            color_hex: colorSeleccionado.dataset.hex
        };

        let carrito = obtenerCarrito();

        const productoExistente = carrito.find(function (item) {
            return item.id === producto.id && item.id_color === producto.id_color;
        });

        if (productoExistente) {
            const nuevaCantidad = productoExistente.cantidad + producto.cantidad;

            if (nuevaCantidad <= producto.stock) {
                productoExistente.cantidad = nuevaCantidad;
            } else {
                productoExistente.cantidad = producto.stock;
                mostrarNotificacion("Se alcanzó el stock máximo disponible.");
            }
        } else {
            carrito.push(producto);
        }

        guardarCarrito(carrito);
        actualizarContadorCarrito();

        mostrarNotificacion("Producto agregado al carrito.");
    });
}


function iniciarPaginaCarrito() {
    const listaCarrito = document.getElementById("lista-carrito");

    if (!listaCarrito) {
        return;
    }

    renderizarCarrito();

    const btnVaciar = document.getElementById("btn-vaciar-carrito");
    const btnFinalizar = document.getElementById("btn-finalizar-pedido");

    btnVaciar.addEventListener("click", function () {
        localStorage.removeItem("carritoPaintingFast");
        actualizarContadorCarrito();
        renderizarCarrito();
        mostrarNotificacion("Carrito vaciado.");
    });

    btnFinalizar.addEventListener("click", finalizarPedido);
}


function renderizarCarrito() {
    const listaCarrito = document.getElementById("lista-carrito");
    const resumenProductos = document.getElementById("resumen-productos");
    const resumenTotal = document.getElementById("resumen-total");

    if (!listaCarrito || !resumenProductos || !resumenTotal) {
        return;
    }

    const carrito = obtenerCarrito();

    listaCarrito.innerHTML = "";

    if (carrito.length === 0) {
        listaCarrito.innerHTML = `
            <div class="carrito-vacio">
                <h2>Tu carrito está vacío</h2>
                <p>Agrega productos desde el catálogo para verlos aquí.</p>
                <a href="/#productos">Ver productos</a>
            </div>
        `;

        resumenProductos.textContent = "0";
        resumenTotal.textContent = "$0.00 MXN";
        return;
    }

    let total = 0;
    let totalProductos = 0;

    carrito.forEach(function (producto) {
        const subtotal = producto.precio * producto.cantidad;

        total += subtotal;
        totalProductos += producto.cantidad;

        const item = document.createElement("article");
        item.classList.add("item-carrito");

        item.innerHTML = `
            <div class="item-imagen">
                ${
                    producto.imagen
                        ? `<img src="/static/img/${producto.imagen}" alt="${producto.nombre}" class="item-img-real">`
                        : `<div class="item-placeholder">PF</div>`
                }
            </div>

            <div class="item-info">
                <h3>${producto.nombre}</h3>

                <p class="item-color">
                    <span class="item-color-muestra" style="background-color: ${producto.color_hex};"></span>
                    Color: <strong>${producto.color_nombre}</strong>
                </p>

                <p>Precio unitario: ${formatearPrecio(producto.precio)}</p>
                <p>Subtotal: <strong>${formatearPrecio(subtotal)}</strong></p>
            </div>

            <div class="item-cantidad">
                <button type="button" onclick="cambiarCantidadCarrito('${producto.id}', '${producto.id_color}', -1)">-</button>
                <span>${producto.cantidad}</span>
                <button type="button" onclick="cambiarCantidadCarrito('${producto.id}', '${producto.id_color}', 1)">+</button>
            </div>

            <button type="button" class="btn-eliminar" onclick="eliminarProductoCarrito('${producto.id}', '${producto.id_color}')">
                Eliminar
            </button>
        `;

        listaCarrito.appendChild(item);
    });

    resumenProductos.textContent = totalProductos;
    resumenTotal.textContent = formatearPrecio(total);
}


function cambiarCantidadCarrito(idProducto, idColor, cambio) {
    let carrito = obtenerCarrito();

    carrito = carrito.map(function (producto) {
        if (producto.id === idProducto && producto.id_color === idColor) {
            const nuevaCantidad = producto.cantidad + cambio;

            if (nuevaCantidad >= 1 && nuevaCantidad <= producto.stock) {
                producto.cantidad = nuevaCantidad;
            }

            if (nuevaCantidad > producto.stock) {
                mostrarNotificacion("No hay más stock disponible.");
            }
        }

        return producto;
    });

    guardarCarrito(carrito);
    actualizarContadorCarrito();
    renderizarCarrito();
}



function eliminarProductoCarrito(idProducto, idColor) {
    let carrito = obtenerCarrito();

    carrito = carrito.filter(function (producto) {
        return !(producto.id === idProducto && producto.id_color === idColor);
    });

    guardarCarrito(carrito);
    actualizarContadorCarrito();
    renderizarCarrito();
    mostrarNotificacion("Producto eliminado.");
}


function finalizarPedido() {
    const carrito = obtenerCarrito();

    if (carrito.length === 0) {
        mostrarNotificacion("El carrito está vacío.");
        return;
    }

    const btnFinalizar = document.getElementById("btn-finalizar-pedido");

    btnFinalizar.disabled = true;
    btnFinalizar.textContent = "Guardando pedido...";

    fetch("/finalizar_pedido", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            carrito: carrito
        })
    })
        .then(function (respuesta) {
            return respuesta.json().then(function (datos) {
                return {
                    status: respuesta.status,
                    datos: datos
                };
            });
        })
        .then(function (respuesta) {
            if (respuesta.status === 401) {
                mostrarNotificacion(respuesta.datos.mensaje);

                setTimeout(function () {
                    window.location.href = "/login";
                }, 1300);

                return;
            }

            if (respuesta.datos.ok) {
                localStorage.removeItem("carritoPaintingFast");
                actualizarContadorCarrito();
                renderizarCarrito();

                mostrarNotificacion("Pedido guardado correctamente. Pedido #" + respuesta.datos.id_pedido);
            } else {
                mostrarNotificacion(respuesta.datos.mensaje);
            }
        })
        .catch(function () {
            mostrarNotificacion("Error al guardar el pedido.");
        })
        .finally(function () {
            btnFinalizar.disabled = false;
            btnFinalizar.textContent = "Finalizar pedido";
        });
}


function obtenerCarrito() {
    const carritoGuardado = localStorage.getItem("carritoPaintingFast");

    if (carritoGuardado) {
        return JSON.parse(carritoGuardado);
    }

    return [];
}


function guardarCarrito(carrito) {
    localStorage.setItem("carritoPaintingFast", JSON.stringify(carrito));
}


function iniciarContadorCarrito() {
    actualizarContadorCarrito();
}


function actualizarContadorCarrito() {
    const contador = document.getElementById("contador-carrito");

    if (!contador) {
        return;
    }

    const carrito = obtenerCarrito();

    const totalProductos = carrito.reduce(function (total, producto) {
        return total + producto.cantidad;
    }, 0);

    contador.textContent = totalProductos;
}


function formatearPrecio(precio) {
    return "$" + Number(precio).toLocaleString("es-MX", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    }) + " MXN";
}


function mostrarNotificacion(mensaje) {
    let notificacion = document.querySelector(".notificacion-carrito");

    if (!notificacion) {
        notificacion = document.createElement("div");
        notificacion.classList.add("notificacion-carrito");
        document.body.appendChild(notificacion);
    }

    notificacion.textContent = mensaje;
    notificacion.classList.add("mostrar");

    setTimeout(function () {
        notificacion.classList.remove("mostrar");
    }, 2500);
}