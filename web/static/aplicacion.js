"use strict";
/* GestiTaller · interfaz web.
 * Usa los mismos endpoints REST que la documentación de la API. El token JWT
 * se guarda en sessionStorage y se envía en la cabecera Authorization. */

const $ = (id) => document.getElementById(id);
const euros = new Intl.NumberFormat("es-ES", { style: "currency", currency: "EUR" });
const enteros = new Intl.NumberFormat("es-ES");
const e = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const fecha = (iso) => (iso ? new Date(iso).toLocaleString("es-ES", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }) : "—");

const ESTADOS = ["RECIBIDA", "EN_DIAGNOSTICO", "EN_REPARACION", "FINALIZADA", "ENTREGADA"];
const NOMBRE_ESTADO = { RECIBIDA: "Recibida", EN_DIAGNOSTICO: "En diagnóstico", EN_REPARACION: "En reparación", FINALIZADA: "Finalizada", ENTREGADA: "Entregada" };
const COLOR_ESTADO = { RECIBIDA: "#5a6f95", EN_DIAGNOSTICO: "#c98a00", EN_REPARACION: "#d9622b", FINALIZADA: "#1b9566", ENTREGADA: "#8995a7" };
const SIGUIENTES = { RECIBIDA: ["EN_DIAGNOSTICO"], EN_DIAGNOSTICO: ["EN_REPARACION"], EN_REPARACION: ["FINALIZADA", "EN_DIAGNOSTICO"], FINALIZADA: ["ENTREGADA"], ENTREGADA: [] };
const ACCION_ESTADO = { EN_DIAGNOSTICO: "Empezar diagnóstico", EN_REPARACION: "Empezar reparación", FINALIZADA: "Finalizar reparación", ENTREGADA: "Entregar vehículo" };
const NOMBRE_ROL = { ADMINISTRADOR: "Administrador", RECEPCIONISTA: "Recepción", MECANICO: "Mecánico", CLIENTE: "Cliente" };
const ABIERTA = (o) => ["RECIBIDA", "EN_DIAGNOSTICO", "EN_REPARACION"].includes(o.estado);

/* ---------- Iconos (trazos propios, 24x24) ---------- */
const ICONOS = {
  llave: '<circle cx="15.5" cy="8.5" r="4.8"/><path d="M15.5 3.7v4.8h4.8"/><path d="M12 12 4.5 19.5"/>',
  panel: '<rect x="3" y="3" width="7" height="9" rx="1.5"/><rect x="14" y="3" width="7" height="5" rx="1.5"/><rect x="14" y="12" width="7" height="9" rx="1.5"/><rect x="3" y="16" width="7" height="5" rx="1.5"/>',
  usuarios: '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c.8-3.6 3.4-5.5 6.5-5.5s5.7 1.9 6.5 5.5"/><path d="M16 4.6a3.5 3.5 0 0 1 0 6.8M18 14.8c1.9.6 3.1 2.4 3.5 5.2"/>',
  coche: '<path d="M5 16.5H3.5v-4l2-5.2A2 2 0 0 1 7.4 6h9.2a2 2 0 0 1 1.9 1.3l2 5.2v4H19"/><path d="M3.5 12.5h17"/><circle cx="7.5" cy="16.5" r="2"/><circle cx="16.5" cy="16.5" r="2"/><path d="M9.5 16.5h5"/>',
  orden: '<rect x="5" y="4" width="14" height="17" rx="2"/><path d="M9 4V3h6v1"/><path d="M8.5 10h7M8.5 13.5h7M8.5 17h4"/>',
  pieza: '<circle cx="12" cy="12" r="3"/><path d="M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3M5.3 5.3l2.1 2.1M16.6 16.6l2.1 2.1M5.3 18.7l2.1-2.1M16.6 7.4l2.1-2.1"/>',
  documento: '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M9 13h6M9 17h6"/>',
  salir: '<path d="M15 4h3a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-3"/><path d="M10 16l-4-4 4-4M6 12h10"/>',
  cerrar: '<path d="M6 6l12 12M18 6 6 18"/>',
  buscar: '<circle cx="11" cy="11" r="6.5"/><path d="m20 20-4.2-4.2"/>',
  mas: '<path d="M12 5v14M5 12h14"/>',
  euro: '<path d="M17.5 6.5A7 7 0 1 0 17.5 17.5"/><path d="M4 10h9M4 14h9"/>',
  reloj: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
  check: '<circle cx="12" cy="12" r="8.5"/><path d="m8.5 12.2 2.4 2.3 4.6-4.8"/>',
  alerta: '<path d="M12 4 2.8 19.5h18.4z"/><path d="M12 10v4M12 17h.01"/>',
  tablero: '<rect x="3" y="4" width="5" height="16" rx="1.2"/><rect x="10" y="4" width="5" height="11" rx="1.2"/><rect x="17" y="4" width="4" height="7" rx="1.2"/>',
  lista: '<path d="M9 6h11M9 12h11M9 18h11"/><circle cx="4.5" cy="6" r="1"/><circle cx="4.5" cy="12" r="1"/><circle cx="4.5" cy="18" r="1"/>',
  historial: '<path d="M3.5 12a8.5 8.5 0 1 0 2.5-6"/><path d="M3.5 4v4.5H8"/><path d="M12 8v4l2.5 2"/>',
  basura: '<path d="M4 7h16M10 11v6M14 11v6"/><path d="M6 7l1 13h10l1-13M9 7V4h6v3"/>',
  editar: '<path d="M4 20h4L19 9l-4-4L4 16z"/><path d="m13.5 6.5 4 4"/>',
  persona: '<circle cx="12" cy="8" r="4"/><path d="M4 20.5c1-4 4.2-6 8-6s7 2 8 6"/>',
  mano: '<circle cx="15.5" cy="8.5" r="4.8"/><path d="M15.5 3.7v4.8h4.8"/><path d="M12 12 4.5 19.5"/>',
  caja: '<path d="M3.5 7.5 12 3l8.5 4.5v9L12 21l-8.5-4.5z"/><path d="M3.5 7.5 12 12l8.5-4.5M12 12v9"/>',
  info: '<circle cx="12" cy="12" r="8.5"/><path d="M12 11v5M12 8h.01"/>',
};
const icono = (n) => `<svg class="i" viewBox="0 0 24 24" aria-hidden="true">${ICONOS[n] || ""}</svg>`;
const pintarIconos = (raiz = document) => raiz.querySelectorAll("[data-icono]").forEach((el) => {
  if (!el.dataset.pintado) { el.insertAdjacentHTML("afterbegin", icono(el.dataset.icono)); el.dataset.pintado = "1"; }
});

/* ---------- Matrícula con la franja azul de la UE ---------- */
const ESTRELLAS = (() => {
  let s = "";
  for (let i = 0; i < 12; i++) {
    const a = (i / 12) * Math.PI * 2;
    s += `<circle cx="${(10 + 7 * Math.cos(a)).toFixed(2)}" cy="${(10 + 7 * Math.sin(a)).toFixed(2)}" r="1.25" fill="#ffd700"/>`;
  }
  return `<svg viewBox="0 0 20 20" aria-hidden="true">${s}</svg>`;
})();
function matricula(m, tam = "") {
  const t = String(m || "").replace(/^(\d{4})([A-Z]{3})$/, "$1 $2");
  return `<span class="matricula ${tam ? `matricula-${tam}` : ""}" aria-label="Matrícula ${e(m)}"><span class="matricula-ue">${ESTRELLAS}E</span><span class="matricula-num">${e(t)}</span></span>`;
}

/* ---------- Sesión y API ---------- */
const sesion = {
  get token() { return sessionStorage.getItem("token"); },
  get usuario() { return JSON.parse(sessionStorage.getItem("usuario") || "null"); },
  guardar(token, usuario) { sessionStorage.setItem("token", token); sessionStorage.setItem("usuario", JSON.stringify(usuario)); },
  cerrar() { sessionStorage.removeItem("token"); sessionStorage.removeItem("usuario"); },
};
const cache = { mecanicos: null };
const prefs = { vistaOrdenes: sessionStorage.getItem("vistaOrdenes") || "tablero" };
let vistaActual = null;

