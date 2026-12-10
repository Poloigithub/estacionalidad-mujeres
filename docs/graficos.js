/* Gráficos SVG de la web (sin dependencias externas).
 * Tipos: lineas (series mensuales con franjas de verano), barras (horizontales divergentes),
 * pares (dos barras por fila: mujeres y hombres) y columnas (agrupadas o apiladas con signo).
 * Datos: window.DATOS (docs/datos.js), generado por src/05_web.py. */
(function () {
  const NS = "http://www.w3.org/2000/svg";
  const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
  const MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];

  // Formato español con separador de miles también en 4 cifras (1.234).
  function fmt(v, dec = 1, signo = false) {
    if (v == null || isNaN(v)) return "—";
    const neg = v < 0;
    let s = Math.abs(v).toFixed(dec);
    let [ent, frac] = s.split(".");
    ent = ent.replace(/\B(?=(\d{3})+(?!\d))/g, ".");
    s = frac ? ent + "," + frac : ent;
    if (neg && Number(s.replace(/\./g, "").replace(",", ".")) !== 0) return "−" + s;
    return (signo && v > 0 ? "+" : "") + s;
  }
  const fmtN = (v, signo = false) => fmt(v, 0, signo);
  const fecha = (f) => { const [a, m] = f.split("-"); return `${MESES[+m - 1]} ${a}`; };

  const tip = document.createElement("div");
  tip.className = "tooltip";
  tip.setAttribute("role", "status");
  document.body.appendChild(tip);
  function mostrar(ev, html) {
    tip.innerHTML = html;
    tip.style.opacity = 1;
    const p = ev.touches ? ev.touches[0] : ev;
    const x = Math.min(p.clientX + 14, window.innerWidth - tip.offsetWidth - 8);
    const y = Math.max(p.clientY - tip.offsetHeight - 12, 8);
    tip.style.left = Math.max(8, x) + "px";
    tip.style.top = y + "px";
  }
  const ocultar = () => (tip.style.opacity = 0);
  document.addEventListener("scroll", ocultar, { passive: true });

  function el(tag, attrs, parent) {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }
  function texto(parent, x, y, t, attrs = {}) {
    const e = el("text", Object.assign({ x, y }, attrs), parent);
    e.textContent = t;
    return e;
  }
  const medir = (cont) => Math.max(300, Math.round(cont.getBoundingClientRect().width) || 740);
  function lienzo(cont, alto, etiqueta) {
    cont.innerHTML = "";
    const ancho = medir(cont);
    const svg = el("svg", { viewBox: `0 0 ${ancho} ${alto}`, role: "img", "aria-label": etiqueta || "" }, cont);
    return { svg, ancho };
  }
  function leyenda(cont, items) {
    const l = document.createElement("div");
    l.className = "leyenda";
    items.forEach(({ nombre, color, linea, guiones }) => {
      const s = document.createElement("span");
      const estilo = guiones
        ? `background:repeating-linear-gradient(90deg,${color} 0 5px,transparent 5px 8px)`
        : `background:${color}`;
      s.innerHTML = `<i class="${linea ? "linea" : ""}" style="${estilo}"></i>${nombre}`;
      l.appendChild(s);
    });
    cont.prepend(l);
  }
  function bindTip(nodo, html) {
    const f = (ev) => mostrar(ev, typeof html === "function" ? html() : html);
    nodo.addEventListener("mousemove", f);
    nodo.addEventListener("touchstart", f, { passive: true });
    nodo.addEventListener("mouseleave", ocultar);
  }
  function escala(d0, d1, r0, r1) {
    return (v) => r0 + ((v - d0) / (d1 - d0 || 1)) * (r1 - r0);
  }
  // Marcas "bonitas" para un dominio.
  function marcas(min, max, n = 5) {
    const paso0 = (max - min) / n;
    const mag = Math.pow(10, Math.floor(Math.log10(paso0)));
    const paso = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((p) => (max - min) / p <= n) || mag * 10;
    const out = [];
    for (let v = Math.ceil(min / paso) * paso; v <= max + paso * 1e-9; v += paso) out.push(+v.toFixed(10));
    return { valores: out, paso };
  }
  const decs = (paso) => (paso >= 1 ? 0 : paso >= 0.1 ? 1 : 2);

  /* ---------------- Líneas mensuales ---------------- */
  function lineas(cont, o) {
    const alto = o.alto || 300;
    const { svg, ancho } = lienzo(cont, alto, o.etiqueta);
    const m = { i: 46, d: 14, s: 12, inf: 26 };
    const n = o.x.length;
    const todos = o.series.flatMap((s) => s.valores).filter((v) => v != null);
    let lo = o.yMin != null ? o.yMin : Math.min(...todos, o.ref ?? Infinity);
    let hi = o.yMax != null ? o.yMax : Math.max(...todos, o.ref ?? -Infinity);
    const pad = (hi - lo) * 0.06 || 1;
    lo -= pad; hi += pad;
    const t = marcas(lo, hi, o.nMarcas || 5);
    lo = Math.min(lo, t.valores[0]); hi = Math.max(hi, t.valores[t.valores.length - 1]);
    const X = escala(0, n - 1, m.i, ancho - m.d);
    const Y = escala(lo, hi, alto - m.inf, m.s);
    const paso = (ancho - m.i - m.d) / Math.max(1, n - 1);

    // Franjas de verano (julio y agosto).
    if (o.verano !== false) {
      o.x.forEach((f, i) => {
        if (f.endsWith("-07")) {
          el("rect", { x: X(i) - paso / 2, y: m.s, width: paso * 2, height: alto - m.inf - m.s, fill: css("--verano") }, svg);
        }
      });
    }
    t.valores.forEach((v) => {
      el("line", { x1: m.i, x2: ancho - m.d, y1: Y(v), y2: Y(v), class: "rejilla" }, svg);
      texto(svg, m.i - 6, Y(v) + 4, o.fmtEje ? o.fmtEje(v) : fmt(v, decs(t.paso)) + (o.unidad || ""), { class: "eje", "text-anchor": "end" });
    });
    if (o.ref != null) el("line", { x1: m.i, x2: ancho - m.d, y1: Y(o.ref), y2: Y(o.ref), class: "ref" }, svg);
    // Eje X: años en enero.
    const anos = o.x.map((f, i) => [f, i]).filter(([f]) => f.endsWith("-01"));
    const cada = Math.ceil(anos.length / Math.max(2, Math.floor((ancho - m.i) / 52)));
    anos.forEach(([f, i], k) => {
      el("line", { x1: X(i), x2: X(i), y1: alto - m.inf, y2: alto - m.inf + 4, stroke: css("--linea") }, svg);
      if (k % cada === 0) texto(svg, X(i) + 2, alto - 8, f.slice(0, 4), { class: "eje" });
    });
    if (o.marcaX) {
      const i = o.x.indexOf(o.marcaX.fecha);
      if (i >= 0) {
        el("line", { x1: X(i), x2: X(i), y1: m.s, y2: alto - m.inf, class: "marca" }, svg);
        texto(svg, X(i) + 4, m.s + 11, o.marcaX.texto, { class: "eje nota" });
      }
    }
    o.series.forEach((s) => {
      let d = "";
      let abierto = false;
      s.valores.forEach((v, i) => {
        if (v == null) { abierto = false; return; }
        d += (abierto ? "L" : "M") + X(i).toFixed(1) + "," + Y(v).toFixed(1);
        abierto = true;
      });
      el("path", {
        d, fill: "none", stroke: s.color, "stroke-width": s.grosor || 2, "stroke-linejoin": "round",
        "stroke-dasharray": s.guiones ? "5 4" : "none", opacity: s.opacidad || 1,
      }, svg);
    });
    leyenda(cont, o.series.filter((s) => !s.sinLeyenda).map((s) => ({ nombre: s.nombreLeyenda || s.nombre, color: s.color, linea: true, guiones: s.guiones })));

    // Interacción: cursor vertical y tooltip con todas las series.
    const cursor = el("line", { x1: 0, x2: 0, y1: m.s, y2: alto - m.inf, class: "cursor", opacity: 0 }, svg);
    const puntos = o.series.map((s) => el("circle", { r: 3.5, fill: s.color, opacity: 0 }, svg));
    const capa = el("rect", { x: m.i, y: 0, width: ancho - m.i - m.d, height: alto, fill: "transparent" }, svg);
    function mover(ev) {
      const p = ev.touches ? ev.touches[0] : ev;
      const r = svg.getBoundingClientRect();
      const xv = ((p.clientX - r.left) / r.width) * ancho;
      const i = Math.max(0, Math.min(n - 1, Math.round((xv - m.i) / paso)));
      cursor.setAttribute("x1", X(i)); cursor.setAttribute("x2", X(i)); cursor.setAttribute("opacity", 1);
      let html = `<b>${fecha(o.x[i])}</b>`;
      o.series.forEach((s, k) => {
        const v = s.valores[i];
        if (v == null) { puntos[k].setAttribute("opacity", 0); return; }
        puntos[k].setAttribute("cx", X(i)); puntos[k].setAttribute("cy", Y(v)); puntos[k].setAttribute("opacity", 1);
        html += `<br><i style="background:${s.color}"></i>${s.nombre}: ${o.fmtTip ? o.fmtTip(v) : fmt(v, 2) + (o.unidad || "")}`;
      });
      mostrar(ev, html);
    }
    capa.addEventListener("mousemove", mover);
    capa.addEventListener("touchstart", mover, { passive: true });
    capa.addEventListener("touchmove", mover, { passive: true });
    capa.addEventListener("mouseleave", () => {
      ocultar(); cursor.setAttribute("opacity", 0); puntos.forEach((c) => c.setAttribute("opacity", 0));
    });
  }

  // Ancho de la columna de etiquetas: lo que ocupen (medido), con un tope relativo al gráfico.
  function anchoEtq(svg, filas, ancho, tope) {
    const t = texto(svg, 0, -100, "", { class: "etiqueta destacada" });
    let max = 0;
    filas.forEach((f) => { t.textContent = f.etq; max = Math.max(max, t.getComputedTextLength()); });
    t.remove();
    return Math.min(max + 14, ancho * (tope || 0.46));
  }
  // Recorta con "…" una etiqueta que no cabe.
  function recortar(nodo, max) {
    let s = nodo.textContent;
    if (nodo.getComputedTextLength() <= max) return;
    while (s.length > 4 && nodo.getComputedTextLength() > max) { s = s.slice(0, -1); nodo.textContent = s.trimEnd() + "…"; }
  }

  /* ---------------- Barras horizontales (divergentes) ---------------- */
  function barras(cont, filas, o = {}) {
    const fila = o.fila || 26;
    const alto = filas.length * fila + 30;
    const { svg, ancho } = lienzo(cont, alto, o.etiqueta);
    const etqAncho = anchoEtq(svg, filas, ancho);
    const vals = filas.map((f) => f.v);
    const lo = Math.min(0, ...vals), hi = Math.max(0, ...vals);
    const t = marcas(lo, hi, 4);
    const d0 = Math.min(lo, t.valores[0]), d1 = Math.max(hi, t.valores[t.valores.length - 1]);
    const margenValor = 58;
    const X = escala(d0, d1, etqAncho + (lo < 0 ? margenValor : 6), ancho - margenValor);
    t.valores.forEach((v) => {
      el("line", { x1: X(v), x2: X(v), y1: 4, y2: alto - 22, class: "rejilla" }, svg);
      texto(svg, X(v), alto - 6, o.fmtEje ? o.fmtEje(v) : fmt(v, decs(t.paso), true) + (o.unidad || ""), { class: "eje", "text-anchor": "middle" });
    });
    filas.forEach((f, i) => {
      const y = 6 + i * fila;
      const g = el("g", { class: "barra" }, svg);
      el("rect", { x: 0, y, width: ancho, height: fila, fill: "transparent" }, g);
      recortar(texto(g, etqAncho - 8, y + fila / 2 + 4, f.etq, { class: "etiqueta" + (f.destacada ? " destacada" : ""), "text-anchor": "end" }), etqAncho - 10);
      const x0 = X(0), x1 = X(f.v);
      el("rect", {
        x: Math.min(x0, x1), y: y + 4, width: Math.max(1, Math.abs(x1 - x0)), height: fila - 8, rx: 2,
        fill: f.color || css("--acento"), class: "activo",
      }, g);
      texto(g, f.v < 0 ? x1 - 5 : x1 + 5, y + fila / 2 + 4, fmt(f.v, o.dec ?? 2, true) + (o.unidad || ""), {
        class: "valor pequeno" + (f.destacada ? " destacada" : ""), "text-anchor": f.v < 0 ? "end" : "start",
      });
      if (f.tip) bindTip(g, f.tip);
    });
    el("line", { x1: X(0), x2: X(0), y1: 4, y2: alto - 22, stroke: css("--texto-2"), "stroke-width": 1 }, svg);
  }

  /* ---------------- Pares de barras (mujeres / hombres) ---------------- */
  function pares(cont, filas, o) {
    const fila = o.fila || 34;
    const alto = filas.length * fila + 30;
    const { svg, ancho } = lienzo(cont, alto, o.etiqueta);
    const etqAncho = anchoEtq(svg, filas, ancho);
    const vals = filas.flatMap((f) => [f.a, f.b]);
    const lo = Math.min(0, ...vals), hi = Math.max(0, ...vals);
    const t = marcas(lo, hi, 4);
    const d0 = Math.min(lo, t.valores[0]), d1 = Math.max(hi, t.valores[t.valores.length - 1]);
    const X = escala(d0, d1, etqAncho + (lo < 0 ? 54 : 6), ancho - 54);
    t.valores.forEach((v) => {
      el("line", { x1: X(v), x2: X(v), y1: 4, y2: alto - 22, class: "rejilla" }, svg);
      texto(svg, X(v), alto - 6, o.fmtEje ? o.fmtEje(v) : fmt(v, decs(t.paso), true) + (o.unidad || ""), { class: "eje", "text-anchor": "middle" });
    });
    const colores = o.colores;
    filas.forEach((f, i) => {
      const y = 6 + i * fila;
      const g = el("g", { class: "barra" }, svg);
      el("rect", { x: 0, y, width: ancho, height: fila, fill: "transparent" }, g);
      recortar(texto(g, etqAncho - 8, y + fila / 2 + 4, f.etq, { class: "etiqueta" + (f.destacada ? " destacada" : ""), "text-anchor": "end" }), etqAncho - 10);
      const alturaB = (fila - 8) / 2;
      [f.a, f.b].forEach((v, k) => {
        const x0 = X(0), x1 = X(v);
        const yb = y + 4 + k * alturaB;
        el("rect", { x: Math.min(x0, x1), y: yb, width: Math.max(1, Math.abs(x1 - x0)), height: alturaB - 1, rx: 1.5, fill: colores[k] }, g);
        texto(g, v < 0 ? x1 - 4 : x1 + 4, yb + alturaB - 3, fmt(v, o.dec ?? 1, true) + (o.unidad || ""), {
          class: "valor pequeno", "text-anchor": v < 0 ? "end" : "start", fill: colores[k],
        });
      });
      if (f.tip) bindTip(g, f.tip);
    });
    el("line", { x1: X(0), x2: X(0), y1: 4, y2: alto - 22, stroke: css("--texto-2"), "stroke-width": 1 }, svg);
    leyenda(cont, o.nombres.map((nombre, k) => ({ nombre, color: colores[k] })));
  }

  /* ---------------- Columnas (agrupadas o apiladas con signo) ---------------- */
  function columnas(cont, o) {
    const alto = o.alto || 280;
    const { svg, ancho } = lienzo(cont, alto, o.etiqueta);
    const etqs = o.x.map((x, i) => (o.etqX ? o.etqX(x, i) : x));
    const multilinea = etqs.some((e) => e && e.includes("\n"));
    const m = { i: 54, d: 10, s: 12, inf: multilinea ? 40 : 26 };
    const n = o.x.length;
    let lo = 0, hi = 0;
    for (let i = 0; i < n; i++) {
      if (o.apilado) {
        let pos = 0, neg = 0;
        o.series.forEach((s) => { const v = s.valores[i] || 0; if (v > 0) pos += v; else neg += v; });
        lo = Math.min(lo, neg); hi = Math.max(hi, pos);
      } else {
        o.series.forEach((s) => { const v = s.valores[i] || 0; lo = Math.min(lo, v); hi = Math.max(hi, v); });
      }
      if (o.total) { lo = Math.min(lo, o.total.valores[i]); hi = Math.max(hi, o.total.valores[i]); }
    }
    const t = marcas(lo, hi, 5);
    lo = Math.min(lo, t.valores[0]); hi = Math.max(hi, t.valores[t.valores.length - 1]);
    const Y = escala(lo, hi, alto - m.inf, m.s);
    const banda = (ancho - m.i - m.d) / n;
    t.valores.forEach((v) => {
      el("line", { x1: m.i, x2: ancho - m.d, y1: Y(v), y2: Y(v), class: "rejilla" }, svg);
      texto(svg, m.i - 6, Y(v) + 4, (o.fmtEje || ((x) => fmt(x, decs(t.paso))))(v) + (o.unidad || ""), { class: "eje", "text-anchor": "end" });
    });
    const k = o.apilado ? 1 : o.series.length;
    const anchoCol = Math.min(34, (banda * 0.78) / k);
    for (let i = 0; i < n; i++) {
      const g = el("g", { class: "barra" }, svg);
      const cx = m.i + banda * (i + 0.5);
      el("rect", { x: cx - banda / 2, y: m.s, width: banda, height: alto - m.s - m.inf, fill: "transparent" }, g);
      if (o.resaltar && o.resaltar(o.x[i])) {
        el("rect", { x: cx - banda / 2, y: m.s, width: banda, height: alto - m.s - m.inf, fill: css("--fondo-2") }, g);
      }
      let pos = 0, neg = 0;
      o.series.forEach((s, j) => {
        const v = s.valores[i];
        if (v == null) return;
        let y0, y1, x;
        if (o.apilado) {
          if (v >= 0) { y0 = pos; y1 = pos + v; pos = y1; } else { y0 = neg; y1 = neg + v; neg = y1; }
          x = cx - anchoCol / 2;
        } else {
          y0 = 0; y1 = v; x = cx - (anchoCol * k) / 2 + j * anchoCol;
        }
        el("rect", {
          x, y: Math.min(Y(y0), Y(y1)), width: anchoCol - (o.apilado ? 0 : 1),
          height: Math.max(1, Math.abs(Y(y1) - Y(y0))), fill: s.color, rx: 1.5,
        }, g);
      });
      if (o.total) {
        el("circle", { cx, cy: Y(o.total.valores[i]), r: 4, fill: css("--fondo"), stroke: css("--texto"), "stroke-width": 2 }, g);
      }
      const etq = etqs[i];
      if (etq) {
        const lineas = etq.split("\n");
        const tx = texto(g, cx, alto - m.inf + 16, "", { class: "eje", "text-anchor": "middle" });
        lineas.forEach((l, k) => { const ts = el("tspan", { x: cx, dy: k ? 14 : 0 }, tx); ts.textContent = l; });
      }
      bindTip(g, () => {
        let html = `<b>${o.tituloTip ? o.tituloTip(o.x[i]) : o.x[i]}</b>`;
        o.series.forEach((s) => {
          html += `<br><i style="background:${s.color}"></i>${s.nombre}: ${(o.fmtTip || ((v) => fmt(v, 2)))(s.valores[i])}${o.unidad || ""}`;
        });
        if (o.total) html += `<br>○ ${o.total.nombre}: <b>${(o.fmtTip || ((v) => fmt(v, 2)))(o.total.valores[i])}${o.unidad || ""}</b>`;
        return html;
      });
    }
    el("line", { x1: m.i, x2: ancho - m.d, y1: Y(0), y2: Y(0), stroke: css("--texto-2"), "stroke-width": 1 }, svg);
    const items = o.series.map((s) => ({ nombre: s.nombre, color: s.color }));
    if (o.total) items.push({ nombre: "○ " + o.total.nombre, color: "transparent" });
    leyenda(cont, items);
  }

  window.G = { lineas, barras, pares, columnas, fmt, fmtN, fecha, css, mostrar, ocultar, bindTip };
})();
