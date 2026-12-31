/* A conversa. Duas fontes com as mesmas funções:
   - vivo: o app.py deste computador, com o modelo de verdade e o documento da pessoa;
   - demo: as execuções gravadas em dados.js, para testar na página sem instalar nada. */
const $ = (id) => document.getElementById(id);
const el = (tag, props = {}, ...filhos) => { const e = Object.assign(document.createElement(tag), props); e.append(...filhos.filter((f) => f != null)); return e; };
const espera = (ms) => new Promise((ok) => setTimeout(ok, parado ? Math.min(ms, 60) : ms));
const parado = matchMedia("(prefers-reduced-motion: reduce)").matches;
const pct = (v) => Math.round(v * 100) + "%", dolar = (v) => "US$ " + v.toFixed(2).replace(".", ",");
const tempo = (s) => (s < 60 ? `${s} s` : `${Math.floor(s / 60)} min ${String(s % 60).padStart(2, "0")} s`);
const NOTA = { certa: "Certa", parcial: "Pela metade", errada: "Errada", nao_soube: "Não soube", evitou: "Evitou a armadilha", inventou: "Inventou" };
const TITULO = { aprovada: "Aprovada", dispensavel: "Confiável, mas dispensável", reprovada: "Reprovada", inconclusiva: "Inconclusiva" };
const QUEM = { sem_material: "Sem material", so_notas: "Só com as notas", com_documento: "Só com o documento" };
const EXEMPLOS = [
  { id: "politica", arquivo: "politica-3.0.md", nome: "Política de dados de uma empresa fictícia", sobre: "O modelo nunca viu este documento", perguntas: [17, 12, 16] },
  { id: "antiga", arquivo: "politica-2.0.md", nova: "politica-3.0.md", nome: "A mesma política, só que desatualizada", sobre: "Ele estuda a versão antiga e faz a prova da nova", perguntas: [17, 14, 10] },
  { id: "lgpd", arquivo: "lgpd-capitulos-1-a-3.md", nome: "LGPD, artigos 1º a 22", sobre: "Uma lei que o modelo já conhece", perguntas: [13, 12, 16] },
];
const icone = (estado, classe = "") => `<svg class="${classe}" viewBox="-8 -8 116 116" aria-hidden="true">${Blocos.um(estado, 0, 0, 100, 3)}</svg>`;
const etiqueta = (nota) => el("span", { className: "nota", innerHTML: icone(nota) + NOTA[nota] });
const ordenar = (perguntas) => [...perguntas.filter((p) => p.tipo !== "armadilha"), ...perguntas.filter((p) => p.tipo === "armadilha")];
function mosaico(estados, colunas, classe = "", titulo = "") {
  const d = el("div", { innerHTML: Blocos.mosaico(estados, { colunas, titulo }) }), svg = d.firstElementChild;
  if (classe) svg.classList.add(...classe.split(" ")); svg.querySelectorAll("[data-estado]").forEach((g, i) => g.style.setProperty("--i", i)); return svg;
}