async function api(ruta, { metodo = "GET", datos } = {}) {
  const cabeceras = {};
  if (sesion.token) cabeceras.Authorization = `Bearer ${sesion.token}`;
  if (datos !== undefined) cabeceras["Content-Type"] = "application/json";
  const resp = await fetch(ruta, { method: metodo, headers: cabeceras, body: datos !== undefined ? JSON.stringify(datos) : undefined });
  if (resp.status === 401 && ruta !== "/auth/login") {
    cerrarSesion("Tu sesión ha caducado. Vuelve a entrar.");
    throw new Error("Sesión caducada");
  }
  if (resp.status === 204) return null;
  let cuerpo = null;
  try { cuerpo = await resp.json(); } catch (_) { /* sin cuerpo JSON */ }
  if (!resp.ok) {
    let msg = cuerpo?.error || `Error ${resp.status}`;
    const d = cuerpo?.detalles;
    if (d?.disponible !== undefined) msg += `: quedan ${d.disponible} y has pedido ${d.solicitado}`;
    else if (d?.permitidos) msg += `. Siguiente paso posible: ${d.permitidos.map((x) => NOMBRE_ESTADO[x]).join(" o ")}`;
    else if (d?.faltan) msg += `: ${d.faltan.join(", ")}`;
    throw new Error(msg);
  }
  return cuerpo;
}

function notificar(mensaje, error = false) {
  const aviso = $("aviso");
  aviso.innerHTML = `${icono(error ? "alerta" : "check")}<span>${e(mensaje)}</span>`;
  aviso.classList.toggle("error", error);
  aviso.hidden = false;
  clearTimeout(notificar.t);
  notificar.t = setTimeout(() => { aviso.hidden = true; }, 4200);
}

async function intentar(accion, exito) {
  try {
    const r = await accion();
    if (exito) notificar(exito);
    return r ?? true;
  } catch (err) {
    if (err.message !== "Sesión caducada") notificar(err.message, true);
    return false;
  }
}

const datosForm = (form) => Object.fromEntries(new FormData(form).entries());
const iniciales = (n) => String(n || "?").trim().split(/\s+/).slice(0, 2).map((p) => p[0]).join("").toUpperCase();
const avatar = (nombre, rol, tam = "") => `<span class="avatar ${tam} av-${e(rol)}">${e(iniciales(nombre))}</span>`;
const estado = (s) => `<span class="estado c-${e(s)}">${e(NOMBRE_ESTADO[s] || s)}</span>`;
const vacio = (texto, ic = "info") => `<div class="vacio">${icono(ic)}${e(texto)}</div>`;

async function mecanicos() {
  if (!cache.mecanicos) cache.mecanicos = await api("/usuarios/mecanicos");
  return cache.mecanicos;
}
function mecanico(id, conAvatar = true) {
  if (!id) return '<span class="sin-asignar">Sin asignar</span>';
  const u = sesion.usuario;
  if (u.rol === "MECANICO" && id === u.id) return `<span class="mecanico">${conAvatar ? avatar(u.nombre, "MECANICO", "avatar-sm") : ""}<span>Tú</span></span>`;
  const m = (cache.mecanicos || []).find((x) => x.id === id);
  const nombre = m ? m.nombre : `Mecánico ${id}`;
  return `<span class="mecanico">${conAvatar ? avatar(nombre, "MECANICO", "avatar-sm") : ""}<span>${e(nombre)}</span></span>`;
}

function progreso(estadoActual, compacto = false) {
  const idx = ESTADOS.indexOf(estadoActual);
  return `<ol class="progreso ${compacto ? "compacto" : ""} c-${e(estadoActual)}" aria-label="Fase: ${e(NOMBRE_ESTADO[estadoActual])}">${ESTADOS.map((s, i) =>
    `<li class="${i <= idx ? "hecho" : ""} ${i === idx ? "actual" : ""}">${NOMBRE_ESTADO[s]}</li>`).join("")}</ol>`;
}

/* ---------- Componentes de resumen ---------- */
function indicadores(items) {
  return `<div class="indicadores">${items.map(([ic, valor, texto, destacado]) => `
    <div class="indicador ${destacado ? "destacado" : ""}"><span class="indicador-icono">${icono(ic)}</span>
      <div><div class="indicador-valor">${e(valor)}</div><div class="indicador-texto">${e(texto)}</div></div></div>`).join("")}</div>`;
}

function donutEstados(ordenes, titulo = "órdenes") {
  const total = ordenes.length;
  const r = 52, c = 2 * Math.PI * r;
  let acumulado = 0;
  const arcos = ESTADOS.map((s) => {
    const n = ordenes.filter((o) => o.estado === s).length;
    if (!n) return "";
    const largo = (n / total) * c;
    const arco = `<circle cx="70" cy="70" r="${r}" fill="none" stroke="${COLOR_ESTADO[s]}" stroke-width="16" stroke-dasharray="${largo - 2} ${c - largo + 2}" stroke-dashoffset="${-acumulado}" transform="rotate(-90 70 70)"><title>${NOMBRE_ESTADO[s]}: ${n}</title></circle>`;
    acumulado += largo;
    return arco;
  }).join("");
  return `<div class="donut-caja">
    <svg class="donut" viewBox="0 0 140 140" role="img" aria-label="Reparto de ${titulo} por estado">
      <circle cx="70" cy="70" r="${r}" fill="none" stroke="#eef1f5" stroke-width="16"/>${arcos}
      <text x="70" y="72" text-anchor="middle" class="donut-centro">${total}</text>
      <text x="70" y="91" text-anchor="middle" class="donut-sub">${titulo}</text></svg>
    <ul class="leyenda">${ESTADOS.map((s) => `<li>${estado(s)}<strong>${ordenes.filter((o) => o.estado === s).length}</strong></li>`).join("")}</ul></div>`;
}

function cargaMecanicos(ordenes) {
  const abiertas = ordenes.filter(ABIERTA);
  const filas = (cache.mecanicos || []).map((m) => {
    const suyas = abiertas.filter((o) => o.id_mecanico === m.id);
    return { m, suyas };
  }).sort((a, b) => b.suyas.length - a.suyas.length);
  if (!filas.length) return vacio("Todavía no hay mecánicos. El administrador puede crearlos en Usuarios.", "persona");
  const max = Math.max(1, ...filas.map((f) => f.suyas.length));
  return `<div class="barras">${filas.map(({ m, suyas }) => `
    <div class="barra-fila"><span class="mecanico">${avatar(m.nombre, "MECANICO", "avatar-sm")}<span>${e(m.nombre)}</span></span>
      <div class="barra" title="${suyas.length} órdenes abiertas">${["RECIBIDA", "EN_DIAGNOSTICO", "EN_REPARACION"].map((s) => {
        const n = suyas.filter((o) => o.estado === s).length;
        return n ? `<span style="width:${(n / max) * 100}%; --c:${COLOR_ESTADO[s]}"></span>` : "";
      }).join("")}</div><strong class="num">${suyas.length}</strong></div>`).join("")}</div>`;
}

function listaOrdenes(ordenes, textoVacio) {
  if (!ordenes.length) return vacio(textoVacio, "check");
  return `<div class="lista">${ordenes.map((o) => `
    <button type="button" class="lista-fila" data-orden="${o.id}">${matricula(o.matricula)}
      <span class="lista-fila-texto"><strong>${e(o.averia)}</strong><span>Orden ${o.id} · ${fecha(o.fecha_entrada)}</span></span>
      ${estado(o.estado)}</button>`).join("")}</div>`;
}

function enlazarOrdenes(raiz) {
  raiz.querySelectorAll("[data-orden]").forEach((el) => el.addEventListener("click", () => abrirOrden(Number(el.dataset.orden))));
}

