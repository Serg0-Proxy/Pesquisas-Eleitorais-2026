/* Teste de interface do dashboard (sem navegador): carrega o HTML gerado no jsdom, troca o Plotly por um
   substituto e confere navegação, filtros, cartões, destaques, tabelas, simulador, ranking e exportação.
   Os valores esperados (ex.: 19–25 out = 46.5% / 48.1%) valem para o CSV atual; mudou o CSV, atualize-os.
   Uso (na raiz do projeto):  pesquisas build --offline && npm install jsdom --no-save && node tests/interface/teste_interface.js */
const fs = require('fs'); const { JSDOM } = require('jsdom');
let html = fs.readFileSync(process.argv[2] || 'site/index.html', 'utf8');
const todos = [...html.matchAll(/<script[^>]*>[\s\S]*?<\/script>/g)].map(m => m[0]);
const nav = todos[todos.length - 1];
const dados = todos.find(t => t.startsWith('<script type="application/json" id="dados-filtros"'));
html = html.replace(/<script[^>]*>[\s\S]*?<\/script>/g, '');
const stub = '<script>window.chamadas=[];window.Plotly={Plots:{resize(){}},Fx:{unhover(){}},update(){},relayout(){},react(el,data,layout){window.chamadas.push({id:el.id,n:data.length,layout})}};</script>';
html = html.replace('</body>', () => dados + stub + nav + '</body>');
const novo = () => new JSDOM(html, { runScripts: 'dangerously', url: 'file:///x/index.html', virtualConsole: new (require('jsdom').VirtualConsole)() });
let dom = novo(); let w = dom.window, d = w.document;
const $ = s => d.querySelector(s), $$ = s => [...d.querySelectorAll(s)];
const muda = (sel, valor) => { sel.value = valor; sel.dispatchEvent(new w.Event('change')); };
const ult = id => [...w.chamadas].reverse().find(c => c.id === id);
const textoKpis = id => [...d.querySelectorAll('#' + id + ' .kpi')].map(k => k.textContent.replace(/\s+/g, ' ').trim());
const res = []; const teste = (nome, cond, extra = '') => { res.push(cond); console.log((cond ? 'OK   ' : 'FALHA') + ' ' + nome + (cond ? '' : '  → ' + extra)); };

// 1) estado inicial
const heroTxt = () => $('#hero').textContent.replace(/\s+/g, ' ');
teste('inicial: os 3 cartões de totais saíram da Visão geral', !$('#kpis-intencao') && $$('#visao-intencao .kpi').length === 0);
teste('inicial: título "Votos Válidos · 19–25 out" e "média de 19 institutos" abaixo', heroTxt().includes('Votos Válidos') && heroTxt().includes('· 19–25 out') && heroTxt().includes('média de 19 institutos') && !!$('#hero .hero-origem'), heroTxt());
teste('inicial: nenhum gráfico redesenhado (já vieram no HTML)', w.chamadas.length === 0);
teste('inicial: sem chips de filtro', $$('.chips-ativos').every(c => c.children.length === 0));
const nPag = $$('.f-inst').length; teste('barra com Instituto só em 2 páginas (visão geral e tabela); o Placar não filtra por instituto', nPag === 2 && $$('#page-placar .f-de').length === 1 && $$('#page-placar .f-inst').length === 0, nPag);
teste('placar: sem alternância Por período/Todos os períodos; os dois blocos aparecem juntos', $$('[data-vista]').length === 0 && !$('#pv-mes').hidden && !$('#pv-todos').hidden && $$('#placar-intencao .sub-titulo').map(x => x.textContent).join() === 'Por período,Todos os períodos');

// 2) instituto: Genial/Quaest
$$('.f-inst')[0].value = 'Genial/Quaest'; muda($$('.f-inst')[0], 'Genial/Quaest');
teste('instituto → todas as barras sincronizadas', $$('.f-inst').every(s => s.value === 'Genial/Quaest'));
teste('instituto → chip "Instituto: Genial/Quaest ×"', $$('.chips-ativos')[0].textContent.includes('Instituto: Genial/Quaest ×'));
let c = ult('graf-intencao');
teste('instituto → gráfico de intenção em válidos com 4 traços (2 + média geral Lula/Flávio)', c && c.n === 4, JSON.stringify(c && c.n));
teste('instituto → cartão principal sem "média" e com a Quaest (válidos 49.5%)', !heroTxt().includes('média') && heroTxt().includes('Lula 49.5%'), heroTxt());
const linhasVis = $$('#page-tabela tbody tr[data-inst]').filter(t => !t.hidden);
teste('instituto → tabela só com linhas da Quaest (' + linhasVis.length + ')', linhasVis.length > 0 && linhasVis.every(t => t.dataset.inst === 'Genial/Quaest'));
teste('instituto → linha de média trocada pela do instituto', $$('#page-tabela tr.media-row').filter(t => !t.hidden).every(t => t.dataset.mediaInst === 'Genial/Quaest'));
const secVis = $$('.tabela-periodo').filter(s => !s.hidden);
teste('instituto → só aparecem períodos em que a Quaest tem pesquisa (' + secVis.length + ')', secVis.length > 0 && secVis.length < 13 && secVis.every(s => JSON.parse(s.dataset.contagens)['Genial/Quaest'] > 0));

