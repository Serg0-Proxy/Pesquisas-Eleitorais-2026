/* Teste de interface do dashboard (sem navegador): carrega o HTML gerado no jsdom, troca o Plotly por um
   substituto e confere navegação, filtros, cartões, destaques, tabelas, simulador, ranking e exportação.
   Os valores esperados (ex.: Out 4 = 46.5% / 48.1%) valem para o CSV atual; mudou o CSV, atualize-os.
   Uso (na raiz do projeto):  pesquisas build --offline && npm install jsdom --no-save && node tests/interface/teste_interface.js */
const fs = require('fs'); const { JSDOM } = require('jsdom');
let html = fs.readFileSync(process.argv[2] || 'site/index.html', 'utf8');
const todos = [...html.matchAll(/<script[^>]*>[\s\S]*?<\/script>/g)].map(m => m[0]);
const nav = todos[todos.length - 1];
const dados = todos.find(t => t.startsWith('<script type="application/json" id="dados-filtros"'));
html = html.replace(/<script[^>]*>[\s\S]*?<\/script>/g, '');
const stub = '<script>window.chamadas=[];window.Plotly={Plots:{resize(){}},update(){},relayout(){},react(el,data,layout){window.chamadas.push({id:el.id,n:data.length,layout})}};</script>';
html = html.replace('</body>', () => dados + stub + nav + '</body>');
const novo = () => new JSDOM(html, { runScripts: 'dangerously', url: 'file:///x/index.html', virtualConsole: new (require('jsdom').VirtualConsole)() });
let dom = novo(); let w = dom.window, d = w.document;
const $ = s => d.querySelector(s), $$ = s => [...d.querySelectorAll(s)];
const muda = (sel, valor) => { sel.value = valor; sel.dispatchEvent(new w.Event('change')); };
const ult = id => [...w.chamadas].reverse().find(c => c.id === id);
const textoKpis = id => [...d.querySelectorAll('#' + id + ' .kpi')].map(k => k.textContent.replace(/\s+/g, ' ').trim());
const res = []; const teste = (nome, cond, extra = '') => { res.push(cond); console.log((cond ? 'OK   ' : 'FALHA') + ' ' + nome + (cond ? '' : '  → ' + extra)); };

// 1) estado inicial
let k = textoKpis('kpis-intencao');
teste('inicial: 3 cartões de intenção com Lula 46.5% e Flávio 48.1% (Out 4)', k.length === 3 && k[0].includes('46.5%') && k[1].includes('48.1%') && k[0].includes('média Out 4'), JSON.stringify(k));
teste('inicial: nenhum gráfico redesenhado (já vieram no HTML)', w.chamadas.length === 0);
teste('inicial: sem chips de filtro', $$('.chips-ativos').every(c => c.children.length === 0));
const nPag = $$('.f-inst').length; teste('barra de filtros em 3 páginas (visão geral, placar, tabela)', nPag === 3, nPag);

// 2) instituto: Genial/Quaest
$$('.f-inst')[0].value = 'Genial/Quaest'; muda($$('.f-inst')[0], 'Genial/Quaest');
teste('instituto → todas as barras sincronizadas', $$('.f-inst').every(s => s.value === 'Genial/Quaest'));
teste('instituto → chip "Instituto: Genial/Quaest ×"', $$('.chips-ativos')[0].textContent.includes('Instituto: Genial/Quaest ×'));
let c = ult('graf-intencao');
teste('instituto → gráfico de intenção com 5 traços (3 + média geral Lula/Flávio)', c && c.n === 5, JSON.stringify(c && c.n));
k = textoKpis('kpis-intencao');
teste('instituto → cartões sem a palavra "média" e com o valor da Quaest (45.0%)', k[0].includes('Lula — Out 4') && !k[0].includes('média') && k[0].includes('45.0%'), JSON.stringify(k[0]));
const linhasVis = $$('#page-tabela tbody tr[data-inst]').filter(t => !t.hidden);
teste('instituto → tabela só com linhas da Quaest (' + linhasVis.length + ')', linhasVis.length > 0 && linhasVis.every(t => t.dataset.inst === 'Genial/Quaest'));
teste('instituto → linha de média trocada pela do instituto', $$('#page-tabela tr.media-row').filter(t => !t.hidden).every(t => t.dataset.mediaInst === 'Genial/Quaest'));
const secVis = $$('.tabela-periodo').filter(s => !s.hidden);
teste('instituto → só aparecem períodos em que a Quaest tem pesquisa (' + secVis.length + ')', secVis.length > 0 && secVis.length < 13 && secVis.every(s => JSON.parse(s.dataset.contagens)['Genial/Quaest'] > 0));