function panel(titulo, sub, cuerpo, extra = "") {
  return `<section class="panel"><div class="panel-cabeza"><div><h2>${e(titulo)}</h2>${sub ? `<p>${e(sub)}</p>` : ""}</div>${extra}</div>${cuerpo}</section>`;
}

/* ================= VISTAS ================= */

async function vistaResumen(el) {
  const rol = sesion.usuario.rol;
  if (rol === "ADMINISTRADOR") {
    const [usuarios, piezas, ordenes] = await Promise.all([api("/usuarios"), api("/piezas"), api("/ordenes"), mecanicos()]);
    const entregadas = ordenes.filter((o) => o.estado === "ENTREGADA");
    const facturado = entregadas.reduce((s, o) => s + o.importe.total, 0);
    const pocoStock = piezas.filter((p) => p.stock <= 2).sort((a, b) => a.stock - b.stock);
    el.innerHTML = indicadores([
      ["euro", euros.format(facturado), `facturado en ${entregadas.length} entregas`, true],
      ["orden", ordenes.filter(ABIERTA).length, "órdenes abiertas"],
      ["usuarios", usuarios.length, "usuarios con acceso"],
      ["caja", pocoStock.length, "piezas con 2 o menos unidades"],
    ]) + `<div class="rejilla r-2">
      ${panel("Órdenes por estado", "Todas las órdenes registradas", donutEstados(ordenes))}
      ${panel("Carga de trabajo", "Órdenes abiertas de cada mecánico", cargaMecanicos(ordenes))}
      ${panel("Reponer piezas", "Piezas que se están agotando", pocoStock.length ? `<div class="lista">${pocoStock.map((p) => `
        <div class="lista-fila"><span class="indicador-icono">${icono("caja")}</span><span class="lista-fila-texto"><strong>${e(p.nombre)}</strong><span>${e(p.referencia)} · ${euros.format(p.precio)}</span></span>${stockMedidor(p, 10)}</div>`).join("")}</div>` : vacio("Todo el catálogo tiene stock suficiente.", "check"))}
      ${panel("Últimas órdenes", "Las cinco más recientes", listaOrdenes(ordenes.slice(0, 5), "Todavía no hay órdenes."))}
    </div>`;
  } else if (rol === "RECEPCIONISTA") {
    const [clientes, ordenes] = await Promise.all([api("/clientes"), api("/ordenes"), mecanicos()]);
    const paraEntregar = ordenes.filter((o) => o.estado === "FINALIZADA");
    const sinMecanico = ordenes.filter((o) => ABIERTA(o) && !o.id_mecanico);
    el.innerHTML = indicadores([
      ["coche", ordenes.filter(ABIERTA).length, "coches en el taller", true],
      ["check", paraEntregar.length, "listos para entregar"],
      ["alerta", sinMecanico.length, "órdenes sin mecánico"],
      ["usuarios", clientes.length, "clientes registrados"],
    ]) + `<div class="rejilla r-2">
      ${panel("Listos para entregar", "Abre la orden para cobrar y entregar el coche", listaOrdenes(paraEntregar, "No hay coches esperando a su dueño."))}
      ${panel("Pendientes de asignar", "Órdenes abiertas sin mecánico", listaOrdenes(sinMecanico, "Todas las órdenes tienen mecánico."))}
      ${panel("Carga de trabajo", "Órdenes abiertas de cada mecánico", cargaMecanicos(ordenes))}
      ${panel("Órdenes por estado", "", donutEstados(ordenes))}
    </div>`;
  } else if (rol === "MECANICO") {
    const ordenes = await api("/ordenes");
    const abiertas = ordenes.filter(ABIERTA);
    el.innerHTML = indicadores([
      ["mano", abiertas.length, "órdenes en tu banco", true],
      ["reloj", ordenes.filter((o) => o.estado === "RECIBIDA").length, "sin empezar"],
      ["pieza", ordenes.filter((o) => ["EN_DIAGNOSTICO", "EN_REPARACION"].includes(o.estado)).length, "en diagnóstico o reparación"],
      ["check", ordenes.filter((o) => !ABIERTA(o)).length, "terminadas"],
    ]) + `<div class="panel-cabeza"><div><h2>Tu trabajo pendiente</h2><p>Abre una orden para registrar horas y piezas o avanzar de fase</p></div></div>
      ${abiertas.length ? `<div class="tarjetas">${abiertas.map((o) => `
        <button type="button" class="tarjeta-trabajo" data-orden="${o.id}">
          <span class="ficha-arriba">${matricula(o.matricula)}<span class="ficha-id">Orden ${o.id}</span></span>
          <p>${e(o.averia)}</p><span class="estado-grande-cabeza">${estado(o.estado)}</span>${progreso(o.estado, true)}
          <span class="ficha-abajo"><span>Entrada ${fecha(o.fecha_entrada)}</span><strong>${euros.format(o.importe.total)}</strong></span>
        </button>`).join("")}</div>` : `<div class="panel">${vacio("No tienes órdenes abiertas. Recepción te asignará las nuevas.", "check")}</div>`}`;
  } else {
    const [vehiculos, ordenes] = await Promise.all([api("/clientes/me/vehiculos").catch(() => []), api("/ordenes")]);
    el.innerHTML = vehiculos.length ? `<div class="rejilla r-2">${vehiculos.map((v) => {
      const suyas = ordenes.filter((o) => o.matricula === v.matricula);
      const actual = suyas.find((o) => o.estado !== "ENTREGADA");
      return `<section class="vehiculo-cliente">
        <div class="vehiculo-cliente-datos">${matricula(v.matricula, "xl")}
          <div><h3>${e(v.marca)} ${e(v.modelo)}</h3><span class="texto-suave">${e(v.anio)} · ${enteros.format(v.kilometraje)} km</span></div></div>
        ${actual ? `<button type="button" class="estado-grande" data-orden="${actual.id}">
            <span class="estado-grande-cabeza" style="width:100%">${estado(actual.estado)}<strong>${euros.format(actual.importe.total)}</strong></span>
            <span style="width:100%">${progreso(actual.estado)}</span>
            <span class="texto-suave">${actual.estado === "FINALIZADA" ? "Tu coche está listo. Puedes pasar a recogerlo." : e(actual.averia)}</span></button>`
          : '<div class="estado-grande"><span class="texto-suave">Sin reparaciones en curso.</span></div>'}
        <span class="texto-suave">${suyas.length} ${suyas.length === 1 ? "reparación" : "reparaciones"} en el historial</span>
      </section>`;
    }).join("")}</div>${ordenes.length ? `<div style="margin-top:18px">${panel("Historial de reparaciones", "Pulsa una para ver el detalle y la factura", listaOrdenes(ordenes, ""))}</div>` : ""}` : `<div class="panel">${vacio("Todavía no tienes vehículos asociados. Pide en recepción que vinculen tu cuenta a tu ficha de cliente.", "coche")}</div>`;
  }
  enlazarOrdenes(el);
}

/* ---- Órdenes: tablero por estado o lista ---- */
function tablaOrdenes(ordenes) {
  if (!ordenes.length) return vacio("No hay órdenes que coincidan.", "orden");
  return `<div class="tabla-scroll"><table>
    <thead><tr><th>Vehículo</th><th>Avería</th><th>Estado</th><th>Mecánico</th><th>Entrada</th><th class="num">Total</th></tr></thead>
    <tbody>${ordenes.map((o) => `<tr class="clicable" data-orden="${o.id}">
      <td>${matricula(o.matricula)}<span class="sub">Orden ${o.id}</span></td><td>${e(o.averia)}</td><td>${estado(o.estado)}</td>
      <td>${mecanico(o.id_mecanico)}</td><td>${fecha(o.fecha_entrada)}</td><td class="num"><strong>${euros.format(o.importe.total)}</strong></td></tr>`).join("")}
    </tbody></table></div>`;
}