// 3) instituto sem rejeição (Colectta)
muda($$('.f-inst')[0], 'Colectta');
teste('Colectta → rejeição: gráfico oculto e aviso visível', $('#graf-rejeicao').hidden && !$('#vazio-rejeicao').hidden && /não divulgou rejeição/.test($('#vazio-rejeicao').textContent));
teste('Colectta → cartões de rejeição dizem "Nenhuma pesquisa com rejeição"', textoKpis('kpis-rejeicao')[0].includes('Nenhuma pesquisa com rejeição'));
teste('Colectta → o Placar ignora o instituto e segue com todos (seletor de períodos visível)', !$('#sel-pr').hidden && !$('#pr-cards .vazio'));

// 4) intervalo De/Até
$$('.f-limpar')[0].click();
teste('Limpar → estado padrão e sem chips', $$('.f-inst').every(s => s.value === '') && $$('.chips-ativos').every(c => c.children.length === 0));
muda($$('.f-de')[0], 'Dom1'); muda($$('.f-ate')[0], 'Dom2');
teste('Até 5–11 out → cartão principal usa 5–11 out', heroTxt().includes('· 5–11 out'), heroTxt());
c = ult('graf-intencao'); const faixa = c && c.layout.xaxis.range;
teste('De 1–4 out / Até 5–11 out → eixo x recortado em 2 períodos (' + JSON.stringify(faixa) + ')', faixa && Math.abs((faixa[1] - faixa[0]) - 2) < 1e-9, JSON.stringify(faixa));
teste('intervalo → tabelas só de 1–4 out e 5–11 out', $$('.tabela-periodo').filter(s => !s.hidden).map(s => s.dataset.periodo).join() === 'Dom1,Dom2');
const opts = [...$('#sel-pv').options].map(o => o.value).join();
teste('intervalo → seletor do placar só com 1–4 out e 5–11 out (' + opts + ')', opts === 'Dom1,Dom2');
c = ult('graf-placar-intencao');
teste('intervalo → placar "todos" recortado no eixo de datas (30/09 a 12/10)', c && c.layout.xaxis.range && c.layout.xaxis.range[0] === '2026-09-30' && c.layout.xaxis.range[1] === '2026-10-12', JSON.stringify(c && c.layout.xaxis.range));

// 5) correção De > Até
muda($$('.f-de')[0], 'Dom4');
teste('De depois de Até → Até acompanha (19–25 out)', $$('.f-ate').every(s => s.value === 'Dom4') && $$('.f-de').every(s => s.value === 'Dom4'));
muda($$('.f-ate')[0], 'Dom1');
teste('Até antes de De → De acompanha (1–4 out)', $$('.f-de').every(s => s.value === 'Dom1') && $$('.f-ate').every(s => s.value === 'Dom1'));

// cabeçalho no topo (no lugar do menu lateral)
teste('cabeçalho no topo: marca, 5 páginas e link do GitHub; sem menu lateral', !!$('header.topo .marca') && $$('header.topo .nav-link[data-page]').length === 5 && $$('header.topo a.nav-link[href]').length === 1 && !$('.rail'));
teste('fontes Oswald e EB Garamond embutidas no HTML (sem Google Fonts)', $$('style')[0].textContent.includes("font-family: 'Oswald'") && !$$('style')[0].textContent.includes('fonts.googleapis'));

// erro das pesquisas: tela histórica dos 2ºs turnos
teste('erro: tela histórica com 4 cartões e o gráfico de barras por eleição', $$('#historico .destaque').length === 4 && !!$('#historico #graf-historico') && $('#historico').textContent.includes('Virada inédita'));
teste('erro: o aviso cita a fonte de 2002 e diz que 1989 tem uma só pesquisa', $('#historico .nota').textContent.includes('Fernando Rodrigues') && $('#historico .nota').textContent.includes('1989 tem uma só pesquisa'));