/* ---------- as duas fontes ---------- */
/* compara o começo das palavras que carregam sentido, para "responder" e "respondida" contarem como a mesma */
const VAZIAS = new Set("qual quais para como quando quanto quantos pela pelo pelos pelas deve devem sobre esta este isso essa esse uma mais seus suas entre depois antes acontece preciso precisa pode podem fazer".split(" "));
const palavras = (t) => new Set((t.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").match(/[a-z]{4,}|\d+/g) ?? []).filter((p) => !VAZIAS.has(p)).map((p) => (p === "tempo" || p === "dias" ? "prazo" : p.slice(0, 5))));
const parecido = (a, b) => { const [x, y] = [palavras(a), palavras(b)], iguais = [...x].filter((p) => y.has(p)).length; return iguais < 2 ? 0 : iguais / Math.sqrt(x.size * y.size); };
/* A gravação não guardou de qual nota saiu cada resposta. Aqui vai a mais próxima entre as que vieram do trecho da pergunta,
   e a tela diz que é a mais próxima. Quando ele estudou outra versão, os trechos não batem e valem todas as notas. */
function notaPerto(e, p) {
  if (e.cenario === "lgpd" && p.n === 6) return -1; // lidas uma a uma, esta é a única em que a mais próxima não traz a resposta
  const doTrecho = e.cenario === "antiga" ? [] : e.notas.map((_, i) => i).filter((i) => e.bastidores.nota_do_trecho[i] === p.trecho), todas = e.notas.map((_, i) => i);
  const [k, i] = (doTrecho.length ? doTrecho : todas).map((i) => [parecido(`${p.pergunta} ${p.quem.so_notas.resposta}`, e.notas[i]), i]).sort((a, b) => b[0] - a[0])[0]; return k > 0 ? i : -1;
}
const semSinal = (t) => t.toLowerCase().replace(/[^\p{L}\d]+/gu, " ").trim();
const demo = {
  gravada: true,
  async receber({ exemplo }) { const e = DADOS.execucoes.find((x) => x.cenario === exemplo.id && x.semente === 1); return { exemplo, e, arquivo: exemplo.arquivo, trechos: e.bastidores.trechos, custo: {} }; },
  async *estudar({ e }) { await espera(2900); yield { tipo: "notas", notas: e.notas.map((texto, i) => ({ texto, citacao: e.bastidores.citacoes[i] })), tamanho: e.resultado.tamanho_das_notas, descartadas: e.resultado.notas_descartadas, segundos: e.bastidores.tempos.estudar }; },
  async *provar({ e }) {
    const s = e.bastidores.tempos;
    yield { tipo: "etapa", n: 2 }; await espera(2400); yield { tipo: "prova", segundos: s.criar_prova + s.conferir_prova };
    yield { tipo: "etapa", n: 3 }; for (const quem of ["sem_material", "so_notas", "com_documento"]) { await espera(800); yield { tipo: "respondeu", quem, segundos: s.responder }; }
    yield { tipo: "etapa", n: 4 }; await espera(2000); yield { tipo: "correcao", segundos: s.corrigir };
    yield { tipo: "etapa", n: 5 }; await espera(700); yield { tipo: "resultado", execucao: e };
  },
  async perguntar(doc, texto, p) {
    await espera(1100);
    const outra = !p; p ??= doc.e.perguntas.map((q) => [parecido(texto, q.pergunta), q]).filter(([k]) => k >= 0.5).sort((a, b) => b[0] - a[0])[0]?.[1];
    if (!p) return { sem_gravacao: true };
    const r = p.quem.so_notas, perto = notaPerto(doc.e, p);
    return { situacao: r.resposta ? "respondida" : "nao_consta", resposta: r.resposta, notas: r.resposta && perto >= 0 ? [{ texto: doc.e.notas[perto], citacao: doc.e.bastidores.citacoes[perto] }] : [], gravada: outra && semSinal(p.pergunta) !== semSinal(texto) ? p.pergunta : "", p };
  },
};
let controle = null; // existe enquanto há algo que dá para parar
const mandar = async (caminho, corpo) => {
  const r = await fetch("/api/" + caminho, { method: "POST", headers: { "X-Prova": "1" }, signal: controle?.signal, body: corpo instanceof Blob ? corpo : JSON.stringify(corpo) }).catch((e) => { throw e.name === "AbortError" ? e : new Error("O aplicativo não respondeu. Vale ver se a janela dele ainda está aberta."); });
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).erro ?? "O aplicativo não aceitou o pedido.");
  return r;
};
const vivo = {
  async receber({ exemplo, arquivo }) { return { ...(await (await (arquivo ? mandar("documento?nome=" + encodeURIComponent(arquivo.name), arquivo) : mandar("exemplo", { nome: exemplo.arquivo }))).json()), exemplo }; },
  async *correr(caminho, corpo) {
    controle = new AbortController(); liberar(); const leitor = (await mandar(caminho, corpo)).body.pipeThrough(new TextDecoderStream()).getReader(); let resto = "", acabou = false;
    for (;;) {
      const { value, done } = await leitor.read(); if (done) break; const linhas = (resto + value).split("\n"); resto = linhas.pop();
      for (const l of linhas) { const ev = JSON.parse(l); if (ev.tipo === "erro") throw new Error(ev.mensagem); acabou ||= ev.tipo === "resultado" || ev.tipo === "notas"; yield ev; }
    }
    if (!acabou) throw new Error("O aplicativo fechou antes de terminar. O que já foi feito está guardado.");
  },
  estudar(doc) { return this.correr("estudar", { id: doc.id, via: $("via").value }); },
  provar(doc, nova) { return this.correr("provar", { id: doc.id, via: $("via").value, nova: nova?.id }); },
  async perguntar(doc, texto) { return (await mandar("perguntar", { id: doc.id, via: $("via").value, pergunta: texto, antes })).json(); },
};
let fonte = demo, estado, doc = null, antes = [], ocupado = false, rodada = 0;