function tablero(ordenes) {
  return `<div class="tablero">${ESTADOS.map((s) => {
    let suyas = ordenes.filter((o) => o.estado === s);
    const total = suyas.length;
    if (s === "ENTREGADA") suyas = suyas.slice(0, 8);
    return `<section class="columna" aria-label="${NOMBRE_ESTADO[s]}">
      <div class="columna-cabeza">${estado(s)}<span class="contador">${total}</span></div>
      <div class="columna-lista">${suyas.map((o) => `
        <button type="button" class="ficha c-${o.estado}" data-orden="${o.id}">
          <span class="ficha-arriba">${matricula(o.matricula)}<span class="ficha-id">${o.id}</span></span>
          <span class="ficha-averia">${e(o.averia)}</span>
          <span class="ficha-abajo">${mecanico(o.id_mecanico)}<strong>${euros.format(o.importe.total)}</strong></span>
        </button>`).join("") || '<div class="columna-vacia">Nada aquí</div>'}
        ${s === "ENTREGADA" && total > 8 ? `<div class="columna-vacia">y ${total - 8} más en la vista de lista</div>` : ""}</div></section>`;
  }).join("")}</div>`;
}

async function vistaOrdenes(el) {
  const rol = sesion.usuario.rol;
  if (rol === "RECEPCIONISTA" || rol === "ADMINISTRADOR") await mecanicos();
  if (rol === "RECEPCIONISTA") {
    $("acciones-cabecera").innerHTML = `<button type="button" class="boton boton-senal" id="nueva-orden">${icono("mas")}Nueva orden</button>`;
    $("nueva-orden").addEventListener("click", formNuevaOrden);
  }
  const conmutador = rol === "CLIENTE" ? "" : `<div class="conmutador" role="group" aria-label="Forma de ver las órdenes">
      <button type="button" data-modo="tablero">${icono("tablero")}Tablero</button><button type="button" data-modo="lista">${icono("lista")}Lista</button></div>`;
  el.innerHTML = `<div class="filtros"><label class="buscador">${icono("buscar")}<input id="buscar-orden" type="search" placeholder="Buscar por matrícula o avería" aria-label="Buscar órdenes"></label>
      <select id="filtro-estado" aria-label="Filtrar por estado"><option value="">Todos los estados</option>${ESTADOS.map((s) => `<option value="${s}">${NOMBRE_ESTADO[s]}</option>`).join("")}</select>
      ${conmutador}</div><div id="lista-ordenes"></div>`;

  let ordenes = [];
  const modo = () => (rol === "CLIENTE" ? "lista" : prefs.vistaOrdenes);
  const pintar = () => {
    const q = $("buscar-orden").value.trim().toLowerCase().replace(/[\s-]/g, "");
    const est = $("filtro-estado").value;
    const lista = ordenes.filter((o) => (!est || o.estado === est) && (!q || o.matricula.toLowerCase().includes(q) || o.averia.toLowerCase().replace(/[\s-]/g, "").includes(q)));
    el.querySelectorAll("[data-modo]").forEach((b) => b.classList.toggle("activo", b.dataset.modo === modo()));
    $("filtro-estado").hidden = modo() === "tablero";
    $("lista-ordenes").innerHTML = modo() === "tablero" ? tablero(lista) : `<div class="panel">${tablaOrdenes(lista)}</div>`;
    enlazarOrdenes($("lista-ordenes"));
  };
  el.querySelectorAll("[data-modo]").forEach((b) => b.addEventListener("click", () => {
    prefs.vistaOrdenes = b.dataset.modo; sessionStorage.setItem("vistaOrdenes", b.dataset.modo); pintar();
  }));
  $("buscar-orden").addEventListener("input", pintar);
  $("filtro-estado").addEventListener("change", pintar);
  ordenes = await api("/ordenes");
  pintar();
}

async function formNuevaOrden() {
  const [vehiculos, mecs] = await Promise.all([api("/vehiculos"), mecanicos()]);
  const cuerpo = abrirCajon(`<h2>Nueva orden de reparación</h2>`, vehiculos.length ? `
    <form id="form-orden" class="formulario">
      <label class="campo">Vehículo <select name="matricula" required><option value="">Elige el vehículo que entra al taller</option>
        ${vehiculos.map((v) => `<option value="${e(v.matricula)}">${e(v.matricula)} · ${e(v.marca)} ${e(v.modelo)}</option>`).join("")}</select></label>
      <label class="campo">Avería que describe el cliente <textarea name="averia" required minlength="3" maxlength="500" placeholder="Por ejemplo: ruido metálico al frenar en la rueda delantera izquierda"></textarea></label>
      <label class="campo">Mecánico <select name="id_mecanico"><option value="">Asignar más tarde</option>
        ${mecs.map((m) => `<option value="${m.id}">${e(m.nombre)} · ${e(m.especialidad)}</option>`).join("")}</select>
        <span class="campo-ayuda">Sin mecánico, la orden no puede pasar a diagnóstico.</span></label>
      <button class="boton boton-principal" type="submit">Abrir orden</button>
    </form>` : vacio("No hay vehículos registrados. Registra primero el cliente y su vehículo en Clientes.", "coche"));
  $("form-orden")?.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const d = datosForm(ev.target);
    d.id_mecanico = d.id_mecanico ? Number(d.id_mecanico) : null;
    const orden = await intentar(() => api("/ordenes", { metodo: "POST", datos: d }), "Orden abierta");
    if (orden) { refrescarVista(); abrirOrden(orden.id); }
  });
  cuerpo.querySelector("select")?.focus();
}