// análises: info dos pesos e escolha de períodos
teste('análises: ícone "i" ao lado de "Peso de cada pesquisa" explicando as 3 opções', !!$('#page-analises .info-btn') && $$('#page-analises .info-pop b').length === 3);
const valoresDe = id => [...$('#' + id).options].map(o => o.value);
teste('mapa de calor: padrão Set → 19–25 out; início só antes do fim e fim só depois do início', $('#calor-ini').value === 'Set' && $('#calor-fim').value === 'Dom4' && !valoresDe('calor-ini').includes('Dom4') && !valoresDe('calor-fim').includes('Set') && !valoresDe('calor-fim').includes('Jan'), valoresDe('calor-ini').join());
teste('quem mais mudou: padrão Set → 19–25 out', $('#mud-ini').value === 'Set' && $('#mud-fim').value === 'Dom4');
const antes = w.chamadas.length;
muda($('#calor-ini'), 'Jun');
teste('mapa de calor: trocar o início redesenha com o par Jun|Dom4 e mantém a regra', w.chamadas.length === antes + 1 && $('#calor-ini').value === 'Jun' && !valoresDe('calor-ini').includes('Dom4'));
muda($('#mud-ini'), 'Dom2'); muda($('#mud-fim'), 'Dom3');
teste('quem mais mudou: subtítulo mostra a comparação escolhida', $('#mud-sub').textContent.startsWith('5–11 out → 12–18 out'), $('#mud-sub').textContent);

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
  $('.nav-link[data-page="' + p + '"]').click();
  teste('menu → ' + p, estadoPag() === p && $('.nav-link[data-page="' + p + '"]').classList.contains('active'), estadoPag());
}
$('[data-alvo="visao-rejeicao"]').click(); teste('pílula Rejeição', !$('#visao-rejeicao').hidden && $('#visao-intencao').hidden); $('[data-alvo="visao-intencao"]').click();

// ===== cartão principal e destaques =====
let h = $('#hero').textContent.replace(/\s+/g, ' ');
teste('cartão principal: Lula 49.2% × Flávio 50.8% e "Resultado oficial" 51.8% × 48.2% embaixo', h.includes('Lula 49.2%') && h.includes('Flávio 50.8%') && $('#hero .hero-oficial').textContent.includes('Resultado oficial') && h.includes('Lula 51.8%') && h.includes('Flávio 48.2%') && !h.includes('parcela de Lula'), h);
teste('cartão principal: setas de variação (Lula sobe, Flávio desce, em p.p.)', $('#hero .seta .sobe') && $('#hero .seta .desce') && $$('#hero .seta small').map(x => x.textContent).join() === '0.1 p.p.,0.1 p.p.', $$('#hero .seta small').map(x => x.textContent).join());
// alternar para votos totais
const selHero = $('#hero .hero-sel'); selHero.value = 'totais'; selHero.dispatchEvent(new w.Event('change'));
h = heroTxt();
teste('votos totais: Lula 46.1%, nulo 6.0%, Flávio 47.9%, 17 institutos e triângulo laranja', h.includes('Lula 46.1%') && h.includes('Nulo/Branco/NS 6.0%') && h.includes('Flávio 47.9%') && h.includes('média de 17 institutos') && !!$('#hero svg.hero-aviso'), h);
teste('votos totais: o triângulo tem balão próprio com o texto (2 de 19 institutos só com válidos)', $('#hero .aviso-info .info-pop').textContent.includes('2 de 19 institutos divulgaram só votos válidos') && $('#hero svg.hero-aviso').getAttribute('aria-label') === $('#hero .aviso-info .info-pop').textContent, $('#hero .aviso-info .info-pop').textContent);
teste('seletor Válidos/Totais usa o estilo de caixa de seleção (.select)', $('#hero .hero-sel').classList.contains('select'));
teste('votos totais: barra com 3 partes (Lula, cinza, Flávio) e sem marcador oficial', $$('#hero .hero-bar i').length === 3 && !$('#hero .marca'));
muda($$('.f-inst')[0], 'Colectta'); 
teste('instituto sem nulo (Colectta): triângulo nos dois modos e barra de 2 partes', !!$('#hero svg.hero-aviso') && $$('#hero .hero-bar i').length === 2, heroTxt());
const selH2 = $('#hero .hero-sel'); selH2.value = 'validos'; selH2.dispatchEvent(new w.Event('change'));
teste('instituto sem nulo, em válidos: triângulo continua e valores iguais', !!$('#hero svg.hero-aviso') && heroTxt().includes('Lula 50.3%'), heroTxt());
$$('.f-limpar')[0].click();
teste('cartão principal: marcador do resultado oficial em 51.79%', $('#hero .marca').style.left === '51.79%', $('#hero .marca').style.left);
teste('destaques (todos): 3 cartões (Placar, Rejeição, Extremos), numerados de 1 a 3', $$('#destaques .destaque').length === 3 && $$('#destaques .destaque .num').map(n => n.textContent).join() === '1,2,3' && !$('#destaques').textContent.includes('Votos válidos') && !$('#destaques').textContent.includes('Variação'), $$('#destaques .destaque').length);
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
teste('simulador (todos/simples, 19–25 out): Lula 46.5%, Flávio 48.1%, erro -2.6, 19 institutos', r.includes('46.5%') && r.includes('48.1%') && r.includes('-2.6 p.p.') && r.includes('19'), r);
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
teste('exportar CSV (sem filtro): cabeçalho + 204 pesquisas', linhasCsv[0] === 'data,instituto,lula,flavio,nulo,rej_lula,rej_flavio,margem_erro' && linhasCsv.length === 205, linhasCsv.length);
muda($$('.f-inst')[0], 'Genial/Quaest'); w.__csv = ''; $('#btn-exportar').click();
linhasCsv = w.__csv.trim().split('\n');
const nQ = $$('#page-tabela tbody tr[data-inst]').filter(t => !t.hidden).length;
teste('exportar CSV (Quaest): só as linhas visíveis (' + (linhasCsv.length - 1) + ')', linhasCsv.length - 1 === nQ && linhasCsv.slice(1).every(l => l.includes('Genial/Quaest')), linhasCsv.length);
$$('.f-limpar')[0].click();