// 3) instituto sem rejeição (Colectta)
muda($$('.f-inst')[0], 'Colectta');
teste('Colectta → rejeição: gráfico oculto e aviso visível', $('#graf-rejeicao').hidden && !$('#vazio-rejeicao').hidden && /não divulgou rejeição/.test($('#vazio-rejeicao').textContent));
teste('Colectta → cartões de rejeição dizem "Nenhuma pesquisa com rejeição"', textoKpis('kpis-rejeicao')[0].includes('Nenhuma pesquisa com rejeição'));
teste('Colectta → placar de rejeição sem períodos', $('#sel-pr').hidden && $('#pr-cards .vazio'));

// 4) intervalo De/Até
$$('.f-limpar')[0].click();
teste('Limpar → estado padrão e sem chips', $$('.f-inst').every(s => s.value === '') && $$('.chips-ativos').every(c => c.children.length === 0));
muda($$('.f-de')[0], 'Dom1'); muda($$('.f-ate')[0], 'Dom2');
teste('Até Out 2 → cartões usam Out 2', textoKpis('kpis-intencao')[0].includes('Out 2') , JSON.stringify(textoKpis('kpis-intencao')[0]));
c = ult('graf-intencao'); const faixa = c && c.layout.xaxis.range;
teste('De Out 1 / Até Out 2 → eixo x recortado em 2 períodos (' + JSON.stringify(faixa) + ')', faixa && Math.abs((faixa[1] - faixa[0]) - 2) < 1e-9, JSON.stringify(faixa));
teste('intervalo → tabelas só de Out 1 e Out 2', $$('.tabela-periodo').filter(s => !s.hidden).map(s => s.dataset.periodo).join() === 'Dom1,Dom2');
const opts = [...$('#sel-pv').options].map(o => o.value).join();
teste('intervalo → seletor do placar só com Out 1 e Out 2 (' + opts + ')', opts === 'Dom1,Dom2');
c = ult('graf-placar-intencao');
teste('intervalo → placar "todos" recortado no eixo y e mais baixo', c && c.layout.yaxis.range && c.layout.height === 90 + 32 * 2, JSON.stringify(c && [c.layout.yaxis.range, c.layout.height]));

// 5) correção De > Até
muda($$('.f-de')[0], 'Dom4');
teste('De depois de Até → Até acompanha (Out 4)', $$('.f-ate').every(s => s.value === 'Dom4') && $$('.f-de').every(s => s.value === 'Dom4'));
muda($$('.f-ate')[0], 'Dom1');
teste('Até antes de De → De acompanha (Out 1)', $$('.f-de').every(s => s.value === 'Dom1') && $$('.f-ate').every(s => s.value === 'Dom1'));

// 6) chip remove um filtro
muda($$('.f-ate')[0], 'Dom3'); muda($$('.f-inst')[0], 'Datafolha');
const chips = [...$$('.chips-ativos')[0].children];
teste('chips: Instituto, De e Até aparecem (' + chips.map(x => x.textContent).join(' | ') + ')', chips.length === 3);
chips.find(x => x.textContent.startsWith('Instituto')).click();
teste('clicar no chip do instituto volta para "todos"', $$('.f-inst').every(s => s.value === '') && $$('.f-ate').every(s => s.value === 'Dom3'));

// 7) instituto sem dados no intervalo
muda($$('.f-limpar')[0], ''); $$('.f-limpar')[0].click();
muda($$('.f-inst')[0], 'Colectta'); muda($$('.f-ate')[0], 'Set');
teste('sem dados no intervalo → aviso no gráfico e na tabela', /entre os períodos escolhidos/.test($('#vazio-intencao').textContent) && !$('#vazio-tabela').hidden);


// ===== navegação (6 páginas) =====
$$('.f-limpar')[0].click();
const estadoPag = () => ['visao','placar','analises','erro','tabela'].filter(p => !d.getElementById('page-' + p).hidden).join(',');
for (const p of ['placar','analises','erro','tabela','visao']) {
  $('.rail-btn[data-page="' + p + '"]').click();
  teste('menu → ' + p, estadoPag() === p && $('.rail-btn[data-page="' + p + '"]').classList.contains('active'), estadoPag());
}
$('[data-alvo="visao-rejeicao"]').click(); teste('pílula Rejeição', !$('#visao-rejeicao').hidden && $('#visao-intencao').hidden); $('[data-alvo="visao-intencao"]').click();