/* ---- Detalle de una orden (panel lateral) ---- */
async function abrirOrden(id) {
  const o = await intentar(() => api(`/ordenes/${id}`));
  if (!o) return;
  const rol = sesion.usuario.rol;
  if (rol === "RECEPCIONISTA" || rol === "ADMINISTRADOR") await mecanicos();
  const esMia = rol === "MECANICO" && o.id_mecanico === sesion.usuario.id;
  const siguientes = SIGUIENTES[o.estado].filter((s) => rol === "RECEPCIONISTA" || (esMia && s !== "ENTREGADA"));

  const lineas = o.lineas.length ? `<div class="tabla-scroll"><table><thead><tr><th>Concepto</th><th class="num">Cantidad</th><th class="num">Precio</th><th class="num">Importe</th></tr></thead><tbody>
    ${o.lineas.map((l) => `<tr><td><span class="tipo-linea"><span class="indicador-icono">${icono(l.tipo === "MANO_OBRA" ? "mano" : "caja")}</span>
        <span>${e(l.descripcion)}<span class="sub">${l.tipo === "MANO_OBRA" ? "Mano de obra" : `Pieza ${e(l.referencia)}`}</span></span></span></td>
      <td class="num">${l.tipo === "MANO_OBRA" ? `${enteros.format(l.cantidad)} h` : `${l.cantidad} ud.`}</td>
      <td class="num">${euros.format(l.precio)}</td><td class="num"><strong>${euros.format(l.subtotal)}</strong></td></tr>`).join("")}
    </tbody></table></div>` : vacio(esMia ? "Añade abajo las horas de trabajo y las piezas que uses." : "El mecánico aún no ha registrado trabajo.", "mano");

  let acciones = "";
  if (siguientes.length) {
    acciones += `<div class="bloque"><h3>Siguiente paso</h3><div class="botones-estado">${siguientes.map((s, i) =>
      `<button type="button" class="boton ${i === 0 ? (s === "ENTREGADA" || s === "FINALIZADA" ? "boton-senal" : "boton-principal") : "boton-secundario"}" data-estado="${s}">${s === "EN_DIAGNOSTICO" && o.estado === "EN_REPARACION" ? "Volver a diagnóstico" : ACCION_ESTADO[s]}</button>`).join("")}</div></div>`;
  }
  if (rol === "RECEPCIONISTA" && ABIERTA(o)) {
    acciones += `<div class="bloque"><h3>Mecánico</h3><form id="form-asignar" class="form-linea form-linea-pieza">
      <label class="campo" style="grid-column: span 2">Asignado a <select name="id_mecanico" required><option value="">Elige un mecánico</option>
        ${cache.mecanicos.map((m) => `<option value="${m.id}" ${m.id === o.id_mecanico ? "selected" : ""}>${e(m.nombre)} · ${e(m.especialidad)}</option>`).join("")}</select></label>
      <button class="boton boton-secundario" type="submit">${o.id_mecanico ? "Cambiar" : "Asignar"}</button></form></div>`;
  }
  if (esMia && ABIERTA(o)) {
    const piezas = await api("/piezas");
    acciones += `<div class="bloque"><h3>Registrar trabajo</h3>
      <div class="pestanas" role="tablist"><button type="button" class="activo" data-pestana="mano">${icono("mano")}Mano de obra</button><button type="button" data-pestana="pieza">${icono("caja")}Pieza del catálogo</button></div>
      <form id="form-mano" class="form-linea">
        <label class="campo">Trabajo realizado <input name="descripcion" required placeholder="Sustitución de pastillas"></label>
        <label class="campo">Horas <input name="horas" type="number" min="0.1" step="0.1" required placeholder="1,5"></label>
        <label class="campo">€ / hora <input name="precio_hora" type="number" min="0.01" step="0.01" placeholder="Tarifa"></label>
        <button class="boton boton-principal" type="submit">Añadir</button></form>
      <form id="form-pieza-orden" class="form-linea form-linea-pieza" hidden>
        <label class="campo">Pieza <select name="referencia" required><option value="">Elige una pieza</option>
          ${piezas.map((p) => `<option value="${e(p.referencia)}" ${p.stock ? "" : "disabled"}>${e(p.nombre)} · ${e(p.referencia)} · ${euros.format(p.precio)} · ${p.stock ? `quedan ${p.stock}` : "agotada"}</option>`).join("")}</select></label>
        <label class="campo">Unidades <input name="cantidad" type="number" min="1" step="1" value="1" required></label>
        <button class="boton boton-principal" type="submit">Añadir</button></form>
      <p class="nota" style="margin-top:10px">Las piezas se descuentan del stock al añadirlas. Si no hay unidades suficientes, no se añade nada.</p></div>`;
  }

  const cuerpo = abrirCajon(`
      <span class="ficha-id">Orden ${o.id}</span>
      <div class="cajon-titulo-fila">${matricula(o.matricula, "xl")}${estado(o.estado)}</div>`, `
    ${progreso(o.estado)}
    <div class="datos">
      <div class="dato"><span>Entrada</span><strong>${fecha(o.fecha_entrada)}</strong></div>
      <div class="dato"><span>Entrega</span><strong>${fecha(o.fecha_salida)}</strong></div>
      <div class="dato"><span>Mecánico</span><strong>${mecanico(o.id_mecanico)}</strong></div>
    </div>
    <div class="averia"><span>Avería</span>${e(o.averia)}</div>
    <div class="bloque"><h3>Trabajo y piezas</h3>${lineas}
      <div class="importe"><div><span>Base imponible</span><span>${euros.format(o.importe.subtotal)}</span></div>
        <div><span>IVA 21 %</span><span>${euros.format(o.importe.iva)}</span></div>
        <div class="total"><span>Total</span><span>${euros.format(o.importe.total)}</span></div></div></div>
    ${acciones}`);

  const tras = async (ok) => { if (ok) { await abrirOrden(id); refrescarVista(); } };
  cuerpo.querySelectorAll("[data-estado]").forEach((b) => b.addEventListener("click", async () => {
    const s = b.dataset.estado;
    tras(await intentar(() => api(`/ordenes/${id}/estado`, { metodo: "PATCH", datos: { estado: s } }), `Orden ${id}: ${NOMBRE_ESTADO[s].toLowerCase()}`));
  }));
  cuerpo.querySelectorAll("[data-pestana]").forEach((b) => b.addEventListener("click", () => {
    cuerpo.querySelectorAll("[data-pestana]").forEach((x) => x.classList.toggle("activo", x === b));
    $("form-mano").hidden = b.dataset.pestana !== "mano";
    $("form-pieza-orden").hidden = b.dataset.pestana !== "pieza";
  }));
  $("form-asignar")?.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const idm = Number(datosForm(ev.target).id_mecanico);
    tras(await intentar(() => api(`/ordenes/${id}/mecanico`, { metodo: "PATCH", datos: { id_mecanico: idm } }), "Mecánico asignado"));
  });
  $("form-mano")?.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const d = datosForm(ev.target);
    const linea = { descripcion: d.descripcion, horas: Number(d.horas) };
    if (d.precio_hora) linea.precio_hora = Number(d.precio_hora);
    tras(await intentar(() => api(`/ordenes/${id}/lineas`, { metodo: "POST", datos: { mano_obra: [linea] } }), "Horas añadidas"));
  });
  $("form-pieza-orden")?.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const d = datosForm(ev.target);
    tras(await intentar(() => api(`/ordenes/${id}/lineas`, { metodo: "POST", datos: { piezas: [{ referencia: d.referencia, cantidad: Number(d.cantidad) }] } }), "Pieza añadida"));
  });
}

