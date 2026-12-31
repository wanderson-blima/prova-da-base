/* Lê dados.js (execuções gravadas) e desenha a prova. Cada bloco é uma pergunta de verdade. */
const CASOS = {
  politica: ['Base em dia', 'Política de uma empresa fictícia', 'O modelo nunca tinha visto este documento, então tudo o que acerta vem das notas que ele mesmo escreveu.'],
  antiga: ['Base desatualizada', 'Notas da versão antiga, prova da nova', 'As notas são bem escritas, mas vieram da política anterior, e queria ver se a prova perceberia isso.'],
  lgpd: ['Lei conhecida', 'LGPD, artigos 1º a 22', 'O modelo já conhecia a lei, então aqui queria entender se ainda vale montar uma base para ele.'],
};
const VEREDITO = { aprovada: 'aprovada', dispensavel: 'confiável, mas dispensável', reprovada: 'reprovada', inconclusiva: 'inconclusiva' };
const NOTA = { certa: 'Certa', parcial: 'Pela metade', errada: 'Errada', nao_soube: 'Não soube', evitou: 'Evitou a armadilha', inventou: 'Inventou' };
const PLURAL = { certa: 'certas', parcial: 'pela metade', nao_soube: 'não soube', errada: 'erradas', evitou: 'armadilhas evitadas', inventou: 'armadilhas em que caiu' };
const QUEM = { so_notas: 'Só com as notas', com_documento: 'Só com o documento', sem_material: 'Sem material' };
const $ = (id) => document.getElementById(id);
const el = (tag, props = {}, ...filhos) => { const e = Object.assign(document.createElement(tag), props); e.append(...filhos); return e; };
const desenho = (html, tag = 'span') => el(tag, { innerHTML: html });
const icone = (estado) => `<svg viewBox="-8 -8 116 116" aria-hidden="true">${Blocos.um(estado, 0, 0, 100, 3)}</svg>`;
const pct = (v) => Math.round(v * 100) + '%';
const { execucoes, documentos } = window.DADOS;
const daVez = (caso) => execucoes.filter((e) => e.cenario === caso).sort((a, b) => a.semente - b.semente);
// perguntas primeiro e armadilhas no fim, na ordem em que caíram na prova
const ordenar = (e) => [...e.perguntas.filter((p) => p.tipo !== 'armadilha'), ...e.perguntas.filter((p) => p.tipo === 'armadilha')];
const contar = (provas, quem) => { const c = {}; for (const e of provas) for (const p of e.perguntas) { const n = p.quem[quem].nota; c[n] = (c[n] || 0) + 1; } return c; };
const soPerguntas = (c) => Blocos.abrir(c);   // as armadilhas ficam fora: não contam no acerto
const resumo = (c) => Object.keys(PLURAL).filter((n) => c[n]).map((n) => `${c[n]} ${PLURAL[n]}`).join(', ');

let caso = CASOS[location.hash.slice(1)] ? location.hash.slice(1) : 'politica', prova = 0, item = 0;

function desenharCasos() {
  $('casos').replaceChildren(...Object.entries(CASOS).map(([id, [nome, sobre]]) => {
    const c = contar(daVez(id), 'so_notas');
    const b = el('button', { type: 'button', onclick: () => { caso = id; history.replaceState(null, '', '#' + id); abrirCaso(); } }, el('b', {}, nome), el('span', {}, sobre));
    b.insertAdjacentHTML('beforeend', Blocos.mosaico(soPerguntas(c), { colunas: 15, titulo: resumo(c) }));
    b.setAttribute('aria-pressed', id === caso); return b;
  }));
}

