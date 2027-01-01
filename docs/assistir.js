/* Reproduz uma execução gravada, peça por peça. Nada aqui é inventado: cada bloco vem de dados.js.
   Tudo depende só do instante t, então a mesma tela serve ao vivo e para gravar vídeo (?gravar=1). */
const { Mesa, ALTURA, sorteio } = MesaDosBlocos;
const parametros = new URLSearchParams(location.search), GRAVAR = parametros.has("gravar");
const $ = (id) => document.getElementById(id);
const CASOS = {
  politica: { nome: "Base em dia", pergunta: 17, armadilha: 16, nota: 13, abre: "A IA aprendeu o documento ou está inventando?", sub: "Criei o Teste de Conhecimento da IA para sabermos isso antes de confiar na base, e aqui ele roda com a política de dados de uma empresa fictícia." },
  antiga: { nome: "Base desatualizada", pergunta: 17, armadilha: 16, nota: 16, abre: "E se a base da sua IA estiver desatualizada?", sub: "Para testar, ela estudou a versão antiga de uma política e fez a prova da versão nova." },
  lgpd: { nome: "Lei conhecida", pergunta: 13, armadilha: 1, nota: 30, abre: "Toda IA precisa de uma base de conhecimento?", sub: "Testei com a LGPD, artigos 1º a 22, que o modelo já conhecia antes de estudar." },
};
const QUEM = ["sem_material", "so_notas", "com_documento"], NOMES = { sem_material: "Sem material", so_notas: "Só com as notas", com_documento: "Só com o documento" };
const NOTA = { certa: "Certa", parcial: "Pela metade", errada: "Errada", nao_soube: "Não soube", evitou: "Evitou", inventou: "Inventou" };
const VEREDITO = { aprovada: "Aprovada", dispensavel: "Confiável, mas dispensável", reprovada: "Reprovada", inconclusiva: "Inconclusiva" };
// instante em que cada etapa começa; a última marca é o fim
const T = [0, 3.8, 8.6, 16, 24.2, 32.2, 41.8, 54], FIM = T[7], VEREDITO_EM = T[6] + 4.6;
const ETAPAS = ["Abertura", "Divide", "Estuda", "Monta a prova", "Responde", "Corrige às cegas", "Decide"];
const P = 1.12, CHAO = ALTURA / 2, pct = (v) => Math.round(v * 100) + "%";
const limpo = (t) => String(t).replace(/&/g, "&amp;").replace(/</g, "&lt;");
const modelo = (id) => id.replace(/^claude-(\w)(\w+)-(\d)-(\d)$/, (_, a, b, c, d) => `Claude ${a.toUpperCase()}${b} ${c}.${d}`);
// só a primeira frase da resposta; referência entre parênteses vira reticências
const curta = (t) => limpo(t.split(/(?<=\.)\s(?=[A-ZÀ-Ú])/)[0].replace(/ \(.*$/, "…"));
const tempo = (s) => (s < 60 ? `${s} s` : `${Math.floor(s / 60)} min ${String(s % 60).padStart(2, "0")} s`);

let mesa, blocos = [], rotulos = [], caso, exec, emPe;

/* ---------- a cena ---------- */
function escolher(id) {
  caso = CASOS[id] ? id : "politica"; exec = DADOS.execucoes.find((e) => e.cenario === caso && e.semente === 1);
  blocos = []; escrever(CASOS[caso], exec.bastidores);
}
function montar() {
  const c = CASOS[caso], b = exec.bastidores, l = $("palco").clientWidth, a = $("palco").clientHeight; emPe = a > l;
  const tela = $("mesa").cloneNode(); $("mesa").replaceWith(tela); mesa?.r.dispose(); mesa?.r.forceContextLoss();
  mesa = new Mesa(tela, { fundo: "grafite", densidade: GRAVAR ? 1 : undefined, guardar: GRAVAR }); mesa.medir(l, a);
  rotulos = [];
  // a câmera usa só o espaço que o texto daquela etapa deixa livre
  const piso = $("palco").querySelector(".pe").offsetTop / a - 0.02;
  const livre = (e) => { const s = e === 6 && blocos[7].s.offsetHeight > blocos[6].s.offsetHeight ? blocos[7].s : blocos[e].s; return emPe ? [0.05, Math.min(0.62, (s.offsetTop + s.offsetHeight) / a + 0.035), 0.95, piso] : [(s.offsetLeft + s.offsetWidth) / l + 0.035, 0.09, 0.965, piso]; };
  const vista = (e, t, dur, regiao, altura, giro = 0) => mesa.vista(t, dur, { regiao, livre: livre(e), altura, giro });
  const rotulo = (texto, ponto, de, ate, classe = "") => rotulos.push({ texto, ponto, de, ate, classe });
  const lugar = (i, n, cols, cx, cz, passo = P) => { const linhas = Math.ceil(n / cols); return { x: cx + ((i % cols) - (cols - 1) / 2) * passo, z: cz + (Math.floor(i / cols) - (linhas - 1) / 2) * passo }; };

  /* 1. o documento: peças soltas entram em ordem */
  const n = b.trechos, cols = n > 40 ? (emPe ? 12 : 10) : emPe ? 9 : 7, linhas = Math.ceil(n / cols), meiaL = (cols * P) / 2, meiaA = (linhas * P) / 2;
  const doc = Array.from({ length: n }, (_, i) => {
    const q = lugar(i, n, cols, 0, 0), s = (k) => sorteio(i + 1, k), t = T[1] - 0.5 + (i / n) * 1.9;
    return mesa.peca({ x: (s(41) - 0.5) * meiaL * 2.5, z: (s(42) - 0.5) * meiaA * 2.5, y: CHAO + 0.2 + s(43) * 1.5, rx: (s(44) - 0.5) * 0.7, rz: (s(45) - 0.5) * 0.7, ry: s(46) * 3 }).ir(t, 1.1, { ...q, y: CHAO, rx: 0, rz: 0, ry: 0 }, { salto: 0.7 });
  });
  vista(0, 0, 0, [-meiaL * 1.2, 0, -meiaA * 1.2, meiaL * 1.2, 1, meiaA * 1.2], 58, -16);
  vista(1, T[1] - 0.6, 2.6, [-meiaL, 0, -meiaA, meiaL, 0.4, meiaA], 50, -6);

  /* 2. as notas: cada uma sai do trecho que ela cita, na espessura que ela ocupa do documento */
  const m = exec.notas.length, fina = (exec.resultado.tamanho_das_notas * n) / m, zN = meiaA + 1.2 + (Math.ceil(m / cols) * P) / 2, fimN = zN + (Math.ceil(m / cols) * P) / 2;
  const notas = exec.notas.map((_, j) => {
    const de = parseInt(b.nota_do_trecho[j].slice(1), 10) - 1, o = lugar(de, n, cols, 0, 0), t = T[2] + 0.7 + (j / m) * 3.6, d = lugar(j, m, cols, 0, zN);
    return mesa.peca({ ...o, y: CHAO, a: fina }, "pedra", t).ir(t, 1.2, { ...d, y: (ALTURA * fina) / 2 }, { salto: 1.7 });
  });
  vista(2, T[2] - 0.4, 2.2, [-meiaL, 0, -meiaA, meiaL, 0.6, fimN], 47, 5);
  const destaca = (p, t, volta, y0, sobe = 0.75) => p.ir(t, 0.6, { y: y0 + sobe }).ir(volta, 0.5, { y: y0 });
  destaca(notas[c.nota], T[2] + 4.9, T[3] - 0.7, (ALTURA * fina) / 2);

  /* 3. a prova: o sorteio escolhe os trechos, cada um vira pergunta; armadilhas são losangos */
  let origem = doc;
  if (caso === "antiga") rotulo("Versão 2.0", [-meiaL, 0, -meiaA - 0.55], T[1] + 1, T[3] - 0.3), rotulo("Versão 3.0", [-meiaL, 0, -meiaA - 1], T[3] + 0.9, T[4] - 0.4);
  if (caso === "antiga") { // a prova sai da versão nova: a antiga vai embora e a nova toma o lugar
    doc.forEach((p, i) => p.ir(T[3] - 0.2 + (i % cols) * 0.04, 0.9, { x: p.chaves[0].v.x - 26 }, { jeito: "cai" }).ir(T[3] + 1.3, 0, { e: 0 }));
    origem = Array.from({ length: n }, (_, i) => { const q = lugar(i, n, cols, 0, 0); return mesa.peca({ x: q.x + 26, z: q.z, y: CHAO }, "pedra", T[3] - 0.2).ir(T[3] + 0.1 + (i % cols) * 0.04, 1, { x: q.x }, { jeito: "pousa" }); });
  }
  notas.forEach((p) => p.ir(T[3] - 0.3 + sorteio(p.id, 3) * 0.3, 0.7, { x: p.chaves[0].v.x * 0.5, z: fimN + 1, e: 0 }, { jeito: "cai" }));
  const colsQ = emPe ? 10 : 5, meiaQ = (20 / colsQ) * P / 2, larQ = (colsQ * P) / 2, zQ = meiaA + 1.3 + meiaQ, provas = { }, ordem = exec.perguntas, cor3 = T[3] + (caso === "antiga" ? 1.5 : 0.9);
  ordem.forEach((q, j) => { const tr = b.pergunta_do_trecho[j]; if (!tr) return; const p = origem[parseInt(tr.slice(1), 10) - 1], t = cor3 + (j / 20) * 0.7; p.ir(t, 0.5, { y: CHAO + 0.32 }).ir(T[4] - 0.9, 0.4, { y: CHAO }); });
  const lugarQ = (j) => lugar(j, 20, colsQ, 0, zQ), arm = (q) => q.tipo === "armadilha";
  ordem.forEach((q, j) => {
    const d = lugarQ(j), t = cor3 + 1.1 + (j / 20) * 2.4; let p;
    if (arm(q)) p = mesa.peca({ x: d.x + (j % 2 ? 9 : -9), z: d.z + 2, y: 2.5, ry: 3 }, "armadilha", t).ir(t, 1.2, { ...d, y: CHAO, ry: 0 }, { salto: 1.2 });
    else { const o = lugar(parseInt(b.pergunta_do_trecho[j].slice(1), 10) - 1, n, cols, 0, 0); p = mesa.peca({ ...o, y: CHAO + 0.32 }, "pedra", t).ir(t, 1.1, { ...d, y: CHAO }, { salto: 1.6 }); }
    provas[j] = { so_notas: p };
  });
  if (b.derrubadas) { const t = cor3 + 2.6, dX = emPe ? larQ - 0.5 : larQ + 1.7, dZ = emPe ? zQ + meiaQ + 0.9 : zQ, p = mesa.peca({ x: 0, z: 0, y: CHAO }, "pedra", t); p.ir(t, 1, { x: dX, z: dZ, y: CHAO }, { salto: 1.6 }).ir(t + 1.25, 0.9, { x: dX + 5, z: dZ + 1.8, y: 1, rz: -2.6, ry: 1, e: 0.5 }, { jeito: "cai" }).ir(t + 1.8, 0.4, { e: 0 }); rotulo("Outro modelo conferiu e esta foi trocada", [dX - (emPe ? 0.8 : 0), 0.4, dZ - (emPe ? 0 : 0.7)], t + 0.5, t + 2.6, emPe ? "ao-lado" : "sobre"); }
  vista(3, T[3] - 0.5, 2.2, [-Math.max(meiaL, larQ), 0, -meiaA, Math.max(meiaL, larQ + (b.derrubadas && !emPe ? 3 : 0)), 0.5, zQ + meiaQ + (b.derrubadas && emPe ? 1.4 : 0.1)], 48, -5);
  const kP = ordem.findIndex((q) => q.n === c.pergunta), kA = ordem.findIndex((q) => q.n === c.armadilha);
  destaca(provas[kP].so_notas, cor3 + 3.9, T[4] - 0.3, CHAO, 0.6); destaca(provas[kA].so_notas, cor3 + 4.4, T[4] - 0.3, CHAO, 0.6);

  /* 4. três sessões separadas: a mesma prova, muda só o material */
  const z4 = zQ + 15, vao4 = 2 * P + 1.55, bandeja = (r) => z4 + (r - 1) * vao4, t4 = T[4];
  origem.forEach((p) => p.ir(t4 - 0.2, 0.8, { e: 0 }));
  const noTray = (r, j) => ({ x: ((j % 10) - 4.5) * P, z: bandeja(r) + (Math.floor(j / 10) - 0.5) * P }), pronta = [];
  QUEM.forEach((quem, r) => ordem.forEach((q, j) => {
    const p = (provas[j][quem] ??= mesa.peca({ ...lugarQ(j), y: CHAO }, arm(q) ? "armadilha" : "pedra", t4)), d = noTray(r, j), nota = q.quem[quem].nota;
    p.ir(t4 + r * 0.22 + j * 0.018, 1.3, { ...d, y: CHAO }, { salto: 1.4 });
    // quem não sabe deixa em branco, e isso o código confere sozinho; o que foi respondido espera a correção
    const t = t4 + 2.4 + j * 0.15 + r * 0.05; p.ir(t, 0.22, { y: CHAO + 0.5 }).ir(t + 0.22, 0.28, { y: CHAO }, { jeito: "pousa" });
    if (nota === "nao_soube" || nota === "evitou" || nota === "inventou") p.vira(t + 0.22, nota);
    p.fica = nota === "nao_soube" || arm(q); pronta.push({ p, r, j, q, quem, nota, d });
  }));
  const xM = -7.25, pilha = (qtd, r, alto, face = "pedra") => { const lado = qtd > 40 ? 3 : 2, e = lado === 3 ? 0.5 : 0.74; for (let i = 0; i < qtd; i++) { const c = i % (lado * lado), k = Math.floor(i / (lado * lado)); mesa.peca({ x: xM + ((c % lado) - (lado - 1) / 2) * e * 1.08, z: bandeja(r) + (Math.floor(c / lado) - (lado - 1) / 2) * e * 1.08, y: 8 + k * 0.4, a: alto, e }, face, t4 + 1.5).ir(t4 + 1.5 + (i / qtd) * 1, 0.7, { y: ALTURA * alto * e * (k + 0.5) }, { jeito: "assenta" }).ir(T[5] + 0.2, 0.7, { e: 0 }); } };
  pilha(m, 1, fina); pilha(n, 2, 1); mesa.peca({ x: xM, z: bandeja(0), y: CHAO, e: 1.4 }, "nao_soube", t4 + 1.5).ir(T[5] + 0.2, 0.7, { e: 0 });
  const dito = (quem) => { const r = ordem[kP].quem[quem].resposta; return r ? `“${curta(r)}”` : "deixou em branco"; };
  QUEM.forEach((quem, r) => rotulo(`${NOMES[quem]}<i data-em="${5 + r * 0.4}">${dito(quem)}</i>`, [-5.6, 0, bandeja(r) - P - 0.62], t4 + 1.2, T[5] - 0.2));
  vista(4, t4 - 0.3, 2.3, [-8.2, 0, bandeja(0) - P - 1, 5.8, 0.8, bandeja(2) + P + 0.2], 56, 0);
  destaca(provas[kP].so_notas, t4 + 6, T[5] - 0.3, CHAO, 0.6);

  /* 5. correção às cegas: só vai para o corretor o que foi respondido, com letra no lugar do nome */
  const t5 = T[5], z5 = z4 + 17, fila = ordem.map((q, j) => j).filter((j) => b.letras[ordem[j].n]), dono = (j) => Object.entries(b.letras[ordem[j].n]), letras = Math.max(...fila.map((j) => dono(j).length)), colsC = letras > 2 ? 8 : 8, faixas = Math.ceil(fila.length / colsC), altF = letras * P + 0.75;
  const lugarC = (i, k) => ({ x: ((i % colsC) - (colsC - 1) / 2) * P, z: z5 + (Math.floor(i / colsC) - (faixas - 1) / 2) * altF + (k - (letras - 1) / 2) * P });
  pronta.filter((o) => o.p.fica).forEach((o) => o.p.ir(t5 + 0.1 + sorteio(o.p.id, 8) * 0.3, 0.6, { e: 0 }));
  fila.forEach((j, i) => dono(j).forEach(([letra, quem], k) => {
    const o = pronta.find((o) => o.j === j && o.quem === quem), pela = QUEM.filter((x) => dono(j).some(([, y]) => y === x)).indexOf(quem);
    // chega na ordem dos donos e depois troca de lugar conforme o sorteio das letras
    const t = t5 + 0.2 + i * 0.05, tr = t5 + 2.5 + i * 0.06, f = t5 + 4.7 + i * 0.2 + k * 0.05;
    o.p.ir(t, 1.3, { ...lugarC(i, pela), y: CHAO }, { salto: 1.6 });
    if (pela !== k) o.p.ir(tr, 0.8, lugarC(i, k), { salto: pela < k ? 1.1 : 0.45 });
    mesa.gravar(o.p, letra, { de: tr + 0.75, ate: f + 0.2 });
    o.p.ir(f, 0.4, { rx: Math.PI * 2 }, { salto: 0.7 }).vira(f + 0.2, o.nota);
    if (o.nota === "errada") o.p.ir(f + 0.2, 0.3, { ry: (sorteio(o.p.id, 5) - 0.5) * 0.5 });
    if (j === kP && quem !== "sem_material") destaca(o.p, f + 0.6, T[6] - 0.3, CHAO, 0.45);
  }));
  vista(5, t5 - 0.2, 2.3, [-colsC * P / 2, 0, z5 - (faixas * altF) / 2 + 0.3, colsC * P / 2, 0.8, z5 + (faixas * altF) / 2 - 0.3], 54, 0);

  /* 6. decisão: as peças voltam aos donos e sobem; a barra é o mínimo combinado antes da prova */
  const t6 = T[6], z6 = z4, torre = (r) => (r - 1) * (emPe ? 4.5 : 4.9), H = P * 1.0;
  QUEM.forEach((quem, r) => {
    const meus = pronta.filter((o) => o.quem === quem && !arm(o.q)), ordemT = [...meus.filter((o) => o.nota === "certa"), ...meus.filter((o) => o.nota === "parcial"), ...meus.filter((o) => o.nota === "nao_soube")], ruins = meus.filter((o) => o.nota === "errada");
    ordemT.forEach((o, i) => { const t = t6 + 0.45 + i * 0.095 + r * 0.1; o.p.ir(t, 0, { rx: 0 }).ir(t, 1.1, { x: torre(r) + ((i % 3) - 1) * P, y: 0.52 + Math.floor(i / 3) * H, z: z6, rx: Math.PI / 2, ry: 0, e: 1 }, { salto: 1.2 }); });
    ruins.forEach((o, i) => { const t = t6 + 0.8 + i * 0.13; o.p.ir(t, 0, { rx: 0 }).ir(t, 1.1, { x: torre(r) + ((i % 3) - 1) * 1.22 + (sorteio(i, 61) - 0.5) * 0.2, y: CHAO + 0.03, z: z6 + 2.9 + Math.floor(i / 3) * 1.35 + (sorteio(i, 62) - 0.5) * 0.2, ry: (sorteio(i, 63) - 0.5) * 1.1, e: 0.92 }, { salto: 1.6, jeito: "cai" }); });
    pronta.filter((o) => o.quem === quem && arm(o.q)).forEach((o, i) => o.p.ir(t6 + 1.6 + i * 0.1, 1, { x: torre(r) + (i - 2) * 0.86, y: CHAO * 0.9, z: z6 + 1.35, e: 0.9 }, { salto: 1 }));
    rotulo(`<b>${pct(exec.resultado.placar[quem].acerto)}</b><em>${NOMES[quem].replace(/^(Sem|Só com) /, "$1 <br>")}</em>`, [torre(r), 0.52 + 4.5 * H + 0.75, z6], t6 + 3.7 + r * 0.15, FIM + 9, "torre");
  });
  const barra = mesa.peca({ x: 0, y: 0.52 + 3.5 * H - 0.5 + 0.5, z: z6 + 0.42, l: 0.001, a: 0.12, p: 0.05 }, "regua", t6 + 2.9); barra.ir(t6 + 2.9, 0.9, { l: torre(2) * 2 + 4.6 });
  rotulo("mínimo<br>80%", [torre(2) + 2.3, 0.52 + 3.5 * H, z6 + 0.42], t6 + 3.7, FIM + 9, "minimo");
  // abre o plano para as peças não saírem pela borda, e fecha nas torres quando a maioria já chegou
  vista(6, t6 - 0.3, 1.5, [torre(0) - 2.1, 0, z6 - 1, torre(2) + 2.1, 2, z5 + (faixas * altF) / 2], 40, 0);
  vista(6, t6 + 1.9, 2.1, [torre(0) - 2.1, 0, z6, torre(2) + (emPe ? 4.5 : 3.6), 6.6, z6 + (caso === "antiga" ? 4.9 : 1.8)], caso === "antiga" ? 25 : 17, emPe ? 0 : -9);
  vista(6, t6 + 4, 5.7, [torre(0) - 2.1, 0, z6, torre(2) + (emPe ? 4.5 : 3.6), 6.6, z6 + (caso === "antiga" ? 4.9 : 1.8)], caso === "antiga" ? 22 : 13, 5);

  desenharRotulos();
}

/* ---------- os textos ---------- */
function escrever(c, b) {
  const q = exec.perguntas.find((p) => p.n === c.pergunta), arma = exec.perguntas.find((p) => p.n === c.armadilha), so = q.quem.so_notas, cd = q.quem.com_documento, placar = exec.resultado.placar, letra = (quem) => Object.entries(b.letras[q.n]).find(([, x]) => x === quem)[0];
  const icone = (e) => `<svg viewBox="-8 -8 116 116" aria-hidden="true">${Blocos.um(e, 0, 0, 100, 3)}</svg>`;
  const correcao = [["so_notas", so], ["com_documento", cd]].sort((x, y) => letra(x[0]).localeCompare(letra(y[0]))).map(([quem, r]) => `<div data-em="${quem === "so_notas" ? 1.9 : 2.3}"><dt>Resposta ${letra(quem)}</dt><dd>${curta(r.resposta)} <span class="nota" data-em="6.4">${icone(r.nota)}${NOTA[r.nota]}</span></dd></div>`).join("");
  const textos = [
    [c.abre, c.sub, ""],
    ["Divide", `Começamos quebrando o documento${caso === "antiga" ? " antigo" : ""} em <b>${b.trechos} trechos</b>, e cada bloco aqui é um deles.`, ""],
    ["Estuda", `O ${modelo(exec.modelo)} lê tudo e escreve <b>${exec.notas.length} notas</b>, que juntas têm ${pct(exec.resultado.tamanho_das_notas)} do tamanho do documento.`, `<div data-em="4.6"><dt>Uma das notas</dt><dd>${limpo(exec.notas[c.nota])}</dd></div>`],
    ["Monta a prova", `${caso === "antiga" ? "Agora entra a versão nova, e o" : "O"} código sorteia <b>15 trechos</b> para virarem pergunta. Os <b>5 losangos</b> são armadilhas, que parecem normais mas o documento não responde.`, `<div data-em="${caso === "antiga" ? 5.4 : 4.8}"><dt>Pergunta ${q.n}</dt><dd>${limpo(q.pergunta)}</dd></div><div data-em="${caso === "antiga" ? 5.9 : 5.3}"><dt>Armadilha</dt><dd>${limpo(arma.pergunta)}</dd></div>`],
    ["Responde três vezes", "A mesma prova é feita em três sessões separadas, onde só muda o material, e quem não sabe pode deixar em branco.", `<div data-em="1.2"><dt>Pergunta ${q.n}</dt><dd>${limpo(q.pergunta)}</dd></div>`],
    ["Corrige às cegas", `As respostas perdem o nome e viram letras, para que outro modelo, o ${modelo(exec.corretor)}, corrija sem saber de quem é cada uma.`, `<div data-em="1.5"><dt>Resposta certa</dt><dd>${limpo(q.gabarito)}</dd></div>${correcao}`],
    ["Decide", "As respostas voltam aos donos e o código faz a conta com o mínimo que definimos antes, que é <b>80% de acerto</b> e <b>4 das 5 armadilhas</b> evitadas.", ""],
    [VEREDITO[exec.resultado.veredito], limpo(exec.resultado.frase), `<div data-em="0.6"><dd class="fecho">${FECHO[caso]()}</dd></div>`],
  ];
  $("textos").replaceChildren(...textos.map(([titulo, frase, extra], i) => {
    const s = document.createElement("section"); s.className = i === 7 ? "final" : "etapa";
    s.innerHTML = `<h${i ? 2 : 1}>${limpo(titulo)}</h${i ? 2 : 1}><p>${frase}</p>${extra ? `<dl>${extra}</dl>` : ""}`; return s;
  }));
  blocos = [...$("textos").children].map((s, i) => ({ s, de: i === 7 ? VEREDITO_EM : T[i], ate: i === 7 ? 1e9 : i === 6 ? VEREDITO_EM - 0.05 : T[i + 1] - 0.05, partes: [...s.querySelectorAll("[data-em]")].map((e) => ({ e, t: (i === 7 ? VEREDITO_EM : T[i]) + Number(e.dataset.em) })) }));
  $("origem").innerHTML = `<span>Execução real de 31/12/2026.</span> <span>Levou ${tempo(b.segundos)}.</span>`;
}
const FECHO = {
  politica: () => { const p = exec.resultado.placar.so_notas; return `Só com as notas, a IA acertou <b>${pct(p.acerto)}</b> e não caiu em nenhuma das 5 armadilhas.`; },
  antiga: () => { const p = exec.resultado.placar.so_notas; return `Sem material a IA disse que não sabia, mas com a base velha ela deu <b>${p.errada} respostas erradas</b>.`; },
  lgpd: () => "A IA já acertava tudo sem material, então aqui a base não fez diferença.",
};

function desenharRotulos() {
  $("rotulos").replaceChildren(...rotulos.map((r) => { const e = document.createElement("span"); e.className = r.classe; e.innerHTML = r.texto; r.e = e; r.parte = e.querySelector("[data-em]"); return e; }));
}

/* ---------- o tempo ---------- */
const suave = (x) => (x <= 0 ? 0 : x >= 1 ? 1 : 1 - Math.pow(1 - x, 3));
const pintou = () => new Promise((ok) => (GRAVAR ? ok() : requestAnimationFrame(() => setTimeout(ok))));
function mostrar(t) {
  for (const b of blocos) {
    const entra = b.de === 0 ? 1 : suave((t - b.de) / 0.5), sai = suave((b.ate - t) / 0.3), o = Math.min(entra, sai);
    b.s.style.opacity = o; b.s.style.visibility = o > 0 ? "visible" : "hidden"; b.s.style.transform = `translateY(${(1 - entra) * 1.2}em)`;
    for (const p of b.partes) { const k = suave((t - p.t) / 0.5); p.e.style.opacity = k; p.e.style.transform = `translateY(${(1 - k) * 0.6}em)`; }
  }
}
function quadro(t) {
  mesa.desenhar(t); mostrar(t);
  for (const r of rotulos) { const o = Math.min(suave((t - r.de) / 0.4), suave((r.ate - t) / 0.3)); r.e.style.opacity = o; if (o > 0) { const [x, y] = mesa.tela(...r.ponto); r.e.style.translate = `${x}px ${y}px`; if (r.parte) r.parte.style.opacity = suave((t - T[4] - r.parte.dataset.em) / 0.4); } }
  const k = T.findLastIndex((x) => t >= x), agora = Math.min(k, 6);
  [...$("etapas").children].forEach((li, i) => { const e = i + 1; li.style.setProperty("--feito", t >= T[e + 1] || t >= FIM ? 1 : t <= T[e] ? 0 : (t - T[e]) / (T[e + 1] - T[e])); li.firstElementChild.setAttribute("aria-current", agora === e ? "step" : "false"); });
  return agora;
}

let t = 0, tocando = false, antes = 0, lida = -1;
const ICONES = { tocar: '<path d="M8 5.5v13l10.5-6.5z"/>', parar: '<path d="M7 5.5h3.5v13H7zM13.5 5.5H17v13h-3.5z"/>', repetir: '<path d="M12 5a7 7 0 1 0 7 7h-2.2A4.8 4.8 0 1 1 12 7.2V10l4.5-3.9L12 2.2z"/>' };
function botao() { const q = tocando ? "parar" : t >= FIM ? "repetir" : "tocar"; $("tocar").innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true">${ICONES[q]}</svg><span>${{ tocar: "Assistir", parar: "Pausar", repetir: "Ver de novo" }[q]}</span>`; }
function passo(agora) {
  if (!tocando) return; const d = agora - antes; antes = agora; t = Math.min(FIM, t + Math.min(0.05, d / 1000)); medir(d); const e = quadro(t); ler(e);
  if (t >= FIM) { tocando = false; botao(); } else requestAnimationFrame(passo);
}
// se o computador não der conta, o desenho perde um pouco de resolução em vez de perder quadros
let soma = 0, quantos = 0;
function medir(d) { if (d > 250) return; soma += d; if (++quantos < 45) return; if (soma / quantos > 22) mesa.aliviar(); soma = quantos = 0; }
function ler(e) { if (t >= VEREDITO_EM) e = 7; if (e === lida) return; lida = e; const s = blocos[e].s; $("lido").textContent = [...s.querySelectorAll("h1,h2,p,dl > div")].map((x) => x.textContent).join(". "); }
function tocar(sim) { if (sim && t >= FIM) t = 0; tocando = sim; botao(); if (sim) { antes = performance.now(); requestAnimationFrame(passo); } }
const parado = matchMedia("(prefers-reduced-motion: reduce)").matches;
// quem pediu menos movimento vê cada etapa pronta, sem animação
function irPara(e) { t = parado || !tocando ? (e === 6 ? FIM : T[e + 1] - 0.4) : T[e]; ler(quadro(t)); botao(); }

let pedido = 0;
/* o texto aparece na hora; a mesa entra quando estiver pronta, e só então a reprodução começa */
async function abrir(id) {
  const meu = ++pedido;
  id = CASOS[id] ? id : "politica"; lida = -1;
  $("casos").replaceChildren(...Object.entries(CASOS).map(([k, c]) => { const b = document.createElement("button"); b.type = "button"; b.textContent = c.nome; b.setAttribute("aria-pressed", k === id); b.onclick = () => { history.replaceState(null, "", "#" + k); tocar(false); t = 0; abrir(k).then((foi) => foi && (parado ? irPara(6) : tocar(true))); }; return b; }));
  escolher(id); $("ver").href = `index.html#${caso}`; document.title = `${CASOS[caso].nome}: assista à prova`;
  $("mesa").style.opacity = 0; mostrar(0); await pintou(); if (meu !== pedido) return false;
  montar();   // depois dos botões, que mudam a altura do palco
  await mesa.preparar(); if (meu !== pedido) return false;
  quadro(0); $("mesa").style.opacity = ""; return true;
}

async function comecar() {
  $("palco").querySelector(".marca-aqui").innerHTML = Blocos.marca();
  $("etapas").replaceChildren(...ETAPAS.slice(1).map((nome, i) => { const li = document.createElement("li"), b = document.createElement("button"); b.type = "button"; b.innerHTML = `<i></i><span>${nome}</span>`; b.onclick = () => irPara(i + 1); li.append(b); return li; }));
  await document.fonts.load("700 20px Archivo"); await document.fonts.ready;
  if (GRAVAR) document.documentElement.classList.add("gravar");
  try { await abrir(parametros.get("caso") ?? location.hash.slice(1)); } catch (erro) { console.error(erro); $("aviso").hidden = false; $("palco").classList.add("sem-3d"); return; }
  window.quadro = quadro; window.duracao = FIM;
  if (GRAVAR) quadro(0);
  else {
    $("tocar").onclick = () => tocar(!tocando);
    addEventListener("keydown", (e) => { if (e.code === "Space" && e.target === document.body) { e.preventDefault(); tocar(!tocando); } });
    let espera; new ResizeObserver(() => { clearTimeout(espera); espera = setTimeout(async () => { if ($("palco").clientWidth === mesa.l && $("palco").clientHeight === mesa.a) return; const seguia = tocando; tocar(false); montar(); await mesa.preparar(); quadro(t); if (seguia) tocar(true); }, 200); }).observe($("palco"));
    if (parado) irPara(6); else tocar(true);
  }
  window.pronto = true;
}
comecar();
