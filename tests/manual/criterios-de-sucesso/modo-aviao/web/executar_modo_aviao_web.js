#!/usr/bin/env node
/**
 * Critério de Sucesso 2 (modo avião) — versão ENXUTA, executada pela WEB.
 *
 * Roda o app web (Expo, porta 3000) num Chromium headless e simula o modo avião com
 * `context.setOffline(true)`, que corta toda a rede do navegador: o app recebe falha de rede
 * SEM resposta, o mesmo sinal que ele recebe no celular em modo avião.
 *
 * ATENÇÃO: isto NÃO é um teste no aparelho. Prova a lógica e a tela na web; o texto e o
 * comportamento no celular real seguem pendentes (ver ../ROTEIRO-MODO-AVIAO.md).
 *
 * Pré-requisitos: stack do teste de estresse no ar (API 8160), `preparar_massa.py` rodado,
 * app web em http://localhost:3000 apontando para a API 8160.
 *
 * Variáveis: PLAYWRIGHT_CORE (caminho do playwright-core), CHROME (executável do Chromium),
 * WEB_URL, DB_CONTAINER.
 */
const { execFileSync } = require('child_process');
const fs = require('fs');
const path = require('path');
const { chromium } = require(process.env.PLAYWRIGHT_CORE || 'playwright-core');

const WEB = process.env.WEB_URL || 'http://localhost:3000';
const API_PORTA = ':8160';
const DB = process.env.DB_CONTAINER || 'atu-criterios-db-1';
const CHROME = process.env.CHROME || `${process.env.HOME}/.cache/ms-playwright/chromium-1243/chrome-linux64/chrome`;
const SENHA = 'Estresse@123';
const SAIDA = path.join(path.dirname(path.resolve(process.argv[1])), '..', 'evidencias-web');
fs.mkdirSync(SAIDA, { recursive: true });

const resultados = [];
const sql = (q) => execFileSync('docker', ['exec', DB, 'psql', '-U', 'postgres', 'gouce', '-At', '-c', q], { encoding: 'utf8' }).trim();
const presenca = () => Object.fromEntries(sql("select id, presenca_status from agendamento where data=current_date and status='ATIVO' order by id").split('\n').filter(Boolean).map((l) => l.split('|')));
const corpo = async (p) => (await p.innerText('body')).replace(/\n+/g, ' | ');
const espera = (ms) => new Promise((r) => setTimeout(r, ms));

// O LogBox do modo dev (aviso "ROUTE_NAMES_CHANGED", só de desenvolvimento) cobre a barra de abas
// com o elemento #error-toast e intercepta o clique. Em produção ele não existe.
async function irParaAba(p, nome) {
  await p.evaluate(() => { const t = document.getElementById('error-toast'); if (t) t.style.display = 'none'; });
  await p.getByText(nome, { exact: true }).last().click();
}

async function caso(id, titulo, pagina, fn) {
  const checks = [];
  const confere = (descricao, esperado, obtido, ok) => {
    checks.push({ descricao, esperado, obtido, ok: !!ok });
    console.log(`   ${ok ? '✅' : '❌'} ${descricao} | esperado: ${esperado} | obtido: ${obtido}`);
  };
  console.log(`\n== ${id} ${titulo}`);
  let erro = null;
  try { await fn(confere); } catch (e) { erro = e.message.split('\n')[0].slice(0, 220); console.log('   💥 ' + erro); }
  const passou = !erro && checks.length > 0 && checks.every((c) => c.ok);
  const arquivo = `${id}${passou ? '' : '-FALHA'}.png`;
  await pagina().screenshot({ path: path.join(SAIDA, arquivo) });
  resultados.push({ id, titulo, status: passou ? 'PASSOU' : 'FALHOU', verificacoes: checks, erro, print: `evidencias-web/${arquivo}` });
  console.log(`   => ${passou ? 'PASSOU' : 'FALHOU'}  (print: ${arquivo})`);
}

async function entrar(ctx, email, perfil) {
  const p = await ctx.newPage();
  p.falhasApi = 0;
  p.on('requestfailed', (r) => { if (r.url().includes(API_PORTA)) p.falhasApi += 1; });
  await p.goto(`${WEB}/login`, { waitUntil: 'networkidle', timeout: 120000 });
  await p.fill('input[type=email]', email);
  await p.fill('input[type=password]', SENHA);
  await p.getByText('Entrar', { exact: true }).last().click();
  await p.waitForURL(/selecao-perfil/, { timeout: 30000 });
  await espera(1500);
  await p.getByText(perfil, { exact: true }).click();
  await p.waitForURL(/\/home/, { timeout: 30000 });
  await espera(4000);
  return p;
}