function abrirCaso() {
  const provas = daVez(caso), vereditos = {};
  for (const e of provas) vereditos[e.resultado.veredito] = (vereditos[e.resultado.veredito] || 0) + 1;
  const [principal, vezes] = Object.entries(vereditos).sort((a, b) => b[1] - a[1])[0];
  const raspando = provas.filter((e) => { const a = e.resultado.placar.so_notas.acerto; return a >= 0.8 - 1e-9 && a < 0.85; }).length;
  desenharCasos();
  $('veredito').textContent = `${CASOS[caso][0]}: ${VEREDITO[principal]} em ${vezes} de ${provas.length} provas`;
  $('frase').textContent = `${CASOS[caso][2]} O mínimo que defini para as notas é 80% de acerto` + (raspando ? `, e em ${raspando} de ${provas.length} provas elas passaram com menos de 5 pontos de folga.` : '.');

  let i = 0;
  $('quadro').replaceChildren(...provas.map((e, k) => {
    const blocos = el('div', { className: 'blocos assentar' }, ...ordenar(e).map((p, j) => {
      const nota = p.quem.so_notas.nota, b = desenho(icone(nota), 'button');
      b.type = 'button'; b.dataset.lugar = `${k}-${j}`; b.onclick = () => abrirPergunta(k, j);
      b.setAttribute('aria-label', `Prova ${k + 1}, ${p.tipo === 'armadilha' ? 'armadilha' : 'pergunta'} ${j + 1}: ${NOTA[nota]}`);
      b.innerHTML = b.innerHTML.replace(/<g transform="translate.*?<\/g>/, Blocos.um(nota, 0, 0, 100, k * 20 + j));
      const s = b.firstElementChild.style; i++;
      s.setProperty('--i', i); s.setProperty('--dx', `${(Blocos.sorteio(i, 5) - .5) * 60}px`); s.setProperty('--dy', `${-10 - Blocos.sorteio(i, 6) * 34}px`); s.setProperty('--g', `${(Blocos.sorteio(i, 7) - .5) * 80}deg`);
      return b;
    }));
    return el('div', { className: 'linha' }, el('span', {}, `Prova ${k + 1}`, el('b', {}, pct(e.resultado.placar.so_notas.acerto))), blocos);
  }));
  const c = contar(provas, 'so_notas');
  $('chave').replaceChildren(...Object.keys(PLURAL).filter((n) => c[n]).map((n) => { const s = desenho(icone(n)); s.append(el('span', {}, el('b', {}, c[n]), ' ' + (c[n] === 1 ? NOTA[n].toLowerCase() : PLURAL[n]))); return s; }));

  $('controles').replaceChildren(...['sem_material', 'com_documento'].map((q) => {
    const c2 = contar(provas, q), total = provas.reduce((t, e) => t + e.resultado.placar[q].perguntas, 0);
    const d = el('div', {}, el('b', {}, `${QUEM[q]}: ${c2.certa || 0} de ${total}`), el('p', {}, q === 'sem_material' ? 'Serve para vermos o que o modelo já sabia antes de estudar.' : 'Serve para vermos se a prova é justa, pois com o texto na mão tem que dar para acertar.'));
    d.insertAdjacentHTML('beforeend', Blocos.mosaico(soPerguntas(c2), { colunas: 15, titulo: resumo(c2) })); return d;
  }));

  // abre onde a base falhou; se não falhou, na primeira pergunta
  let onde = [0, 0];
  busca: for (const [k, e] of provas.entries()) for (const [j, p] of ordenar(e).entries()) if (['errada', 'inventou', 'parcial'].includes(p.quem.so_notas.nota)) { onde = [k, j]; break busca; }
  abrirPergunta(...onde);

  const e = provas[0], doc = caso === 'lgpd' ? 'lgpd' : 'politica'; let secao = '';
  $('assistir').href = `assistir.html#${caso}`;
  $('tam-notas').textContent = `Prova 1, ${pct(e.resultado.tamanho_das_notas)} do texto estudado`;
  $('notas').replaceChildren(el('ul', {}, ...e.notas.map((n) => el('li', {}, n))));
  $('nome-doc').textContent = CASOS[doc][1];
  $('documento').replaceChildren(...documentos[doc].flatMap((t) => { const nova = t.secao !== secao; secao = t.secao; return [...(nova && secao ? [el('p', {}, el('b', {}, secao))] : []), el('p', {}, t.texto)]; }));
  $('modelos').textContent = `${e.modelo} estudou e respondeu, ${e.corretor} conferiu e corrigiu`;
}

function abrirPergunta(k, j) {
  [prova, item] = [k, j];
  const provas = daVez(caso), p = ordenar(provas[k])[j], armadilha = p.tipo === 'armadilha';
  for (const b of $('quadro').querySelectorAll('button')) b.setAttribute('aria-pressed', b.dataset.lugar === `${k}-${j}`);
  const andar = (passo) => { const n = provas.length * 20, a = (k * 20 + j + passo + n) % n; abrirPergunta(Math.floor(a / 20), a % 20); $('pergunta').querySelector(`[data-passo="${passo}"]`).focus({ preventScroll: true }); };
  const seta = (passo, rotulo, d) => { const b = desenho(`<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${d}"/></svg>`, 'button'); b.type = 'button'; b.dataset.passo = passo; b.setAttribute('aria-label', rotulo); b.onclick = () => andar(passo); return b; };
  const dl = el('dl'), par = (t, ...d) => dl.append(el('dt', {}, t), el('dd', {}, ...d));
  par(armadilha ? 'Por que é armadilha' : 'Resposta certa', p.gabarito, ...(p.citacao ? [el('small', {}, `No documento: “${p.citacao}”`)] : []));
  for (const [q, nome] of Object.entries(QUEM)) {
    const r = p.quem[q], nota = desenho(icone(r.nota), 'strong'); nota.append(NOTA[r.nota]);
    par(nome, nota, r.resposta || '', ...(r.motivo && r.nota !== 'certa' ? [el('small', {}, `Correção: ${r.motivo}`)] : []));
  }
  $('pergunta').replaceChildren(el('header', {}, el('h3', {}, p.pergunta), el('nav', { ariaLabel: 'Mudar de pergunta' }, seta(-1, 'Pergunta anterior', 'M14.5 5.5 8 12l6.5 6.5'), seta(1, 'Próxima pergunta', 'M9.5 5.5 16 12l-6.5 6.5'))), dl);
}

$('marca').innerHTML = Blocos.marca();
abrirCaso();