/* ---------- a conversa ---------- */
const rolo = $("rolo"); let rolando = 0, ancora = null; // com âncora, a rolagem para no começo dela, para a pergunta ou o veredito não saírem da tela
const ateOnde = () => { const fim = rolo.scrollHeight - rolo.clientHeight; return ancora ? Math.min(fim, ancora.getBoundingClientRect().top - rolo.getBoundingClientRect().top + rolo.scrollTop - 20) : fim; };
function rolar(ate = ateOnde) {
  cancelAnimationFrame(rolando); if (parado) { rolo.scrollTop = ate(); return; }
  let a = performance.now(); const passo = (t) => { const falta = ate() - rolo.scrollTop; if (falta < 1) return; rolo.scrollTop += Math.max(1, falta * (1 - Math.exp(-Math.max(1, t - a) / 110))); a = t; rolando = requestAnimationFrame(passo); }; rolando = requestAnimationFrame(passo);
}
const noFim = () => ateOnde() - rolo.scrollTop < 160;
rolo.addEventListener("wheel", () => cancelAnimationFrame(rolando), { passive: true }); rolo.addEventListener("touchmove", () => cancelAnimationFrame(rolando), { passive: true });
function por(li, forcar) { const seguir = forcar || noFim(); $("mensagens").append(li); if (seguir) rolar(); return li; }
const diz = (...partes) => por(el("li", { className: "agente" }, ...partes.map((p) => (typeof p === "string" ? el("p", {}, p) : p))));
const pessoa = (no) => por(el("li", { className: "voce" }, no), true);
const papel = (nome) => el("div", { className: "papel", innerHTML: '<svg viewBox="0 0 18 22" aria-hidden="true"><path d="M2 2h9l5 5v13H2z M11 2v5h5"/></svg>' }, nome);
/* botões que valem uma vez: depois do clique, a linha inteira apaga */
function acoes(...lista) {
  const d = el("div", { className: "acoes" });
  d.append(...lista.filter(Boolean).map(([texto, fazer, principal]) => el("button", { type: "button", className: principal ? "botao" : "", onclick: () => { if (ocupado) return; apagar(d); fazer(); } }, texto))); return d;
}
const apagar = (a) => { a.classList.add("usado"); a.inert = true; }, apagarAcoes = () => document.querySelectorAll("#mensagens .acoes:not(.fica), .exemplos").forEach(apagar);
function falhou(erro, denovo) {
  if (erro.name === "AbortError") return diz("Parei. O pedido que já estava com o modelo ainda termina, e o que ficou pronto está guardado.", denovo ? acoes(["Continuar de onde parei", denovo, true]) : null);
  diz(el("p", { className: "erro" }, erro.message), denovo ? acoes(["Tentar de novo", denovo, true]) : null); }
rolo.addEventListener("toggle", (e) => { if (!e.target.open) return; const y = rolo.scrollTop + e.target.getBoundingClientRect().bottom - rolo.getBoundingClientRect().bottom + 16; rolar(() => y); }, true);
async function trabalhar(fazer) { ocupado = true; $("escrever").setAttribute("aria-busy", "true"); liberar(); try { return await fazer(); } finally { ocupado = false; controle = null; $("escrever").removeAttribute("aria-busy"); liberar(); } }