/* ---- Clientes y vehículos (Recepción) ---- */
async function vistaClientes(el) {
  $("acciones-cabecera").innerHTML = `<button type="button" class="boton boton-senal" id="nuevo-cliente">${icono("mas")}Nuevo cliente</button>`;
  el.innerHTML = `<div class="rejilla r-2">
    <section class="panel"><div class="filtros"><label class="buscador">${icono("buscar")}<input id="buscar-cliente" type="search" placeholder="Buscar por nombre, DNI o correo" aria-label="Buscar clientes"></label></div><div id="tabla-clientes"></div></section>
    <div id="panel-cliente"><section class="panel">${vacio("Elige un cliente para ver sus vehículos y su historial.", "persona")}</section></div></div>`;

  let seleccionado = null;
  async function pintarClientes() {
    const q = $("buscar-cliente").value.trim();
    const clientes = await api(`/clientes${q ? `?q=${encodeURIComponent(q)}` : ""}`);
    const veh = await Promise.all(clientes.map((c) => api(`/clientes/${c.id}/vehiculos`)));
    $("tabla-clientes").innerHTML = clientes.length ? `<div class="tabla-scroll"><table><thead><tr><th>Cliente</th><th>Teléfono</th><th class="num">Vehículos</th></tr></thead><tbody>
      ${clientes.map((c, i) => `<tr class="clicable ${c.id === seleccionado ? "seleccionada" : ""}" data-cliente="${c.id}">
        <td><span class="celda-persona">${avatar(c.nombre, "CLIENTE")}<span>${e(c.nombre)}<span class="sub">${e(c.dni)}</span></span></span></td>
        <td>${e(c.telefono)}</td><td class="num">${veh[i].length}</td></tr>`).join("")}</tbody></table></div>`
      : vacio(q ? "Ningún cliente coincide con la búsqueda." : "Todavía no hay clientes. Pulsa «Nuevo cliente» para registrar el primero.", "usuarios");
    $("tabla-clientes").querySelectorAll("[data-cliente]").forEach((tr) => tr.addEventListener("click", () => { seleccionado = Number(tr.dataset.cliente); pintarClientes(); pintarCliente(); }));
  }

  async function pintarCliente() {
    if (!seleccionado) { $("panel-cliente").innerHTML = `<section class="panel">${vacio("Elige un cliente para ver sus vehículos y su historial.", "persona")}</section>`; return; }
    const c = await api(`/clientes/${seleccionado}`);
    $("panel-cliente").innerHTML = `<div class="pila">
      <section class="panel"><div class="panel-cabeza"><div class="celda-persona">${avatar(c.nombre, "CLIENTE")}<div><h2>${e(c.nombre)}</h2><p>${e(c.dni)} · ${e(c.telefono)} · ${e(c.email)}</p></div></div>
        <button type="button" class="boton boton-peligro" id="borrar-cliente">${icono("basura")}Eliminar</button></div>
        <form id="form-vincular" class="form-linea form-linea-pieza">
          <label class="campo">Cuenta para consultar sus reparaciones <input name="id_usuario" type="number" min="1" placeholder="Número de usuario" value="${c.id_usuario ?? ""}">
            <span class="campo-ayuda">${c.id_usuario ? "Ya puede entrar en la web y ver cómo va su coche." : "El administrador crea la cuenta con rol Cliente y te da su número."}</span></label>
          <span></span><button class="boton boton-secundario" type="submit">${c.id_usuario ? "Cambiar" : "Vincular"}</button></form></section>
      <section class="panel"><div class="panel-cabeza"><div><h2>Vehículos</h2><p>${c.vehiculos.length ? "Pulsa Historial para ver sus reparaciones" : "Registra el primero con el formulario de abajo"}</p></div></div>
        ${c.vehiculos.length ? `<div class="lista">${c.vehiculos.map((v) => `<div class="lista-fila">${matricula(v.matricula)}
          <span class="lista-fila-texto"><strong>${e(v.marca)} ${e(v.modelo)}</strong><span>${e(v.anio)} · ${enteros.format(v.kilometraje)} km</span></span>
          <button type="button" class="boton boton-secundario boton-mini" data-historial="${e(v.matricula)}">${icono("historial")}Historial</button>
          <button type="button" class="boton-icono boton-icono-claro" data-borrar-veh="${e(v.matricula)}" title="Eliminar vehículo" aria-label="Eliminar ${e(v.matricula)}">${icono("basura")}</button></div>`).join("")}</div>` : ""}
        <form id="form-vehiculo" class="formulario" style="margin-top:16px">
          <div class="fila-2"><label class="campo">Matrícula <input name="matricula" required placeholder="1234 BCD"></label><label class="campo">Marca <input name="marca" required placeholder="Seat"></label></div>
          <div class="fila-2"><label class="campo">Modelo <input name="modelo" required placeholder="León"></label><label class="campo">Año <input name="anio" type="number" required min="1900" placeholder="2019"></label></div>
          <label class="campo">Kilómetros <input name="kilometraje" type="number" min="0" value="0"></label>
          <button class="boton boton-principal" type="submit">${icono("coche")}Registrar vehículo</button></form></section>
      <div id="historial-vehiculo"></div></div>`;

    $("form-vehiculo").addEventListener("submit", async (ev) => {
      ev.preventDefault();
      const d = datosForm(ev.target);
      d.anio = Number(d.anio); d.kilometraje = Number(d.kilometraje || 0);
      if (await intentar(() => api(`/clientes/${c.id}/vehiculos`, { metodo: "POST", datos: d }), "Vehículo registrado")) { pintarCliente(); pintarClientes(); }
    });
    $("form-vincular").addEventListener("submit", async (ev) => {
      ev.preventDefault();
      const v = datosForm(ev.target).id_usuario;
      if (await intentar(() => api(`/clientes/${c.id}`, { metodo: "PUT", datos: { id_usuario: v ? Number(v) : null } }), v ? "Cuenta vinculada" : "Cuenta desvinculada")) pintarCliente();
    });
    $("borrar-cliente").addEventListener("click", async () => {
      if (!confirm(`¿Eliminar a ${c.nombre}?`)) return;
      if (await intentar(() => api(`/clientes/${c.id}`, { metodo: "DELETE" }), "Cliente eliminado")) { seleccionado = null; pintarCliente(); pintarClientes(); }
    });
    $("panel-cliente").querySelectorAll("[data-borrar-veh]").forEach((b) => b.addEventListener("click", async () => {
      if (!confirm(`¿Eliminar el vehículo ${b.dataset.borrarVeh}?`)) return;
      if (await intentar(() => api(`/vehiculos/${b.dataset.borrarVeh}`, { metodo: "DELETE" }), "Vehículo eliminado")) { pintarCliente(); pintarClientes(); }
    }));
    $("panel-cliente").querySelectorAll("[data-historial]").forEach((b) => b.addEventListener("click", async () => {
      const hist = await intentar(() => api(`/ordenes/historial/${b.dataset.historial}`));
      if (!hist) return;
      $("historial-vehiculo").innerHTML = panel(`Historial de ${b.dataset.historial}`, `${hist.length} ${hist.length === 1 ? "reparación" : "reparaciones"}`, listaOrdenes(hist, "Este vehículo no ha pasado por el taller."));
      enlazarOrdenes($("historial-vehiculo"));
    }));
  }

  $("nuevo-cliente").addEventListener("click", () => {
    const cuerpo = abrirCajon("<h2>Nuevo cliente</h2>", `<form id="form-cliente" class="formulario">
      <label class="campo">Nombre y apellidos <input name="nombre" required maxlength="80"></label>
      <div class="fila-2"><label class="campo">DNI o NIE <input name="dni" required placeholder="12345678Z"></label><label class="campo">Teléfono <input name="telefono" required placeholder="600 123 456"></label></div>
      <label class="campo">Correo electrónico <input name="email" type="email" required placeholder="cliente@correo.es"></label>
      <label class="campo">Cuenta de cliente <input name="id_usuario" type="number" min="1" placeholder="Número de usuario (opcional)">
        <span class="campo-ayuda">Si el administrador le ha creado una cuenta con rol Cliente, escribe su número de usuario para que pueda ver sus reparaciones.</span></label>
      <button class="boton boton-principal" type="submit">Registrar cliente</button></form>`);
    cuerpo.querySelector("input").focus();
    $("form-cliente").addEventListener("submit", async (ev) => {
      ev.preventDefault();
      const d = datosForm(ev.target);
      d.id_usuario = d.id_usuario ? Number(d.id_usuario) : null;
      const nuevo = await intentar(() => api("/clientes", { metodo: "POST", datos: d }), "Cliente registrado");
      if (nuevo) { cerrarCajon(); seleccionado = nuevo.id; pintarClientes(); pintarCliente(); }
    });
  });
  let t;
  $("buscar-cliente").addEventListener("input", () => { clearTimeout(t); t = setTimeout(pintarClientes, 250); });
  await pintarClientes();
}