// ===== cartão principal e destaques =====
let h = $('#hero').textContent.replace(/\s+/g, ' ');
teste('cartão principal: Lula 49.2% × Flávio 50.8% e resultado oficial 51.8% (Out 4)', h.includes('Lula 49.2%') && h.includes('Flávio 50.8%') && h.includes('Lula 51.8%') && h.includes('-2.6'), h);
teste('cartão principal: marcador do resultado oficial em 51.79%', $('#hero .marca').style.left === '51.79%', $('#hero .marca').style.left);
teste('destaques (todos): 5 cartões', $$('#destaques .destaque').length === 5, $$('#destaques .destaque').length);
muda($$('.f-inst')[0], 'Genial/Quaest');
teste('destaques (instituto): 3 cartões e cartão principal sem "média"', $$('#destaques .destaque').length === 3 && /pesquisa mais recente do instituto/.test($('#hero').textContent));
$$('.f-limpar')[0].click();
muda($$('.f-ate')[0], 'Set');
teste('Até Set → cartão principal fala de Setembro e destaques trocam', $('#hero').textContent.includes('Setembro') && !$('#destaques').textContent.includes('resultado oficial'));
$$('.f-limpar')[0].click();

// ===== ver tabela =====
const bt = $('[data-tabela="intencao"]'); bt.click();
const linhasT = $$('#tab-intencao tbody tr').length;
teste('Ver tabela (intenção): mostra a tabela, esconde o gráfico, 13 períodos (' + linhasT + ')', !$('#tab-intencao').hidden && $('#graf-intencao').parentElement.hidden && linhasT === 13 && bt.textContent === 'Ver gráfico');
muda($$('.f-ate')[0], 'Set');
teste('Ver tabela respeita o filtro Até (9 linhas)', $$('#tab-intencao tbody tr').length === 9, $$('#tab-intencao tbody tr').length);
$$('.f-limpar')[0].click(); bt.click();
teste('Ver gráfico: volta ao gráfico', $('#tab-intencao').hidden && !$('#graf-intencao').parentElement.hidden);
$('[data-tabela="erro"]').click();
teste('Ver tabela (erro): 20 institutos', $$('#tab-erro tbody tr').length === 20, $$('#tab-erro tbody tr').length); $('[data-tabela="erro"]').click();

// ===== simulador =====
teste('simulador: 9 cenários na tabela', $$('#sim-tabela tbody tr').length === 9);
let r = $('#sim-resultado').textContent.replace(/\s+/g, ' ');
teste('simulador (todos/simples, Out 4): Lula 46.5%, Flávio 48.1%, erro -2.6, 19 institutos', r.includes('46.5%') && r.includes('48.1%') && r.includes('-2.6 p.p.') && r.includes('19'), r);
muda($('#sim-inclusao'), 'amostra'); muda($('#sim-peso'), 'n');
r = $('#sim-resultado').textContent.replace(/\s+/g, ' ');
teste('simulador (amostras maiores, peso n): 9 institutos e Lula 47.2%', r.includes('47.2%') && /Institutos na média\s*9/.test(r), r);
teste('simulador: a linha do cenário escolhido fica destacada', $$('#sim-tabela tr.media-row').length === 1);
muda($('#sim-periodo'), 'Jan'); 
teste('simulador: período sem pesquisas de amostra grande mostra aviso ou cenário', $('#sim-resultado').textContent.length > 0);

// ===== ranking =====
const rl = $$('#rank-lula li'), rf = $$('#rank-flavio li');
teste('ranking: 5 + 5 institutos, 1º de Lula = VOX 50.6%', rl.length === 5 && rf.length === 5 && rl[0].textContent.includes('VOX') && rl[0].textContent.includes('50.6%'), rl[0] && rl[0].textContent);

// ===== exportar CSV =====
w.HTMLAnchorElement.prototype.click = function () { w.__csv = decodeURIComponent(this.href.split(',').slice(1).join(',')); };
$('#btn-exportar').click();
let linhasCsv = w.__csv.trim().split('\n');
teste('exportar CSV (sem filtro): cabeçalho + 202 pesquisas', linhasCsv[0] === 'data,instituto,lula,flavio,nulo,rej_lula,rej_flavio,margem_erro' && linhasCsv.length === 203, linhasCsv.length);
muda($$('.f-inst')[0], 'Genial/Quaest'); w.__csv = ''; $('#btn-exportar').click();
linhasCsv = w.__csv.trim().split('\n');
const nQ = $$('#page-tabela tbody tr[data-inst]').filter(t => !t.hidden).length;
teste('exportar CSV (Quaest): só as linhas visíveis (' + (linhasCsv.length - 1) + ')', linhasCsv.length - 1 === nQ && linhasCsv.slice(1).every(l => l.includes('Genial/Quaest')), linhasCsv.length);
$$('.f-limpar')[0].click();

// 8) todas as variantes abrem sem erro e mostram cartões
const F = JSON.parse(d.getElementById('dados-filtros').textContent);
let falhas = [];
for (const nome of ['', ...F.institutos]) { $$('.f-limpar')[0].click(); muda($$('.f-inst')[0], nome); if (textoKpis('kpis-intencao').length !== 3) falhas.push(nome); }
teste('as ' + (F.institutos.length + 1) + ' variantes (todos + cada instituto) renderizam 3 cartões', falhas.length === 0, falhas.join());
process.exit(res.every(Boolean) ? 0 : 1);