/* ---------- o painel ---------- */
function painel() {
  if (!doc) return; $("painel").classList.remove("vazio");
  $("p-nome").textContent = doc.arquivo;
  const r = doc.execucao?.resultado; $("p-estado").textContent = r ? `${TITULO[r.veredito]}, com ${pct(r.placar.so_notas.acerto)} de acerto` : doc.notas ? "Estudado, mas ainda sem prova" : "Ainda não estudei";
}
function painelBlocos(secao, estados, classe) { $(secao).hidden = false; $(secao).querySelector("div").replaceChildren(mosaico(estados, 13, classe)); }
function painelProva() {
  const lista = ordenar(doc.execucao.perguntas); $("p-prova").hidden = false;
  $("p-prova").querySelector("div").replaceChildren(...lista.map((p, i) => { const n = p.quem.so_notas.nota, b = el("button", { type: "button", className: "entra", innerHTML: icone(n), title: p.pergunta, onclick: () => !ocupado && perguntar(p.pergunta, p) }); b.style.animationDelay = i * 30 + "ms"; b.setAttribute("aria-label", `${NOTA[n]}: ${p.pergunta}`); return b; }));
}

/* ---------- o caminho ---------- */
function comecar() {
  const oi = el("li", { className: "agente" }, el("h1", {}, "Mande um documento e veja se eu aprendi"),
    el("p", {}, "Eu estudo, escrevo as minhas notas e faço uma prova sobre ele, para sabermos se dá para confiar no que respondo. Depois é só perguntar."),
    estado && fonte.gravada ? el("p", { className: "menor" }, "Ainda não achei uma conta para falar com o modelo, então por enquanto uso provas reais que já ficaram gravadas. Dá para testar com um destes documentos.")
      : fonte.gravada ? el("p", { className: "menor" }, "Aqui na página eu uso provas reais que já ficaram gravadas, então vale escolher um destes documentos. Para testar com o seu, é só baixar.")
      : el("p", { className: "menor" }, "Pode mandar em .pdf, .docx, .md ou .txt, ou escolher um destes para ver como funciona."));
  oi.append(el("div", { className: "exemplos" }, ...EXEMPLOS.map((x) => el("button", { type: "button", onclick: () => !ocupado && receber({ exemplo: x }) }, el("b", {}, x.nome), el("span", {}, x.sobre)))));
  if (estado && fonte.gravada) oi.append(el("p", {}, "Para usar um documento seu, qualquer uma destas resolve:"), comoLigar());
  if (!fonte.gravada) oi.append(el("div", { className: "acoes" }, el("button", { type: "button", className: "botao", onclick: () => $("arquivo").click() }, "Mandar um documento")));
  $("mensagens").replaceChildren(oi);
}

async function receber(o) {
  if (ocupado) return; apagarAcoes(); ancora = null; pessoa(papel(o.arquivo?.name ?? o.exemplo.arquivo));
  await trabalhar(async () => {
    let novo; try { novo = await fonte.receber(o); } catch (erro) { return falhou(erro); }
    // já existe uma base: pode ser outra versão do mesmo documento
    if (doc?.notas && !fonte.gravada && !o.exemplo) return diz("Recebi. Este é um documento novo para eu estudar, ou uma versão mais nova do que já estudei?",
      acoes(["Estudar do começo", () => { trocar(novo); }], ["É uma versão nova, faça a prova com ela", () => { provar(novo); }, true]));
    trocar(novo);
  });
}
function trocar(novo) {
  doc = novo; antes = []; rodada++; for (const s of ["p-notas", "p-prova"]) $(s).hidden = true; $("p-notas").querySelector("details").open = false; painel(); painelBlocos("p-doc", Array(doc.trechos).fill("neutra"), "assenta");
  if (fonte.gravada) return setTimeout(estudar);
  const c = doc.custo?.estudo, simulado = $("via").value === "simulado";
  diz(`Recebi e separei em ${doc.trechos} trechos.` + (simulado ? " Com o modelo simulado não gasta nada, e serve só para ver o caminho." : c != null ? ` Estudar custa até ${dolar(c)} pela tabela da API${$("via").value === "claude-code" ? ", e pelo Claude Code sai do seu plano" : ""}.` : ""),
    simulado ? null : el("p", { className: "menor" }, ($("via").value === "claude-code" ? "O texto vai para a Anthropic, com as regras do seu plano do Claude." : "O texto vai para a Anthropic, que com o Claude Opus 5.6 guarda os dados por 30 dias.") + " Não mande documento sigiloso sem autorização."),
    acoes(["Pode estudar", () => { estudar(); }, true]));
}