// 8) todas as variantes abrem sem erro e mostram cartões
const F = JSON.parse(d.getElementById('dados-filtros').textContent);
let falhas = [];
for (const nome of ['', ...F.institutos]) { $$('.f-limpar')[0].click(); muda($$('.f-inst')[0], nome); if (!$('#hero .hero-bar') || $$('#destaques .destaque').length < 3) falhas.push(nome); }
teste('as ' + (F.institutos.length + 1) + ' variantes (todos + cada instituto) renderizam o cartão principal e os destaques', falhas.length === 0, falhas.join());
// gráfico de intenção e resultado oficial seguem o seletor Válidos/Totais do cartão principal
muda($$('.f-limpar')[0], ''); $$('.f-limpar')[0].click();
teste('válidos (padrão): resultado oficial 51.8% × 48.2%, sem a legenda de nulos e sem aviso no gráfico', $('#hero .hero-oficial').textContent.includes('Lula 51.8%') && $('#leg-nulo').hidden && !$('#aviso-intencao svg') && $('#sub-intencao').textContent.includes('só votos válidos'), $('#hero .hero-oficial').textContent);
const antesGraf = w.chamadas.length;
const selTot = $('#hero .hero-sel'); selTot.value = 'totais'; selTot.dispatchEvent(new w.Event('change'));
let ci = w.chamadas.filter(x => x.id === 'graf-intencao').pop();
teste('totais: o gráfico de intenção é redesenhado (Lula, Flávio e nulos) e a legenda de nulos aparece', w.chamadas.length > antesGraf && ci && ci.n === 3 && !$('#leg-nulo').hidden && $('#sub-intencao').textContent.includes('votos totais'), JSON.stringify(ci && ci.n));
teste('totais: resultado oficial em votos totais (Lula 50.1%, Nulo/Branco 3.2%, Flávio 46.7%)', ['Lula 50.1%', 'Nulo/Branco 3.2%', 'Flávio 46.7%'].every(t => $('#hero .hero-oficial').textContent.includes(t)), $('#hero .hero-oficial').textContent);
teste('totais: triângulo laranja acima do gráfico lista os períodos com menos institutos', $('#aviso-intencao svg.hero-aviso') && $('#aviso-intencao .info-pop').textContent.includes('19–25 out (17 de 19)') && $('#aviso-intencao .info-pop').textContent.includes('12–18 out (14 de 15)'), $('#aviso-intencao .info-pop') && $('#aviso-intencao .info-pop').textContent);
muda($$('.f-inst')[0], 'Colectta');
ci = w.chamadas.filter(x => x.id === 'graf-intencao').pop();
teste('totais + instituto que só divulga válidos: mostra os válidos e avisa', $('#aviso-intencao .info-pop').textContent.includes('só divulgou votos válidos') && ci && ci.n === 4, $('#aviso-intencao .info-pop') && $('#aviso-intencao .info-pop').textContent);
selTot.value = 'validos'; selTot.dispatchEvent(new w.Event('change'));
teste('volta para válidos: some o aviso e a legenda de nulos', !$('#aviso-intencao svg') && $('#leg-nulo').hidden);
$$('.f-limpar')[0].click();

process.exit(res.every(Boolean) ? 0 : 1);