/* ---- Usuarios (Administrador) ---- */
async function vistaUsuarios(el) {
  $("acciones-cabecera").innerHTML = `<button type="button" class="boton boton-senal" id="nuevo-usuario">${icono("mas")}Nuevo usuario</button>`;
  const pintar = async () => {
    const usuarios = await api("/usuarios");
    const porRol = Object.keys(NOMBRE_ROL).map((r) => [r, usuarios.filter((u) => u.rol === r).length]);
    el.innerHTML = indicadores(porRol.map(([r, n]) => [r === "CLIENTE" ? "persona" : r === "MECANICO" ? "mano" : r === "RECEPCIONISTA" ? "orden" : "llave", n, NOMBRE_ROL[r].toLowerCase()]))
      + `<section class="panel"><div class="tabla-scroll"><table><thead><tr><th>Usuario</th><th>Rol</th><th>Especialidad</th><th class="num">Número</th><th></th></tr></thead><tbody>
      ${usuarios.map((u) => `<tr><td><span class="celda-persona">${avatar(u.nombre, u.rol)}<span>${e(u.nombre)}<span class="sub">${e(u.email)}</span></span></span></td>
        <td><span class="rol">${NOMBRE_ROL[u.rol]}</span></td><td>${e(u.especialidad || "")}</td><td class="num">${u.id}</td>
        <td class="acciones">${u.id !== sesion.usuario.id ? `<button type="button" class="boton-icono boton-icono-claro" data-borrar="${u.id}" title="Eliminar" aria-label="Eliminar ${e(u.nombre)}">${icono("basura")}</button>` : '<span class="sub">Tu cuenta</span>'}</td></tr>`).join("")}
      </tbody></table></div></section>`;
    el.querySelectorAll("[data-borrar]").forEach((b) => b.addEventListener("click", async () => {
      if (!confirm("¿Eliminar este usuario? Perderá el acceso al sistema.")) return;
      if (await intentar(() => api(`/usuarios/${b.dataset.borrar}`, { metodo: "DELETE" }), "Usuario eliminado")) { cache.mecanicos = null; pintar(); }
    }));
  };
  $("nuevo-usuario").addEventListener("click", () => {
    const cuerpo = abrirCajon("<h2>Nuevo usuario</h2>", `<form id="form-usuario" class="formulario">
      <label class="campo">Nombre y apellidos <input name="nombre" required maxlength="80"></label>
      <label class="campo">Correo electrónico <input name="email" type="email" required placeholder="nombre@taller.es"></label>
      <label class="campo">Contraseña inicial <input name="password" type="password" required minlength="8"><span class="campo-ayuda">Mínimo 8 caracteres, con letras y números.</span></label>
      <label class="campo">Rol <select name="rol" id="rol-nuevo">${Object.keys(NOMBRE_ROL).map((r) => `<option value="${r}">${NOMBRE_ROL[r]}</option>`).join("")}</select></label>
      <label class="campo" id="campo-especialidad" hidden>Especialidad <input name="especialidad" maxlength="60" placeholder="Frenos, electricidad, motor…"></label>
      <button class="boton boton-principal" type="submit">Crear usuario</button></form>`);
    cuerpo.querySelector("input").focus();
    $("rol-nuevo").addEventListener("change", (ev) => { $("campo-especialidad").hidden = ev.target.value !== "MECANICO"; });
    $("form-usuario").addEventListener("submit", async (ev) => {
      ev.preventDefault();
      const d = datosForm(ev.target);
      if (d.rol !== "MECANICO") delete d.especialidad;
      const u = await intentar(() => api("/usuarios", { metodo: "POST", datos: d }), "Usuario creado");
      if (u) { cerrarCajon(); cache.mecanicos = null; pintar(); if (u.rol === "CLIENTE") notificar(`Usuario creado. Su número es ${u.id}: dáselo a recepción para vincular su ficha.`); }
    });
  });
  await pintar();
}

/* ---- Piezas ---- */
function stockMedidor(p, max) {
  const clase = p.stock === 0 ? "agotado" : p.stock <= 2 ? "bajo" : "";
  return `<span class="stock ${clase}"><span class="stock-barra"><span style="width:${Math.min(100, (p.stock / Math.max(1, max)) * 100)}%"></span></span><strong>${p.stock}</strong></span>`;
}

async function vistaPiezas(el) {
  const admin = sesion.usuario.rol === "ADMINISTRADOR";
  if (admin) $("acciones-cabecera").innerHTML = `<button type="button" class="boton boton-senal" id="nueva-pieza">${icono("mas")}Nueva pieza</button>`;
  let piezas = [];
  el.innerHTML = `<section class="panel"><div class="filtros"><label class="buscador">${icono("buscar")}<input id="buscar-pieza" type="search" placeholder="Buscar por referencia o nombre" aria-label="Buscar piezas"></label><span class="contador" id="n-piezas"></span></div><div id="tabla-piezas"></div></section>`;

  const formPieza = (p) => {
    abrirCajon(`<h2>${p ? `Editar ${e(p.referencia)}` : "Nueva pieza"}</h2>`, `<form id="form-pieza" class="formulario">
      <label class="campo">Referencia <input name="referencia" required maxlength="30" placeholder="PF-001" ${p ? `value="${e(p.referencia)}" disabled` : ""}></label>
      <label class="campo">Nombre <input name="nombre" required maxlength="80" placeholder="Pastillas de freno delanteras" value="${e(p?.nombre)}"></label>
      <div class="fila-2"><label class="campo">Precio sin IVA (€) <input name="precio" type="number" min="0.01" step="0.01" required value="${e(p?.precio)}"></label>
        <label class="campo">Unidades en stock <input name="stock" type="number" min="0" step="1" required value="${e(p?.stock ?? 0)}"></label></div>
      <button class="boton boton-principal" type="submit">${p ? "Guardar cambios" : "Añadir al catálogo"}</button></form>`);
    $("form-pieza").addEventListener("submit", async (ev) => {
      ev.preventDefault();
      const f = ev.target;
      const d = { nombre: f.nombre.value, precio: Number(f.precio.value), stock: Number(f.stock.value) };
      const ok = p
        ? await intentar(() => api(`/piezas/${encodeURIComponent(p.referencia)}`, { metodo: "PUT", datos: d }), "Pieza actualizada")
        : await intentar(() => api("/piezas", { metodo: "POST", datos: { referencia: f.referencia.value, ...d } }), "Pieza añadida al catálogo");
      if (ok) { cerrarCajon(); cargar(); }
    });
  };

  const pintar = () => {
    const q = $("buscar-pieza").value.trim().toLowerCase();
    const lista = piezas.filter((p) => !q || p.referencia.toLowerCase().includes(q) || p.nombre.toLowerCase().includes(q));
    const max = Math.max(10, ...piezas.map((p) => p.stock));
    $("n-piezas").textContent = `${piezas.length} piezas`;
    $("tabla-piezas").innerHTML = lista.length ? `<div class="tabla-scroll"><table><thead><tr><th>Pieza</th><th class="num">Precio sin IVA</th><th class="num">Stock</th>${admin ? "<th></th>" : ""}</tr></thead><tbody>
      ${lista.map((p) => `<tr><td><span class="celda-persona"><span class="indicador-icono">${icono("caja")}</span><span>${e(p.nombre)}<span class="sub">${e(p.referencia)}</span></span></span></td>
        <td class="num">${euros.format(p.precio)}</td><td class="num">${stockMedidor(p, max)}</td>
        ${admin ? `<td class="acciones"><button type="button" class="boton-icono boton-icono-claro" data-editar="${e(p.referencia)}" title="Editar" aria-label="Editar ${e(p.referencia)}">${icono("editar")}</button><button type="button" class="boton-icono boton-icono-claro" data-borrar="${e(p.referencia)}" title="Eliminar" aria-label="Eliminar ${e(p.referencia)}">${icono("basura")}</button></td>` : ""}</tr>`).join("")}
      </tbody></table></div>` : vacio(q ? "Ninguna pieza coincide con la búsqueda." : admin ? "El catálogo está vacío. Pulsa «Nueva pieza» para empezar." : "El catálogo está vacío.", "caja");
    if (!admin) return;
    el.querySelectorAll("[data-editar]").forEach((b) => b.addEventListener("click", () => formPieza(piezas.find((x) => x.referencia === b.dataset.editar))));
    el.querySelectorAll("[data-borrar]").forEach((b) => b.addEventListener("click", async () => {
      if (!confirm(`¿Eliminar la pieza ${b.dataset.borrar} del catálogo?`)) return;
      if (await intentar(() => api(`/piezas/${encodeURIComponent(b.dataset.borrar)}`, { metodo: "DELETE" }), "Pieza eliminada")) cargar();
    }));
  };
  const cargar = async () => { piezas = await api("/piezas"); pintar(); };
  $("buscar-pieza").addEventListener("input", pintar);
  if (admin) $("nueva-pieza").addEventListener("click", () => formPieza(null));
  await cargar();
}