async function estudar() {
  ancora = null; const meu = doc, onda = mosaico(Array(Math.min(meu.trechos, 90)).fill("neutra"), 18, "trecho lendo", "Lendo o documento"), li = diz(el("p", {}, "Estudando o documento…"), onda), inicio = performance.now();
  await trabalhar(async () => {
    try {
      for await (const ev of fonte.estudar(meu)) if (ev.tipo === "notas") Object.assign(meu, { notas: ev.notas, tamanho: ev.tamanho, descartadas: ev.descartadas, segundos: ev.segundos ?? Math.round((performance.now() - inicio) / 1000) });
    } catch (erro) { onda.classList.remove("lendo"); li.firstElementChild.textContent = "Parei no meio do estudo."; return falhou(erro, () => { estudar(); }); }
    onda.classList.remove("lendo"); li.firstElementChild.textContent = `Li os ${meu.trechos} trechos` + (fonte.gravada ? `, o que levou ${tempo(meu.segundos)} na execução gravada.` : ` em ${tempo(meu.segundos)}.`);
    painel(); painelBlocos("p-notas", Array(meu.notas.length).fill("neutra"), "assenta"); $("p-notas").querySelector("ul").replaceChildren(...meu.notas.map((n) => el("li", {}, n.texto)));
    await espera(350);
    const x = meu.exemplo, custo = meu.custo?.prova, descarte = meu.descartadas ? `, e descartei ${meu.descartadas} por citar algo que não existe nele` : "";
    diz(`Escrevi ${meu.notas.length} notas, que juntas têm ${pct(meu.tamanho)} do tamanho do documento${descarte}. Já dá para perguntar, mas ainda não sabemos se aprendi direito.`,
      !fonte.gravada && custo != null && $("via").value !== "simulado" ? el("p", { className: "menor" }, `A prova leva de 2 a 6 minutos e custa até ${dolar(custo)}.`) : null,
      acoes([x?.nova ? "Fazer a prova com a versão nova" : "Fazer a prova", () => { x?.nova ? comVersaoNova(x) : provar(); }, true], ["Ver as notas", () => { mostrarNotas(meu); }]));
  });
}
function mostrarNotas(d) { if (!ocupado) diz(el("div", { className: "fonte" }, el("ul", {}, ...d.notas.slice(0, 6).map((n) => el("li", {}, n.texto, el("small", {}, `No documento: “${n.citacao}”`))))), d.notas.length > 6 ? el("p", { className: "menor" }, `São as 6 primeiras. As ${d.notas.length} estão no painel${innerWidth < 992 ? " da versão para computador" : " ao lado"}.`) : null, d.execucao ? null : acoes([d.exemplo?.nova ? "Fazer a prova com a versão nova" : "Fazer a prova", () => { d.exemplo?.nova ? comVersaoNova(d.exemplo) : provar(); }, true])); }
async function comVersaoNova(x) {
  pessoa(papel(x.nova)); if (fonte.gravada) return provar({ arquivo: x.nova });
  let nova; await trabalhar(async () => { try { nova = await fonte.receber({ exemplo: { arquivo: x.nova } }); } catch (erro) { falhou(erro); } }); if (nova) provar(nova);
}

