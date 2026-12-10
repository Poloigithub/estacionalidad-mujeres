/* Montaje de la web: conecta window.DATOS con los gráficos de graficos.js. */
(function () {
  const D = window.DATOS;
  const { fmt, fmtN, css } = G;
  const $ = (s) => document.querySelector(s);
  const col = () => ({
    m: css("--mujeres"), h: css("--hombres"), fd: css("--serie-3"), temp: css("--serie-4"),
    neutro: css("--neutro"), acento: css("--acento"), texto: css("--texto-2"),
  });
  const CORTOS = {
    "Act. artísticas y recreativas": "Act. recreativas",
    "Act. profesionales y técnicas": "Act. profesionales",
    "Act. administrativas y auxiliares": "Act. administrativas",
    "Información y comunicaciones": "Información y comunic.",
    "Agricultura, ganadería y pesca": "Agricultura y pesca",
    "Actividades financieras y seguros": "Finanzas y seguros",
    "Transporte y almacenamiento": "Transporte",
    "Actividades inmobiliarias": "Inmobiliarias",
    "Sanidad y servicios sociales": "Sanidad y serv. sociales",
    "Hogares empleadores (RG)": "Hogares empleadores",
    "Organismos extraterritoriales": "Org. extraterritoriales",
  };
  const corto = (s) => { const c = s.replace(/^[A-Z]\. /, "").replace(/"/g, ""); return CORTOS[c] || c; };

  // Botones tipo interruptor: marca el pulsado y devuelve su dataset.
  function interruptor(sel, alCambiar) {
    const cont = $(sel);
    cont.querySelectorAll("button").forEach((b) =>
      b.addEventListener("click", () => {
        cont.querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", x === b));
        alCambiar(b.dataset);
      })
    );
    const activo = cont.querySelector('button[aria-pressed="true"]');
    return () => activo && cont.querySelector('button[aria-pressed="true"]').dataset;
  }

  // Cuota de hombres = 100 − cuota de mujeres (los asalariados son mujeres + hombres).
  const espejo = (v) => (v == null ? null : Math.round((100 - v) * 100) / 100);

  /* 1. España */
  let desdeEsp = "2012-01";
  function gEspana() {
    const c = col();
    const s = D.serie;
    const i0 = s.fechas.indexOf(desdeEsp);
    G.lineas($("#g-espana"), {
      x: s.fechas.slice(i0),
      series: [
        { nombre: "Mujeres", valores: s.series["España"].slice(i0), color: c.m, grosor: 2 },
        { nombre: "Hombres", valores: s.series["España"].slice(i0).map(espejo), color: c.h, grosor: 2 },
        { nombre: "Mujeres, media 12 meses", nombreLeyenda: "Media móvil 12 meses", valores: s.ma12["España"].slice(i0), color: c.neutro, grosor: 1.5, guiones: true },
        { nombre: "Hombres, media 12 meses", valores: s.ma12["España"].slice(i0).map(espejo), color: c.neutro, grosor: 1.5, guiones: true, sinLeyenda: true },
      ],
      ref: 50, unidad: " %", alto: 340, etiqueta: "Cuota de mujeres y de hombres en la afiliación asalariada en España",
    });
  }
  interruptor("#b-espana", (d) => { desdeEsp = d.desde; gEspana(); });

  /* 2. Comunidades */
  function gRanking() {
    const c = col();
    const filas = D.ranking.filter((f) => f.ccaa !== "España").sort((a, b) => b.dif - a.dif).map((f) => ({
      etq: f.ccaa, v: f.dif, color: f.dif >= 0 ? c.m : c.neutro,
      tip: `<b>${f.ccaa}</b><br>Cuota 2025: ${fmt(f.c2025, 2)} %<br>Cuota 2012: ${fmt(f.c2012, 2)} %<br>Cambio: ${fmt(f.cambio, 2, true)} pp<br>Diferencia con España: ${fmt(f.dif, 2, true)} pp`,
    }));
    G.barras($("#g-ranking"), filas, { unidad: "", dec: 2, etqAncho: 170, fila: 23, etiqueta: "Diferencia con España por comunidad" });
  }
  const sel = $("#s-ccaa");
  D.ranking.filter((f) => f.ccaa !== "España").map((f) => f.ccaa).sort((a, b) => a.localeCompare(b, "es"))
    .forEach((n) => { const o = document.createElement("option"); o.value = o.textContent = n; sel.appendChild(o); });
  sel.value = "Cataluña";
  function gCcaa() {
    const c = col();
    const s = D.serie;
    G.lineas($("#g-ccaa"), {
      x: s.fechas,
      series: [
        { nombre: `${sel.value} · mujeres`, nombreLeyenda: "Mujeres", valores: s.series[sel.value], color: c.m, grosor: 2 },
        { nombre: `${sel.value} · hombres`, nombreLeyenda: "Hombres", valores: s.series[sel.value].map(espejo), color: c.h, grosor: 2 },
        { nombre: "España · mujeres", nombreLeyenda: "España (mujeres y hombres)", valores: s.series["España"], color: c.neutro, grosor: 1.4, guiones: true },
        { nombre: "España · hombres", valores: s.series["España"].map(espejo), color: c.neutro, grosor: 1.4, guiones: true, sinLeyenda: true },
      ],
      ref: 50, unidad: " %", alto: 340, etiqueta: "Cuota de mujeres: comunidad frente a España",
    });
  }
  sel.addEventListener("change", gCcaa);

  // Tabla ordenable
  let orden = { k: "c2025", asc: false };
  function tRanking() {
    const filas = [...D.ranking].sort((a, b) => {
      const va = a[orden.k], vb = b[orden.k];
      const r = typeof va === "string" ? va.localeCompare(vb, "es") : va - vb;
      return orden.asc ? r : -r;
    });
    $("#t-ranking tbody").innerHTML = filas.map((f) => `<tr class="${f.ccaa === "España" ? "espana" : ""}">
      <td>${f.ccaa}</td><td>${fmt(f.c2012, 2)}</td><td><b>${fmt(f.c2025, 2)}</b></td>
      <td>${fmt(f.dif, 2, true)}</td><td>${fmt(f.cambio, 2, true)}</td><td>${fmt(f.amplitud, 2)}</td></tr>`).join("");
  }
  document.querySelectorAll("#t-ranking th.ordenable").forEach((th) =>
    th.addEventListener("click", () => {
      const k = th.dataset.k;
      orden = { k, asc: orden.k === k ? !orden.asc : k === "ccaa" };
      tRanking();
    })
  );

  /* 3. Mapa de calor */
  function tCalor() {
    const A = D.amplitud;
    const max = Math.max(...A.filas.flatMap((f) => f.valores.filter((v) => v != null && v < 3)));
    const base = css("--mujeres");
    const celda = (v, cls = "") => {
      if (v == null) return `<td>—</td>`;
      const a = Math.min(1, v / max);
      const claro = a < 0.55;
      return `<td class="${cls}" style="background:color-mix(in srgb, ${base} ${Math.round(a * 85)}%, transparent);color:${claro ? "var(--texto)" : "#fff"}" title="${fmt(v, 2)} pp">${fmt(v, 2)}</td>`;
    };
    let html = `<thead><tr><th></th>${A.anos.map((a) => `<th>${a.slice(2)}</th>`).join("")}<th>Media</th></tr></thead><tbody>`;
    A.filas.forEach((f) => {
      html += `<tr class="${f.ccaa === "España" ? "espana" : ""}"><td>${f.ccaa}</td>${f.valores.map((v) => celda(v)).join("")}${celda(f.media, "media")}</tr>`;
    });
    $("#t-calor").innerHTML = html + "</tbody>";
  }

  /* 4. Sectores */
  let unidadPares = "pct";
  function gPares() {
    const c = col();
    const abs = unidadPares === "abs";
    const km = abs ? "am" : "pm", kh = abs ? "ah" : "ph";
    const filas = [...D.secJunAgo].filter((s) => s.cod !== "U").sort((a, b) => a[km] - b[km]).map((s) => ({
      etq: `${corto(s.nombre)} (${fmt(s.fem, 0)} %)`, a: s[km], b: s[kh], destacada: s.cod === "P",
      tip: `<b>${s.nombre}</b><br>Mujeres en el sector: ${fmt(s.fem, 1)} %<br><i style="background:${c.m}"></i>Mujeres: ${fmtN(s.am, true)} (${fmt(s.pm, 2, true)} %)<br><i style="background:${c.h}"></i>Hombres: ${fmtN(s.ah, true)} (${fmt(s.ph, 2, true)} %)`,
    }));
    $("#tit-pares").textContent = `Variación de la afiliación de junio a agosto, por sexo y sector (${abs ? "personas" : "%"})`;
    G.pares($("#g-pares"), filas, abs
      ? { nombres: ["Mujeres", "Hombres"], colores: [c.m, c.h], dec: 0, fila: 32,
          fmtEje: (v) => (v === 0 ? "0" : fmt(v / 1000, 0, true) + " mil"),
          etiqueta: "Variación de junio a agosto por sexo y sector, en personas" }
      : { nombres: ["Mujeres", "Hombres"], colores: [c.m, c.h], unidad: " %", dec: 1, fila: 32,
          etiqueta: "Variación de junio a agosto por sexo y sector, en porcentaje" });
  }
  interruptor("#b-pares", (d) => { unidadPares = d.u; gPares(); });

  let nivelAport = "sec";
  function gAport() {
    const c = col();
    const fuente = nivelAport === "sec" ? D.secJunAgo.filter((s) => s.cod !== "U") : D.divisiones;
    const filas = [...fuente].sort((a, b) => a.aport - b.aport).map((s) => ({
      etq: nivelAport === "sec" ? corto(s.nombre) : s.nombre.replace(/;.*$/, "").slice(0, 44),
      v: s.aport, color: s.aport < 0 ? c.m : c.neutro, destacada: /Educación|comidas/.test(s.nombre),
      tip: `<b>${s.nombre}</b><br>Aportación a la cuota: ${fmt(s.aport, 3, true)} pp<br>Mujeres en el sector: ${fmt(s.fem, 1)} %<br>Mujeres: ${fmtN(s.am, true)} (${fmt(s.pm, 2, true)} %)<br>Hombres: ${fmtN(s.ah, true)} (${fmt(s.ph, 2, true)} %)`,
    }));
    G.barras($("#g-aport"), filas, { dec: 3, etqAncho: 270, fila: 24, etiqueta: "Aportación de cada sector a la cuota" });
  }
  interruptor("#b-aport", (d) => { nivelAport = d.n; gAport(); });


  /* 5. Pública o privada */
  const miles = (v) => (v === 0 ? "0" : fmt(v / 1000, 0, true) + " mil");
  function gPubPriv() {
    const c = col();
    const p = D.publicaPrivada;
    G.lineas($("#g-pubpriv"), {
      x: p.fechas,
      series: [
        { nombre: "Privada y concertada", valores: p.privado, color: c.m, grosor: 2 },
        { nombre: "Pública", valores: p.publico, color: c.h, grosor: 2 },
      ],
      fmtTip: (v) => fmtN(v), fmtEje: (v) => (v === 0 ? "0" : fmt(v / 1000, 0) + " mil"), alto: 300,
      etiqueta: "Afiliación en Educación pública y privada",
    });
  }
  function gPubPrivAnual() {
    const c = col();
    const a = D.publicaPrivada.anual;
    G.columnas($("#g-pubpriv-anual"), {
      x: a.map((f) => String(f.ano)),
      series: [
        { nombre: "Privada y concertada", valores: a.map((f) => f.priv), color: c.m },
        { nombre: "Pública", valores: a.map((f) => f.pub), color: c.h },
      ],
      alto: 260, fmtEje: miles, resaltar: (x) => +x >= 2022,
      etqX: (x, i) => (i % 2 === 0 || window.innerWidth > 600 ? "’" + x.slice(2) : ""),
      etiqueta: "Variación de junio a agosto en Educación pública y privada",
    });
    // Tooltip más completo con porcentajes
    $("#g-pubpriv-anual").querySelectorAll("g.barra").forEach((g, i) => {
      const f = a[i];
      G.bindTip(g, `<b>Verano ${f.ano}</b><br><i style="background:${c.m}"></i>Privada: ${fmtN(f.priv, true)} (${fmt(f.ppriv, 1, true)} %)<br><i style="background:${c.h}"></i>Pública: ${fmtN(f.pub, true)} (${fmt(f.ppub, 1, true)} %)<br>Peso de la pública en junio: ${fmt(f.cuota, 1)} %`);
    });
  }
  function tPubPriv() {
    const filas = D.publicaPrivada.divisiones;
    $("#t-pubpriv").innerHTML = `<thead><tr><th>División</th><th>% público</th><th>Pública jun→ago</th><th>Privada jun→ago</th></tr></thead><tbody>` +
      filas.map((f) => `<tr><td>${f.nombre}</td><td>${fmt(f.cuota, 1)}</td><td>${fmtN(f.pub, true)} <span class="nota">(${fmt(f.ppub, 1, true)} %)</span></td><td>${fmtN(f.priv, true)} <span class="nota">(${fmt(f.ppriv, 1, true)} %)</span></td></tr>`).join("") +
      "</tbody>";
  }

  /* 6. Septiembre */
  function gSept() {
    const c = col();
    G.columnas($("#g-sept"), {
      x: D.descJunAgo.map((f) => String(f.ano)),
      series: [
        { nombre: "Junio → agosto", valores: D.descJunAgo.map((f) => f.dcuota), color: c.m },
        { nombre: "Agosto → septiembre", valores: D.descAgoSep.map((f) => f.dcuota), color: c.fd },
      ],
      unidad: " pp", alto: 260, fmtTip: (v) => fmt(v, 3, true),
      etqX: (a, i) => (i % 2 === 0 || window.innerWidth > 600 ? "’" + a.slice(2) : ""),
      etiqueta: "Variación de la cuota en verano y en septiembre",
    });
  }

  /* 7. Reforma */
  let sexoContrato = "Mujeres";
  function gContrato() {
    const c = col();
    const k = D.contrato;
    G.lineas($("#g-contrato"), {
      x: k.fechas,
      series: [
        { nombre: "Fijo discontinuo", valores: k[`Fijo discontinuo|${sexoContrato}`], color: c.fd, grosor: 2 },
        { nombre: "Temporal", valores: k[`Temporal|${sexoContrato}`], color: c.temp, grosor: 2 },
      ],
      fmtTip: (v) => fmtN(v), alto: 300, yMin: 0, fmtEje: (v) => (v === 0 ? "0" : v >= 1e6 ? fmt(v / 1e6, 1) + " M" : fmt(v / 1000, 0) + " mil"),
      marcaX: { fecha: "2022-01", texto: "Reforma laboral" },
      etiqueta: "Afiliación por contrato fijo discontinuo y temporal",
    });
  }
  function gPrePost() {
    const c = col();
    const orden = ["Fijo discontinuo", "Temporal", "Indefinido T. Parcial", "Indefinido T. Completo", "Otros (funcionarios RG/asim.)"];
    const f = (etapa, cont) => D.prePost.find((p) => p.etapa === etapa && p.contrato === cont && p.sexo === sexoContrato);
    G.columnas($("#g-prepost"), {
      x: orden,
      series: [
        { nombre: "2012–2021", valores: orden.map((o) => f("2012–2021", o).abs), color: c.neutro },
        { nombre: "2022–2025", valores: orden.map((o) => f("2022–2025", o).abs), color: sexoContrato === "Mujeres" ? c.m : c.h },
      ],
      alto: 260, fmtTip: (v) => fmtN(v, true), fmtEje: (v) => (v === 0 ? "0" : fmt(v / 1000, 0) + " mil"),
      etqX: (o) => ({ "Fijo discontinuo": "Fijo\ndiscontinuo", Temporal: "Temporal", "Indefinido T. Parcial": "Indef.\nparcial", "Indefinido T. Completo": "Indef.\ncompleto", "Otros (funcionarios RG/asim.)": "Otros" })[o],
      etiqueta: "Variación de junio a agosto por contrato, antes y después de la reforma",
    });
  }
  interruptor("#b-contrato", (d) => { sexoContrato = d.s; gContrato(); gPrePost(); });

  function gBajas() {
    const c = col();
    const b = D.bajas.filter((f) => f.ano >= 2013);
    G.columnas($("#g-bajas"), {
      x: b.map((f) => String(f.ano)),
      series: [
        { nombre: "Fin de contrato temporal (93)", valores: b.map((f) => f.c93), color: c.temp },
        { nombre: "Pase a inactividad de fijo discontinuo (94)", valores: b.map((f) => f.c94), color: c.fd },
      ],
      alto: 260, fmtTip: (v) => fmtN(v), fmtEje: (v) => (v === 0 ? "0" : fmt(v / 1000, 0) + " mil"),
      resaltar: (a) => +a >= 2022,
      etqX: (a, i) => (i % 2 === 0 || window.innerWidth > 600 ? "’" + a.slice(2) : ""),
      etiqueta: "Bajas de verano por causa",
    });
  }

  /* 8. SEPE */
  let sexoSepe = "Mujeres";
  function gSepe() {
    const c = col();
    const s = D.sepeMensual[sexoSepe];
    const i0 = s.fechas.indexOf("2022-01");
    G.lineas($("#g-sepe"), {
      x: s.fechas.slice(i0),
      series: [
        { nombre: "Variación de fijos discontinuos en alta (Seg. Social)", valores: s.fd.slice(i0), color: c.fd, grosor: 2 },
        { nombre: "Variación de demandantes con relación laboral (SEPE)", valores: s.sepe.slice(i0), color: c.temp, grosor: 2 },
      ],
      ref: 0, fmtTip: (v) => fmtN(v, true), alto: 300, fmtEje: (v) => (v === 0 ? "0" : fmt(v / 1000, 0, true) + " mil"),
      etiqueta: "Variaciones mensuales de afiliación y SEPE",
    });
  }
  interruptor("#b-sepe", (d) => { sexoSepe = d.s; gSepe(); });

  function gSepeSec() {
    const c = col();
    const filas = D.sepeSectores.filter((s) => s.m + s.h > 1500).map((s) => ({
      etq: `${corto(s.nombre)} (${fmt(s.fem, 0)} %)`, a: s.m, b: s.h, destacada: s.cod === "P",
      tip: `<b>${s.nombre}</b><br>Mujeres: ${fmtN(s.m, true)}<br>Hombres: ${fmtN(s.h, true)}`,
    }));
    G.pares($("#g-sepe-sec"), filas, {
      nombres: ["Mujeres", "Hombres"], colores: [c.m, c.h], dec: 0, etqAncho: 260, fila: 32, fmtEje: (v) => (v === 0 ? "0" : fmt(v / 1000, 0, true) + " mil"),
      etiqueta: "Subida de demandantes con relación laboral por sector",
    });
  }

  /* Navegación: marca la sección activa */
  const enlaces = [...document.querySelectorAll("nav.indice a")];
  const secciones = [...document.querySelectorAll("main section[id]")];
  function marcarActiva() {
    const lim = window.innerHeight * 0.3;
    let actual = null;
    secciones.forEach((s) => { if (s.getBoundingClientRect().top <= lim) actual = s.id; });
    enlaces.forEach((a) => a.classList.toggle("activa", a.getAttribute("href") === "#" + actual));
  }
  window.addEventListener("scroll", marcarActiva, { passive: true });
  marcarActiva();

  function todo() {
    gEspana(); gRanking(); gCcaa(); gPares(); gAport(); gPubPriv(); gPubPrivAnual(); gSept();
    gContrato(); gPrePost(); gBajas(); gSepe(); gSepeSec();
  }
  tRanking(); tCalor(); tPubPriv(); todo();
  let ancho = window.innerWidth, t;
  window.addEventListener("resize", () => {
    if (window.innerWidth === ancho) return;
    ancho = window.innerWidth;
    clearTimeout(t); t = setTimeout(todo, 150);
  });
})();