(async () => {
  const browser = await chromium.launch({ executablePath: CHROME, headless: true });
  const novoContexto = () => browser.newContext({ viewport: { width: 420, height: 860 } });

  // ------------------------------------------------------------------ HU-019 (aluno)
  {
    const ctx = await novoContexto();
    let p;
    await caso('CS2-HU019-01', 'Aluno sincroniza online (alocação + detalhes)', () => p, async (ok) => {
      p = await entrar(ctx, 'estresse01@estresse.gouce.app', 'Sou aluno');
      const t = await corpo(p);
      ok('tela inicial mostra a alocação', 'Alocação confirmada + STR1A23', t.includes('Alocação confirmada') && t.includes('STR1A23') ? 'ok' : t.slice(0, 160), t.includes('Alocação confirmada') && t.includes('STR1A23'));
      await p.getByText('Ver detalhes').first().click();
      await espera(4000);
      const d = await corpo(p);
      ok('detalhes abrem sem aviso offline', 'sem "Visualização Offline"', d.includes('Visualização Offline') ? 'aviso presente' : 'sem aviso', !d.includes('Visualização Offline'));
      ok('detalhes trazem ônibus/motorista', 'STR1A23', d.includes('STR1A23') ? 'ok' : 'ausente', d.includes('STR1A23'));
    });

    await caso('CS2-HU019-02', 'Consulta em modo avião (cache)', () => p, async (ok) => {
      await p.goBack(); await espera(2500);
      await ctx.setOffline(true);
      const antes = p.falhasApi;
      await irParaAba(p, 'Agenda'); await espera(2500);
      await irParaAba(p, 'Início'); await espera(5000);
      const t = await corpo(p);
      ok('o app tentou a rede e ela falhou', '>= 1 requisição sem resposta', `${p.falhasApi - antes} falhas`, p.falhasApi - antes >= 1);
      ok('tela inicial mantém a alocação a partir do cache', 'Alocação confirmada + STR1A23', t.includes('Alocação confirmada') && t.includes('STR1A23') ? 'ok' : t.slice(0, 200), t.includes('Alocação confirmada') && t.includes('STR1A23'));
      await p.getByText('Ver detalhes').first().click();
      await espera(4000);
      const d = await corpo(p);
      ok('detalhes mostram o aviso offline', '"Visualização Offline (Dados salvos no dispositivo)"', d.includes('Visualização Offline') ? 'aviso presente' : d.slice(0, 200), d.includes('Visualização Offline'));
      ok('detalhes mantêm ônibus/motorista do cache', 'STR1A23', d.includes('STR1A23') ? 'ok' : 'ausente', d.includes('STR1A23'));
    });

    await caso('CS2-HU019-03', 'Volta da conexão (aviso offline some)', () => p, async (ok) => {
      await ctx.setOffline(false);
      await p.goBack(); await espera(2500);
      await irParaAba(p, 'Agenda'); await espera(2500);
      await irParaAba(p, 'Início'); await espera(4000);
      await p.getByText('Ver detalhes').first().click(); await espera(4000);
      const d = await corpo(p);
      ok('aviso offline desaparece', 'sem "Visualização Offline"', d.includes('Visualização Offline') ? 'aviso presente' : 'sem aviso', !d.includes('Visualização Offline'));
      ok('dados voltam do servidor', 'STR1A23', d.includes('STR1A23') ? 'ok' : 'ausente', d.includes('STR1A23'));
    });
    await ctx.close();
  }

  // ------------------------------------------------------------------ HU-021 (representante)
  sql("update agendamento set presenca_status='PENDENTE', presenca_registrada_em=null, presenca_registrada_por=null where data=current_date");
  {
    const ctx = await novoContexto();
    let p;
    const num = async (id) => ((await p.getByTestId(id).innerText()) || '').replace(/\D/g, '');
    const contador = async () => `Presentes ${await num('contador-presentes')} / Faltas ${await num('contador-faltas')}`;

    await caso('CS2-HU021-01', 'Chamada online (Aa presente)', () => p, async (ok) => {
      p = await entrar(ctx, 'estresse60@estresse.gouce.app', 'Sou representante');
      const t = await corpo(p);
      ok('lista de hoje com 3 alunos pendentes', 'Pendentes: 3', t.match(/Pendentes: \d+/)?.[0], t.includes('Pendentes: 3'));
      await p.getByTestId('botao-presenca-presente-61').click(); await espera(3000);
      ok('contador após marcar Aa', 'Presentes 1 / Faltas 0', await contador(), (await contador()) === 'Presentes 1 / Faltas 0');
      const db = presenca();
      ok('banco: Aa (61) PRESENTE', 'PRESENTE', db[61], db[61] === 'PRESENTE');
      ok('sem banner de sincronização pendente', 'ausente', (await p.getByTestId('banner-sincronizacao-pendente').count()) ? 'presente' : 'ausente', (await p.getByTestId('banner-sincronizacao-pendente').count()) === 0);
    });

    await caso('CS2-HU021-02', 'Chamada em modo avião (Ab presente, Ac falta)', () => p, async (ok) => {
      await ctx.setOffline(true);
      await p.getByTestId('botao-presenca-presente-62').click(); await espera(1500);
      await p.getByTestId('botao-presenca-falta-63').click(); await espera(3000);
      ok('app não travou e o banner aparece', '"Sem conexão - sincronização pendente"', (await p.getByTestId('banner-sincronizacao-pendente').count()) ? (await p.getByTestId('banner-sincronizacao-pendente').innerText()) : 'sem banner', (await p.getByTestId('banner-sincronizacao-pendente').count()) === 1);
      ok('contador local reflete as marcações', 'Presentes 2 / Faltas 1', await contador(), (await contador()) === 'Presentes 2 / Faltas 1');
      const db = presenca();
      ok('banco: Ab (62) e Ac (63) ainda PENDENTE (nada chegou ao servidor)', 'PENDENTE / PENDENTE', `${db[62]} / ${db[63]}`, db[62] === 'PENDENTE' && db[63] === 'PENDENTE');
    });

    await caso('CS2-HU021-03', 'Fila sobrevive à navegação', () => p, async (ok) => {
      await irParaAba(p, 'Rota de Hoje'); await espera(2500);
      await irParaAba(p, 'Chamada'); await espera(3500);
      ok('banner continua', 'presente', (await p.getByTestId('banner-sincronizacao-pendente').count()) ? 'presente' : 'ausente', (await p.getByTestId('banner-sincronizacao-pendente').count()) === 1);
      ok('marcações continuam', 'Presentes 2 / Faltas 1', await contador(), (await contador()) === 'Presentes 2 / Faltas 1');
    });

    await caso('CS2-HU021-04', 'Sincroniza ao voltar a conexão', () => p, async (ok) => {
      await ctx.setOffline(false);
      let sumiu = false;
      for (let i = 0; i < 20 && !sumiu; i++) { await espera(1500); sumiu = (await p.getByTestId('banner-sincronizacao-pendente').count()) === 0; }
      ok('banner some sozinho', 'ausente', sumiu ? 'ausente' : 'ainda presente', sumiu);
      await espera(1500);
      const db = presenca();
      ok('banco: Ab (62) PRESENTE e Ac (63) FALTA', 'PRESENTE / FALTA', `${db[62]} / ${db[63]}`, db[62] === 'PRESENTE' && db[63] === 'FALTA');
      const reg = sql("select count(*) from agendamento where data=current_date and presenca_registrada_por is not null and presenca_status<>'PENDENTE'");
      ok('banco: quem registrou e a hora ficaram gravados (3 marcações)', '3', reg, reg === '3');
    });
    await ctx.close();
  }

  await browser.close();
  const passou = resultados.filter((r) => r.status === 'PASSOU').length;
  const saida = {
    executado_em: new Date().toISOString(),
    como: 'WEB (Chromium headless via Playwright); modo avião simulado com context.setOffline(true). NÃO foi executado no celular.',
    app: 'branch temporária tmp/ui-modo-aviao = develop + SDK 58 + front da HU-021 (PR #554)',
    api: `http://localhost${API_PORTA} (develop bcfe8e4f3)`,
    resumo: { casos: resultados.length, passou, falhou: resultados.length - passou },
    nao_executados_nesta_versao_enxuta: ['CS2-HU019-04 (sem cache e sem rede)', 'reabrir o app de vez em modo avião (exige build nativo)'],
    casos: resultados,
  };
  fs.writeFileSync(path.join(SAIDA, 'resultado-modo-aviao-web.json'), JSON.stringify(saida, null, 2));
  console.log(`\n== ${passou}/${resultados.length} casos passaram | ${path.join(SAIDA, 'resultado-modo-aviao-web.json')}`);
  process.exit(passou === resultados.length ? 0 : 2);
})().catch((e) => { console.error('ERRO GERAL', e.message); process.exit(1); });