const PASSOS = [[2, "Monta a prova", "O código sorteia os trechos e outro modelo confere as perguntas"], [3, "Responde três vezes", "Sem material, só com as notas e só com o documento"], [4, "Corrige às cegas", "Outro modelo dá a nota sem saber de quem é a resposta"], [5, "Decide", "O código faz a conta com o mínimo que já estava definido"]];
async function provar(nova) {
  ancora = null; const meu = doc, linhas = {}, lista = el("ol", { className: "passos" }, ...PASSOS.map(([n, nome, sobre]) => (linhas[n] = el("li", {}, desenho("nao_soube"), el("b", {}, nome), el("time"), el("span", {}, sobre)))));
  const li = diz(nova ? "Vou fazer a prova da versão nova só com o que estudei da antiga." : "Vou fazer a prova agora, e aqui dá para ver cada etapa.", lista); let agora = 0, inicio, relogio, prontos = 0;
  const bloco = (n, nota, classe) => linhas[n].firstElementChild.replaceWith(desenho(nota, classe)), hora = (n, s) => (linhas[n].querySelector("time").textContent = tempo(s)), passou = () => Math.round((performance.now() - inicio) / 1000);
  const fechar = (n, s) => { clearInterval(relogio); linhas[n].className = "feito"; bloco(n, "certa", "entra"); if (n < 5) hora(n, s ?? passou()); };
  await trabalhar(async () => {
    let execucao;
    try {
      for await (const ev of fonte.provar(meu, nova)) {
        if (ev.tipo === "etapa" && linhas[ev.n]) { agora = ev.n; inicio = performance.now(); linhas[agora].className = "agora"; bloco(agora, "neutra", "pulsa"); if (!fonte.gravada) relogio = setInterval(() => hora(agora, passou()), 1000); }
        if (ev.tipo === "respondeu") { linhas[3].querySelector("span").textContent = `${++prontos} de 3 sessões prontas`; if (prontos === 3) fechar(3, ev.segundos); }
        if (ev.tipo === "prova") fechar(2, ev.segundos); if (ev.tipo === "correcao") fechar(4, ev.segundos);
        if (ev.tipo === "resultado") { fechar(5); execucao = ev.execucao; }
      }
    } catch (erro) { clearInterval(relogio); if (agora) bloco(agora, "nao_soube"); return falhou(erro, () => { provar(nova); }); }
    meu.execucao = execucao; await espera(500); painel(); painelProva(); veredito(meu, nova);
  });
}
const desenho = (nota, classe) => el("span", { innerHTML: icone(nota, classe) }).firstElementChild;

function veredito(d, nova) {
  const { resultado: r, perguntas, relatorio } = d.execucao, eu = r.placar.so_notas, caiu = eu.armadilhas - eu.armadilhas_evitadas, erros = eu.errada;
  const armadilhas = caiu ? `caí em ${caiu} das ${eu.armadilhas} armadilhas` : "não caí em nenhuma armadilha";
  const frase = {
    aprovada: `Só com as notas acertei ${pct(eu.acerto)} e ${armadilhas}, então a base passou.`,
    reprovada: `Só com as notas acertei ${pct(eu.acerto)}, ${erros ? `dei ${erros} ${erros === 1 ? "resposta errada" : "respostas erradas"} e ` : ""}${armadilhas}. A base não passou, então vale conferir no documento antes de usar o que eu responder.`,
    dispensavel: `Só com as notas acertei ${pct(eu.acerto)}, mas sem material nenhum já acertava ${pct(r.placar.sem_material.acerto)}, então para este documento a base não faz diferença.`,
    inconclusiva: "Nem com o documento aberto eu fui bem, então o problema está na prova, e ela precisa ser refeita.",
  }[r.veredito];
  const placar = el("div", { className: "placar" });
  Object.entries(QUEM).forEach(([q, nome], k) => { const s = mosaico(ordenar(perguntas).map((p) => p.quem[q].nota), 20, "assenta", `${nome}: ${pct(r.placar[q].acerto)}`); s.style.setProperty("--vez", "30ms"); s.querySelectorAll("[data-estado]").forEach((g, i) => g.style.setProperty("--i", i + k * 8)); placar.append(el("b", {}, pct(r.placar[q].acerto)), el("span", {}, nome), s); });
  const certo = d.exemplo?.perguntas && fonte.gravada ? d.exemplo.perguntas.map((n) => perguntas.find((p) => p.n === n)) : [["errada", "inventou", "parcial", "nao_soube"], ["certa"], ["evitou"]].map((g) => perguntas.find((p) => g.includes(p.quem.so_notas.nota))).filter(Boolean);
  ancora = diz(el("h3", {}, TITULO[r.veredito]), el("p", {}, frase), placar, relatorio ? el("div", { className: "acoes fica" }, el("a", { href: relatorio, download: "" }, "Baixar o relatório")) : null);
  diz(fonte.gravada ? "Agora pode me perguntar. Estas caíram na prova:" : "Agora pode me perguntar o que quiser. Se ajudar, estas caíram na prova:",
    acoes(...certo.map((p) => [p.pergunta, () => { perguntar(p.pergunta, p); }])));
}

