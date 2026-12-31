/* Trilhos: as ligações de um diagrama feito com HTML. O texto e as caixas são da página; aqui só se mede onde elas estão e se
   desenha o caminho entre uma e outra, sempre em linha reta com canto redondo, com a seta inteira na ponta.
   const t = Trilhos(svg, [{ id, de: [elemento, "direita", 0.5], para: [elemento, "esquerda", 0.5], volta: 40, rotulo }]);
     lado: direita, esquerda, cima ou baixo; o número é a posição ao longo desse lado, de 0 a 1.
     volta: quando os dois lados olham para o mesmo rumo, quanto o caminho se afasta antes de voltar.
   t.acender({ id: "vivo" | "fechado" | "" }, animar): vivo corre blocos pelo caminho; fechado mostra a barra que impede a passagem. */
const Trilhos = (svg, ligacoes, { grossura = 5, raio = 12, folga = 8 } = {}) => {
  const NS = "http://www.w3.org/2000/svg", novo = (t, a = {}) => { const e = document.createElementNS(NS, t); for (const [k, v] of Object.entries(a)) e.setAttribute(k, v); return e; };
  const RUMO = { direita: [1, 0], esquerda: [-1, 0], cima: [0, -1], baixo: [0, 1] }, caixa = svg.parentElement, PONTA = grossura * 2.6;
  const feitos = {}; let estado = {}, corrida = 0;
  const ponto = ([e, lado, k = 0.5], c) => { const r = e.getBoundingClientRect(), [dx, dy] = RUMO[lado]; return [(dx ? (dx > 0 ? r.right : r.left) : r.left + r.width * k) - c.left + dx * folga, (dy ? (dy > 0 ? r.bottom : r.top) : r.top + r.height * k) - c.top + dy * folga]; };
  function cantos(l, c) {
    const a = ponto(l.de, c), b = ponto(l.para, c), [ax, ay] = RUMO[l.de[1]], [bx, by] = RUMO[l.para[1]];
    if (ax === bx && ay === by) { // mesma direção: sai, anda ao lado e volta
      if (ax) { const x = ax > 0 ? Math.max(a[0], b[0]) + l.volta : Math.min(a[0], b[0]) - l.volta; return [a, [x, a[1]], [x, b[1]], b]; }
      const y = ay > 0 ? Math.max(a[1], b[1]) + l.volta : Math.min(a[1], b[1]) - l.volta; return [a, [a[0], y], [b[0], y], b];
    }
    if (ax && bx) { if (Math.abs(a[1] - b[1]) < 2) return [a, [b[0], a[1]]]; const x = (a[0] + b[0]) / 2; return [a, [x, a[1]], [x, b[1]], b]; }
    if (ay && by) { if (Math.abs(a[0] - b[0]) < 2) return [a, [a[0], b[1]]]; const y = (a[1] + b[1]) / 2; return [a, [a[0], y], [b[0], y], b]; }
    return ax ? [a, [b[0], a[1]], b] : [a, [a[0], b[1]], b];
  }
  function caminho(p) {
    let d = `M${p[0]}`;
    for (let i = 1; i < p.length; i++) {
      const [x, y] = p[i], [x0, y0] = p[i - 1], n = p[i + 1]; if (!n) { d += `L${x} ${y}`; break; }
      const r = Math.min(raio, Math.hypot(x - x0, y - y0) / 2, Math.hypot(n[0] - x, n[1] - y) / 2), u = (q) => { const m = Math.hypot(q[0] - x, q[1] - y) || 1; return [x + ((q[0] - x) / m) * r, y + ((q[1] - y) / m) * r]; };
      d += `L${u([x0, y0])}Q${x} ${y} ${u(n)}`;
    }
    return d;
  }
  // as peças nascem uma vez só; ao medir de novo elas mudam de lugar, e o que está em movimento não recomeça
  svg.replaceChildren();
  for (const l of ligacoes) {
    const g = novo("g", { class: "trilho", "data-id": l.id, "data-estado": "" }), linha = novo("path", { "stroke-width": grossura, class: "leito" }), viva = novo("path", { "stroke-width": grossura, class: "aceso", pathLength: 1 }), seta = novo("path", { class: "ponta" }), barra = novo("rect", { class: "barra", rx: 2 });
    g.append(linha, viva, seta, barra); svg.append(g); feitos[l.id] = { g, linha, viva, seta, barra };
  }
  const por = (e, a) => { for (const [k, v] of Object.entries(a)) e.setAttribute(k, v); };
  function medir() {
    const c = caixa.getBoundingClientRect(); por(svg, { viewBox: `0 0 ${c.width} ${c.height}`, width: c.width, height: c.height });
    for (const l of ligacoes) {
      const p = cantos(l, c), fim = p.at(-1), ant = p.at(-2), m = Math.hypot(fim[0] - ant[0], fim[1] - ant[1]) || 1, ux = (fim[0] - ant[0]) / m, uy = (fim[1] - ant[1]) / m, corta = [fim[0] - ux * PONTA * 0.8, fim[1] - uy * PONTA * 0.8], d = caminho([...p.slice(0, -1), corta]), { linha, viva, seta, barra } = feitos[l.id], h = PONTA * 0.62;
      por(linha, { d }); por(viva, { d }); por(seta, { d: `M${fim} L${fim[0] - ux * PONTA - uy * h} ${fim[1] - uy * PONTA + ux * h} L${fim[0] - ux * PONTA + uy * h} ${fim[1] - uy * PONTA - ux * h}Z` });
      const mx = (p[0][0] + fim[0]) / 2, my = (p[0][1] + fim[1]) / 2, deitado = Math.abs(ux) > Math.abs(uy); por(barra, { x: mx - (deitado ? 3.5 : 15), y: my - (deitado ? 15 : 3.5), width: deitado ? 7 : 30, height: deitado ? 30 : 7 });
      if (l.rotulo) { l.rotulo.style.left = p[1][0] + (p[2] ? (p[2][0] - p[1][0]) / 2 : 0) + "px"; l.rotulo.style.top = p[1][1] + "px"; }
    }
  }
  const pintar = () => { for (const [id, { g }] of Object.entries(feitos)) g.dataset.estado = estado[id] ?? ""; };
  function correr(ids) {
    const vez = ++corrida, inicio = performance.now(), DURA = 1500, N = 5, T = grossura * 2.1;
    svg.querySelectorAll(".vagao").forEach((v) => v.remove());
    const vagoes = ids.filter((id) => feitos[id]).flatMap((id) => { const { g, linha } = feitos[id]; return Array.from({ length: N }, (_, i) => { const v = novo("rect", { class: "vagao", width: T, height: T, x: -T / 2, y: -T / 2, rx: T * 0.16, opacity: 0 }); g.append(v); return { v, linha, i }; }); });
    const passo = (agora) => {
      if (vez !== corrida) return; const t = (agora - inicio) / DURA;
      for (const { v, linha, i } of vagoes) { const k = t * 1.6 - i * 0.12; if (k <= 0 || k >= 1) { v.setAttribute("opacity", 0); continue; } const p = linha.getPointAtLength(linha.getTotalLength() * k); v.setAttribute("transform", `translate(${p.x} ${p.y})`); v.setAttribute("opacity", Math.min(1, k * 8, (1 - k) * 8)); }
      if (t < 1) requestAnimationFrame(passo); else vagoes.forEach(({ v }) => v.remove());
    };
    requestAnimationFrame(passo);
  }
  const olho = new ResizeObserver(medir); olho.observe(caixa); medir();
  return { medir, soltar() { olho.disconnect(); corrida++; svg.replaceChildren(); }, acender(novoEstado, animar = true) { estado = novoEstado; pintar(); if (animar && !matchMedia("(prefers-reduced-motion: reduce)").matches) correr(Object.keys(estado).filter((id) => estado[id] === "vivo")); } };
};
