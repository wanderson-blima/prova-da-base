/* Os diagramas da arquitetura. Tudo o que aparece dentro deles vem de dados.js: as duas provas do agente, as notas e a base. */
(() => {
  const D = window.DADOS, $ = (id) => document.getElementById(id), pct = (v) => Math.round(v * 100) + '%';
  const el = (tag, props = {}, ...filhos) => { const e = Object.assign(document.createElement(tag), props); e.append(...filhos); return e; };
  const html = (texto, classe = '') => el('div', { className: classe, innerHTML: texto });
  const icone = (estado, i = 3) => `<svg viewBox="-8 -8 116 116" aria-hidden="true">${Blocos.um(estado, 0, 0, 100, i)}</svg>`;
  const NOTA = { certa: 'Certa', parcial: 'Pela metade', errada: 'Errada', nao_soube: 'Não soube' };
  const { antes, depois, base } = D.portao, estudo = D.execucoes.find((e) => e.pasta === 'politica-1');
  const velha = base.find((v) => v.veredito === 'sem_prova'), nova = base.find((v) => v.em_uso), versao = (v) => v.titulo.match(/versão ([\d.]+)/)[1];
  // a pergunta que se acompanha: o prazo que mudou de uma versão para a outra
  const N = 17, daVez = (p) => p.perguntas.find((x) => x.n === N), q = estudo.perguntas.find((x) => x.n === N), trecho = q.trecho, iNota = estudo.bastidores.nota_do_trecho.indexOf(trecho);
  const secao = (doc) => D.documentos[doc].find((_, i) => i === Number(trecho.slice(1)) - 1), frase = (doc) => secao(doc).texto.match(/são respondidos em até (\d+) dias corridos/);
  const prazo = { velho: frase('antiga')[1], novo: frase('politica')[1] };
  const curta = (r) => r.match(/^.*?[.](?=\s|$)/)?.[0] ?? r;

  const placar = (perguntas, nota) => { const l = [...perguntas].sort((a, b) => (a.tipo === 'armadilha') - (b.tipo === 'armadilha')); return html(l.map((p, i) => icone(nota(p), i)).join(''), 'grade'); };
  const barra = (v, passou) => html(`<b>${pct(v)}</b> de acerto<div class="barra-min ${passou ? '' : 'nao'}"><i style="width:${v * 100}%"></i><u></u></div><small>o mínimo é 80%</small>`, 'conta');
  const provaFeita = (resultado, perguntas, nota, titulo) => [placar(perguntas, nota), barra(resultado.placar.so_notas.acerto, resultado.veredito === 'aprovada'), el('strong', { className: 'selo' }, titulo)];
  const linhaBase = (v, situacao, classe) => { const d = el('div', { className: 'versao ' + classe }, el('b', {}, `Versão ${versao(v)}`), el('span', {}, situacao)); d.insertAdjacentHTML('beforeend', `<span class="fichas" aria-label="${v.notas} notas">${'<i></i>'.repeat(v.notas)}</span>`); d.append(el('small', {}, `${v.notas} notas`)); return d; };
  const conversa = (r, corrigida, vazio) => [el('p', { className: 'fala' }, q.pergunta), r ? el('p', { className: 'dita' }, curta(r.resposta)) : el('p', { className: 'dita espera' }, vazio), ...(r && corrigida ? [html(`${icone(r.nota)} ${NOTA[r.nota]}`, 'corrigida')] : [])];

  const documento = () => { const p = el('div', { className: 'papel' }); p.innerHTML = `<b>politica-3.0.md</b><p>Pedidos de titulares sobre os próprios dados […] são respondidos em até <s>${prazo.velho}</s> <mark>${prazo.novo} dias corridos</mark>.</p><small>antes, na 2.0, eram ${prazo.velho} dias</small>`; return p; };
  const notaDe = (p) => p.nota, notasSo = (p) => p.quem.so_notas.nota;
  const semProva = () => [placar(antes.perguntas, () => 'neutra'), el('div', { className: 'conta espera' }, 'Ainda ninguém fez esta prova.')];
  const soVelha = () => [linhaBase(velha, 'em uso, sem prova', 'antiga')], comNova = () => [linhaBase(nova, 'em uso, aprovada', 'atual'), linhaBase(velha, 'no histórico', 'fora')];
  const caiu = pct(antes.resultado.placar.so_notas.acerto), subiu = pct(depois.resultado.placar.so_notas.acerto), passou = pct(estudo.resultado.placar.so_notas.acerto);

  const MOMENTOS = [
    { nome: 'A regra muda', texto: `A política nova baixou o prazo de ${prazo.velho} para ${prazo.novo} dias. A base ainda é a da versão ${versao(velha)}, que nunca passou por prova, então o agente responde ${prazo.velho} e ninguém percebe.`,
      trilhos: { consulta: 'vivo' }, foco: ['p-documento', 'p-base', 'p-agente'], prova: semProva, base: soVelha, agente: () => conversa(daVez(antes)) },
    { nome: 'O agente é barrado', texto: `O agente que está no ar faz a prova do documento novo, acerta ${caiu} e é barrado. Com isso dá para saber que a base dele está velha sem esperar alguém reclamar.`,
      trilhos: { volta: 'vivo', consulta: 'fechado' }, foco: ['p-prova', 'p-agente'], prova: () => provaFeita(antes.resultado, antes.perguntas, notaDe, 'Barrado'), base: soVelha, agente: () => conversa(daVez(antes), true) },
    { nome: 'A base nova passa', texto: `A IA estuda o documento novo e escreve ${nova.notas} notas, que acertam ${passou} da mesma prova. Só aí elas entram na base, e a versão ${versao(velha)} vai para o histórico, caso alguém precise voltar.`,
      trilhos: { estudo: 'vivo', entrada: 'vivo' }, foco: ['p-documento', 'p-prova', 'p-base'], prova: () => provaFeita(estudo.resultado, estudo.perguntas, notasSo, 'Aprovada'), base: comNova, agente: () => conversa(null, false, 'Nada muda no agente. Na próxima pergunta ele já lê a versão nova.') },
    { nome: 'O agente é liberado', texto: `O mesmo agente refaz a mesma prova, acerta ${subiu} e é liberado, agora respondendo ${prazo.novo} dias.`,
      trilhos: { consulta: 'vivo', volta: 'vivo' }, foco: ['p-prova', 'p-base', 'p-agente'], prova: () => provaFeita(depois.resultado, depois.perguntas, notaDe, 'Liberado'), base: comNova, agente: () => conversa(daVez(depois), true) },
  ];
  const largo = matchMedia('(min-width: 68rem)');
  let trilhos;
  const ligar = () => { const l = largo.matches, chega = (id) => (l ? $(id) : $(id).closest('article')); // em pé, a seta para antes do título da etapa seguinte
   
    return [
      { id: 'estudo', de: [$('p-documento'), l ? 'direita' : 'baixo', 0.5], para: [chega('p-prova'), l ? 'esquerda' : 'cima', 0.5] },
      { id: 'entrada', de: [$('p-prova'), l ? 'direita' : 'baixo', 0.5], para: [chega('p-base'), l ? 'esquerda' : 'cima', 0.5] },
      { id: 'consulta', de: [$('p-base'), l ? 'direita' : 'baixo', 0.5], para: [chega('p-agente'), l ? 'esquerda' : 'cima', 0.5] },
      { id: 'volta', de: [$('p-agente'), l ? 'baixo' : 'direita', 0.5], para: [$('p-prova'), l ? 'baixo' : 'direita', 0.5], volta: l ? 34 : 26, rotulo: l ? $('volta') : null },
    ]; };

  // só troca o que mudou de um momento para o outro; a prova é refeita inteira, bloco a bloco
  const trocar = (alvo, novos, tudo) => { const velhos = [...alvo.children]; novos.forEach((n, k) => { const v = velhos[k]; if (!v) alvo.append(n); else if (tudo || v.outerHTML !== n.outerHTML) v.replaceWith(n); }); velhos.slice(novos.length).forEach((v) => v.remove()); };
  let atual = -1, andando = 0, escolheu = false;
  function abrir(i, animar = true) {
    if (i === atual) return; atual = i; const m = MOMENTOS[i];
    [...$('momentos').children].forEach((b, k) => b.setAttribute('aria-pressed', k === i));
    $('momento').textContent = m.texto;
    for (const [id, fazer] of [['p-prova', m.prova], ['p-base', m.base], ['p-agente', m.agente]]) trocar($(id), fazer(), id === 'p-prova');
    $('p-prova').querySelectorAll('.grade svg').forEach((s, k) => s.style.setProperty('--i', k));
    for (const p of $('mapa').querySelectorAll('.placa')) p.classList.toggle('fora-do-foco', !m.foco.includes(p.id));
    $('mapa').classList.toggle('animado', animar); trilhos?.acender(m.trilhos, animar);
  }
  $('p-documento').append(documento());
  $('momentos').append(...MOMENTOS.map((m, i) => el('button', { type: 'button', onclick: () => { escolheu = true; clearTimeout(andando); abrir(i); } }, m.nome)));
  abrir(0, false);

  /* o caminho de volta: da nota até a frase do documento e até a prova que a liberou */
  const dl = (id, pares) => $(id).append(...pares.flatMap(([t, v, classe]) => [el('dt', {}, t), el('dd', { className: classe ?? '' }, v)]));
  const f = frase('politica')[0], t = secao('politica').texto, onde = t.indexOf(f);
  $('f-frase').append(t.slice(0, onde).split('\n').at(-1), el('mark', {}, f), t.slice(onde + f.length).split('\n')[0]);
  $('f-onde').textContent = `politica-3.0.md, trecho ${trecho}`;
  dl('f-campos', [['versao', String(nova.id), 'liga'], ['n', String(iNota + 1)], ['texto', estudo.notas[iNota]], ['trecho', trecho, 'liga-doc'], ['citacao', estudo.bastidores.citacoes[iNota].match(/^.*?[.](?=\s|$)/)?.[0] ?? estudo.bastidores.citacoes[iNota]]]);
  dl('f-dados', [['id', String(nova.id), 'liga'], ['titulo', `[…], versão ${versao(nova)}`], ['veredito', nova.veredito], ['acerto', pct(estudo.resultado.placar.so_notas.acerto)], ['prova', 'politica-1'], ['em_uso', '1']]);
  const uso = linhaBase(nova, 'em uso, aprovada', 'atual'); $('b-em-uso').append(uso);

  /* uma pergunta pelo caminho inteiro */
  const quem = q.quem, letras = estudo.bastidores.letras[N], LUGAR = { sem_material: 'Sem material', so_notas: 'Só com as notas', com_documento: 'Só com o documento' };
  const citado = `…são respondidos em até <mark>${prazo.novo} dias corridos</mark>.`;
  const caem = new Set(estudo.bastidores.pergunta_do_trecho.filter(Boolean));
  $('k-divide').append(html(Array.from({ length: estudo.bastidores.trechos }, (_, i) => { const id = `T${String(i + 1).padStart(3, '0')}`; return `<i class="${id === trecho ? 'este' : caem.has(id) ? 'cai' : ''}"></i>`; }).join(''), 'trechos'), html(`<p>${citado}</p><small>trecho ${Number(trecho.slice(1))} de ${estudo.bastidores.trechos}, um dos sorteados</small>`));
  $('k-estuda').append(html(`<p>${estudo.notas[iNota]}</p><small>uma das ${estudo.notas.length} notas, e a frase que ela cita existe no documento</small>`));
  $('k-monta').append(placar(estudo.perguntas, (p) => (p.tipo === 'armadilha' ? 'evitou' : 'neutra')), html(`<p>${q.pergunta}</p>`));
  $('k-responde').append(...Object.entries(LUGAR).map(([k, nome]) => html(`<b>${nome}</b><p class="${quem[k].resposta ? '' : 'mudo'}">${quem[k].resposta ? curta(quem[k].resposta) : 'Não sei.'}</p>`, 'resposta')));
  $('k-corrige').append(...Object.entries(letras).map(([letra, k]) => html(`<b class="letra">${letra}</b><p>${curta(quem[k].resposta)}</p><span class="corrigida">${icone(quem[k].nota)} ${NOTA[quem[k].nota]}</span>`, 'resposta')));
  $('k-decide').append(...Object.entries(LUGAR).map(([k, nome]) => { const v = estudo.resultado.placar[k].acerto; return html(`<b>${nome}</b><div class="barra-min"><i style="width:${v * 100}%"></i>${k === 'so_notas' ? '<u></u>' : ''}</div><span>${pct(v)}</span>`, 'medida'); }), html(`<small>a marca é o mínimo de 80%, e as notas passaram</small>`));

  document.fonts.ready.then(() => {
    const montar = () => { trilhos?.soltar(); trilhos = Trilhos($('mapa').querySelector('.trilhos'), ligar()); trilhos.acender(MOMENTOS[atual].trilhos, false); };
    montar(); largo.addEventListener('change', montar);
    const l = matchMedia('(min-width: 60rem)'); let dois = []; const outros = () => {
      dois.forEach((d) => d.soltar()); dois = [Trilhos($('fio-da-nota').querySelector('.trilhos'), [{ id: 'a', de: [$('f-nota'), l.matches ? 'esquerda' : 'cima', 0.5], para: [$('f-doc'), l.matches ? 'direita' : 'baixo', 0.5] }, { id: 'b', de: [$('f-nota'), l.matches ? 'direita' : 'baixo', 0.5], para: [$('f-versao'), l.matches ? 'esquerda' : 'cima', 0.5] }]), Trilhos($('portas').querySelector('.trilhos'), [...document.querySelectorAll('.porta')].map((p, i) => ({ id: 'p' + i, de: [$('b-em-uso'), l.matches ? 'direita' : 'baixo', l.matches ? 0.5 : 0.06], para: [p, 'esquerda', l.matches ? 0.5 : 0.3] })))]; dois[0].acender({ a: 'vivo', b: 'vivo' }, false); dois[1].acender({ p0: 'vivo', p1: 'vivo', p2: 'vivo' }, false); };
    outros(); l.addEventListener('change', outros);
    // passa pelos quatro momentos uma vez, quando a pessoa chega aqui; depois é ela quem escolhe
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const olho = new IntersectionObserver(([v]) => { if (!v.isIntersecting) return; olho.disconnect(); if (escolheu) return; trilhos.acender(MOMENTOS[0].trilhos); if (!largo.matches) return; const seguir = (i) => { andando = setTimeout(() => { abrir(i); if (i < 3) seguir(i + 1); }, 6500); }; seguir(1); }, { threshold: 0.45 }); olho.observe($('mapa'));
  });
})();