async function perguntar(texto, p) {
  if (ocupado) return; ancora = null; ancora = pessoa(el("p", {}, texto)); if (!doc?.notas) return diz(fonte.gravada ? "Primeiro preciso de um documento para estudar. Aqui na página vale escolher um dos três exemplos." : "Primeiro preciso de um documento para estudar.");
  await trabalhar(async () => {
    const li = diz(el("div", { className: "pensando", innerHTML: [0, 1, 2].map(() => icone("neutra", "pulsa")).join("") })); [...li.firstElementChild.children].forEach((s, i) => (s.style.animationDelay = i * 160 + "ms")); li.setAttribute("aria-label", "Procurando nas notas");
    let r; try { r = await fonte.perguntar(doc, texto, p); } catch (erro) { li.remove(); return falhou(erro); }
    li.remove(); antes = [...antes, { pergunta: texto, resposta: r.resposta ?? "" }].slice(-3);
    if (r.sem_gravacao) return diz("Essa eu não tenho gravada. Com as provas gravadas eu só consigo repetir as 20 perguntas, e para perguntar qualquer coisa vale " + (estado ? "ligar o modelo." : "baixar e rodar no seu computador."), acoes(...outras()), estado ? comoLigar() : baixe());
    p = r.p ?? p;
    const partes = [r.gravada ? el("p", { className: "menor" }, `A mais próxima que tenho gravada é “${r.gravada}”`) : null];
    if (r.situacao === "nao_consta") partes.push("Isso não está nas minhas notas, então prefiro não responder.");
    else partes.push(r.resposta);
    const nota = fonte.gravada && doc.execucao ? p?.quem.so_notas.nota : null;
    if (nota === "evitou") partes.push(el("p", { className: "menor" }, "Era uma das armadilhas da prova, e o documento também não responde."));
    else if (nota) partes.push(el("p", { className: "menor" }, "Na prova, esta resposta foi corrigida como ", etiqueta(nota), nota === "certa" ? "." : `. No documento está assim: ${p.gabarito}`));
    else if (r.situacao !== "nao_consta" && doc.execucao?.resultado.veredito === "reprovada") partes.push(el("p", { className: "menor" }, "Esta base foi reprovada na prova, então vale conferir no documento."));
    if (r.notas?.length) partes.push(el("details", { className: "fonte" }, el("summary", {}, fonte.gravada ? "Ver a nota mais próxima desta resposta" : r.notas.length === 1 ? "Ver de qual nota saiu" : `Ver de quais notas saiu`), el("ul", {}, ...r.notas.map((n) => el("li", {}, n.texto, el("small", {}, `No documento${doc.exemplo?.nova ? " antigo" : ""}: “${n.citacao}”`))))));
    diz(...partes);
  });
  if (matchMedia("(pointer: fine)").matches) $("texto").focus({ preventScroll: true });
}
/* três perguntas gravadas que ainda não foram feitas */
const outras = () => { const feitas = new Set([...document.querySelectorAll(".voce, .acoes button")].map((v) => v.textContent)); return ordenar(doc.e.perguntas).filter((q) => !feitas.has(q.pergunta)).slice(0, 2).map((q) => [q.pergunta, () => { perguntar(q.pergunta, q); }]); };
/* aberto no computador da pessoa, mas sem conta nenhuma: segue com as provas gravadas e diz como ligar */
const comoLigar = () => el("ul", { className: "como" }, ...estado.vias.map((v) => el("li", {}, el("a", { href: v.link, target: "_blank", rel: "noopener" }, v.nome), `, é só ${v.como}.`)));
const baixe = () => el("div", { className: "acoes fica" }, el("a", { className: "botao", href: "teste-de-conhecimento-ia.zip", download: "" }, "Baixar para testar"));
function explicarDownload(nome) {
  if (nome) pessoa(papel(nome));
  if (estado) return diz("Para estudar um documento seu eu preciso falar com o modelo, e qualquer uma destas resolve. Depois é só abrir o aplicativo de novo.", comoLigar());
  diz(nome ? "Aqui na página eu não consigo ler o seu arquivo, e ele nem saiu do seu computador. Para testar com ele, vale baixar o projeto e rodar aí mesmo." : "Para testar com um documento seu, vale baixar o projeto e rodar no seu computador.",
    el("ol", { className: "como" }, el("li", {}, "Baixar e descompactar a pasta."), el("li", {}, "No Windows, dar dois cliques em iniciar.bat. No Mac ou no Linux, rodar sh iniciar.sh no terminal."), el("li", {}, "Mandar o documento nesta mesma tela, que abre sozinha.")),
    el("p", { className: "menor" }, "Precisa do Python 3.10 ou mais novo, e do Claude Code ou de uma conta na API da Anthropic. O custo aparece antes de gastar."), baixe());
}