/* ---- Mi cuenta: datos y cambio de contraseña (todos los roles) ---- */
async function abrirMiCuenta() {
  const u = await intentar(() => api("/auth/me"));
  if (!u) return;
  const cuerpo = abrirCajon("<h2>Mi cuenta</h2>", `
    <div class="cuenta-ficha">${avatar(u.nombre, u.rol)}<div><strong>${e(u.nombre)}</strong><span class="sub">${e(u.email)}</span></div></div>
    <div class="datos">
      <div class="dato"><span>Rol</span><strong>${e(NOMBRE_ROL[u.rol])}</strong></div>
      <div class="dato"><span>Número de usuario</span><strong>${u.id}</strong></div>
      ${u.especialidad ? `<div class="dato"><span>Especialidad</span><strong>${e(u.especialidad)}</strong></div>` : ""}
    </div>
    <div class="bloque"><h3>Cambiar contraseña</h3>
      <form id="form-password" class="formulario">
        <label class="campo">Contraseña actual <input name="password_actual" type="password" required autocomplete="current-password"></label>
        <label class="campo">Nueva contraseña <input name="password_nueva" type="password" required minlength="8" autocomplete="new-password"><span class="campo-ayuda">Mínimo 8 caracteres, con letras y números.</span></label>
        <label class="campo">Repite la nueva contraseña <input name="repetida" type="password" required minlength="8" autocomplete="new-password"></label>
        <p id="error-password" class="error-texto" role="alert" hidden></p>
        <button class="boton boton-principal" type="submit">Cambiar contraseña</button>
      </form></div>`);
  $("form-password").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const d = datosForm(ev.target);
    const error = $("error-password");
    error.hidden = true;
    if (d.password_nueva !== d.repetida) {
      error.textContent = "Las dos contraseñas nuevas no coinciden.";
      error.hidden = false;
      return;
    }
    try {
      await api("/auth/me/password", { metodo: "PUT", datos: { password_actual: d.password_actual, password_nueva: d.password_nueva } });
      cerrarCajon();
      notificar("Contraseña cambiada. Úsala la próxima vez que entres.");
    } catch (err) {
      error.textContent = err.message;
      error.hidden = false;
    }
  });
  cuerpo.querySelector("input").focus();
}

/* ================= PANEL LATERAL ================= */
function abrirCajon(tituloHtml, cuerpoHtml) {
  $("cajon-titulo").innerHTML = tituloHtml;
  $("cajon-cuerpo").innerHTML = cuerpoHtml;
  $("cajon").hidden = false;
  document.body.style.overflow = "hidden";
  return $("cajon-cuerpo");
}
function cerrarCajon() {
  $("cajon").hidden = true;
  document.body.style.overflow = "";
}

/* ================= NAVEGACIÓN ================= */
const VISTAS = {
  resumen: { icono: "panel", render: vistaResumen },
  ordenes: { icono: "tablero", render: vistaOrdenes },
  clientes: { icono: "usuarios", render: vistaClientes },
  usuarios: { icono: "persona", render: vistaUsuarios },
  piezas: { icono: "caja", render: vistaPiezas },
};
const MENU = {
  ADMINISTRADOR: [["resumen", "Resumen", "Cómo va el taller hoy"], ["ordenes", "Órdenes", "Todas las reparaciones del taller"], ["usuarios", "Usuarios", "Quién tiene acceso y con qué rol"], ["piezas", "Piezas", "Catálogo, precios y stock"]],
  RECEPCIONISTA: [["resumen", "Recepción", "Lo que tienes pendiente en el mostrador"], ["ordenes", "Órdenes", "Abre órdenes, asigna mecánicos y entrega coches"], ["clientes", "Clientes", "Propietarios y sus vehículos"]],
  MECANICO: [["resumen", "Mi banco", "Las reparaciones que tienes asignadas"], ["ordenes", "Mis órdenes", "Todas tus órdenes, por fase"], ["piezas", "Piezas", "Consulta precios y unidades disponibles"]],
  CLIENTE: [["resumen", "Mis vehículos", "Cómo va la reparación de tu coche"], ["ordenes", "Reparaciones", "Historial de reparaciones e importes"]],
};

async function irA(vista) {
  vistaActual = vista;
  const [, titulo, sub] = MENU[sesion.usuario.rol].find(([v]) => v === vista);
  document.querySelectorAll("#nav [data-vista]").forEach((b) => {
    const activo = b.dataset.vista === vista;
    b.classList.toggle("activo", activo);
    if (activo) b.setAttribute("aria-current", "page"); else b.removeAttribute("aria-current");
  });
  $("titulo-vista").textContent = titulo;
  $("subtitulo-vista").textContent = sub;
  $("acciones-cabecera").innerHTML = "";
  const cont = $("contenido");
  cont.innerHTML = '<p class="cargando">Cargando…</p>';
  try {
    await VISTAS[vista].render(cont);
  } catch (err) {
    if (err.message !== "Sesión caducada") cont.innerHTML = `<section class="panel"><p class="error-texto">${e(err.message)}</p></section>`;
  }
}
const refrescarVista = () => vistaActual && irA(vistaActual);

function mostrarApp() {
  const u = sesion.usuario;
  $("pantalla-login").hidden = true;
  $("app").hidden = false;
  $("nombre-usuario").textContent = u.nombre;
  $("rol-usuario").textContent = NOMBRE_ROL[u.rol];
  $("avatar").textContent = iniciales(u.nombre);
  $("avatar").className = `avatar av-${u.rol}`;
  $("nav").innerHTML = MENU[u.rol].map(([v, titulo]) => `<button type="button" class="nav-boton" data-vista="${v}">${icono(VISTAS[v].icono)}${e(titulo)}</button>`).join("");
  $("nav").querySelectorAll("[data-vista]").forEach((b) => b.addEventListener("click", () => irA(b.dataset.vista)));
  irA("resumen");
}

function cerrarSesion(mensaje) {
  sesion.cerrar();
  cache.mecanicos = null;
  cerrarCajon();
  $("app").hidden = true;
  $("form-registro").hidden = true;
  $("form-login").hidden = false;
  $("pantalla-login").hidden = false;
  if (mensaje) notificar(mensaje, true);
}

/* ================= INICIO ================= */
document.addEventListener("DOMContentLoaded", () => {
  pintarIconos();
  $("placa-login").innerHTML = matricula("2026GTL", "xxl");
  $("form-login").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const boton = ev.target.querySelector("button[type=submit]");
    $("error-login").hidden = true;
    boton.disabled = true;
    try {
      const r = await api("/auth/login", { metodo: "POST", datos: datosForm(ev.target) });
      sesion.guardar(r.access_token, r.usuario);
      ev.target.reset();
      mostrarApp();
    } catch (err) {
      $("error-login").textContent = err.message === "Credenciales incorrectas" ? "El correo o la contraseña no son correctos." : err.message;
      $("error-login").hidden = false;
    } finally {
      boton.disabled = false;
    }
  });
  $("form-registro").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const boton = ev.target.querySelector("button[type=submit]");
    $("error-registro").hidden = true;
    boton.disabled = true;
    try {
      const r = await api("/auth/registro", { metodo: "POST", datos: datosForm(ev.target) });
      sesion.guardar(r.access_token, r.usuario);
      ev.target.reset();
      mostrarApp();
      notificar("Cuenta creada. Ya puedes ver cómo van las reparaciones de tus coches.");
    } catch (err) {
      $("error-registro").textContent = err.message;
      $("error-registro").hidden = false;
    } finally {
      boton.disabled = false;
    }
  });
  document.querySelectorAll("[data-ir-form]").forEach((b) => b.addEventListener("click", () => {
    const registro = b.dataset.irForm === "registro";
    $("form-login").hidden = registro;
    $("form-registro").hidden = !registro;
    (registro ? $("form-registro") : $("form-login")).querySelector("input").focus();
  }));
  $("mi-cuenta").addEventListener("click", abrirMiCuenta);
  $("cerrar-sesion").addEventListener("click", () => cerrarSesion());
  $("cerrar-cajon").addEventListener("click", cerrarCajon);
  $("cajon").addEventListener("click", (ev) => { if (ev.target.id === "cajon") cerrarCajon(); });
  document.addEventListener("keydown", (ev) => { if (ev.key === "Escape") cerrarCajon(); });

  if (sesion.token && sesion.usuario) mostrarApp();
  else $("pantalla-login").hidden = false;
});