/* ---------- escrever, anexar e soltar ---------- */
function liberar() {
  const parar = ocupado && !!controle; $("enviar").classList.toggle("parar", parar); $("enviar").setAttribute("aria-label", parar ? "Parar" : "Enviar pergunta"); $("enviar").title = parar ? "Parar" : "";
  $("enviar").disabled = !parar && (ocupado || !$("texto").value.trim()); $("anexar").disabled = ocupado;
  $("texto").placeholder = doc?.notas ? "Faça uma pergunta" : fonte.gravada ? "Escolha um documento" : "Mande um documento";
}
const crescer = () => { const t = $("texto"); t.style.height = "auto"; t.style.height = t.scrollHeight + "px"; };
$("texto").addEventListener("input", () => { crescer(); liberar(); });
$("texto").addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); if (!ocupado) $("escrever").requestSubmit(); } });
$("escrever").addEventListener("submit", (e) => { e.preventDefault(); if (controle) return controle.abort(); const texto = $("texto").value.trim(); if (!texto || ocupado) return; $("texto").value = ""; crescer(); liberar(); perguntar(texto); });
const chegou = (f) => { if (!f || ocupado) return; fonte.gravada ? explicarDownload(f.name) : receber({ arquivo: f }); };
$("anexar").onclick = () => (fonte.gravada ? explicarDownload() : $("arquivo").click());
$("arquivo").onchange = (e) => { chegou(e.target.files[0]); e.target.value = ""; };
let dentro = 0; const temArquivo = (e) => e.dataTransfer?.types.includes("Files");
addEventListener("dragenter", (e) => { if (temArquivo(e)) { dentro++; document.body.classList.add("soltando"); } });
addEventListener("dragleave", (e) => { if (temArquivo(e) && --dentro <= 0) { dentro = 0; document.body.classList.remove("soltando"); } });
addEventListener("dragover", (e) => temArquivo(e) && e.preventDefault());
addEventListener("drop", (e) => { if (!temArquivo(e)) return; e.preventDefault(); dentro = 0; document.body.classList.remove("soltando"); chegou(e.dataTransfer.files[0]); });

(async () => {
  $("marca").innerHTML = Blocos.marca();
  if (location.protocol === "http:" && /^(127\.0\.0\.1|localhost)$/.test(location.hostname) && !new URLSearchParams(location.search).has("demo")) {
    estado = await fetch("/api/estado").then((r) => (r.ok ? r.json() : null)).catch(() => null);
    if (estado?.vias.some((v) => v.pronta)) {
      fonte = vivo; $("por-onde").hidden = false; $("via").replaceChildren(...estado.vias.map((v) => el("option", { value: v.id, disabled: !v.pronta, title: v.como }, v.nome + (v.pronta ? "" : " (falta configurar)"))));
    }
  }
  $("modo").hidden = !fonte.gravada; $("baixar").hidden = !fonte.gravada || !!estado; comecar(); liberar();
  window.pronto = true;
})();
