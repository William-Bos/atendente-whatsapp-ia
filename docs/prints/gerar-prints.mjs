// Gera os prints do README dirigindo o fluxo real no navegador.
// Uso: node docs/prints/gerar-prints.mjs [http://localhost:5173]
// Backend e frontend rodando, com o modelo da clínica e os exemplos gerados antes:
//   cd backend && uv run python -m app.popular_demo --modelo clinica
import { createRequire } from 'node:module'
import { dirname } from 'node:path'
import { fileURLToPath } from 'node:url'

// require aceita NODE_PATH, útil quando o Playwright está instalado globalmente
const { chromium } = createRequire(import.meta.url)('playwright')

const BASE = process.argv[2] ?? 'http://localhost:5173'
const PASTA = dirname(fileURLToPath(import.meta.url))
const DOMINIO = 'sorrisopleno.com.br'
const espera = (ms) => new Promise((r) => setTimeout(r, ms))

const browser = await chromium.launch()
const contexto = await browser.newContext({
  viewport: { width: 1440, height: 900 },
  deviceScaleFactor: 2,
  locale: 'pt-BR',
  timezoneId: 'America/Sao_Paulo',
})
const page = await contexto.newPage()
const print = (nome, opcoes = {}) => page.screenshot({ path: `${PASTA}/${nome}.png`, ...opcoes })

async function entrar(usuario) {
  await page.goto(BASE)
  await page.evaluate(() => localStorage.clear())
  await page.goto(BASE)
  await page.getByLabel('E-mail').fill(`${usuario}@${DOMINIO}`)
  await page.getByLabel('Senha').fill('painel123')
  if (usuario === 'fernanda') await print('00-login')
  await page.getByRole('button', { name: 'Entrar' }).click()
  await page.getByText('Filas agora').waitFor()
  await espera(800)
}

// Recepcionista: começa o dia, vê as conversas dela e a fila
await entrar('fernanda')
await print('01-inicio')

await page.goto(`${BASE}/atendimento?caixa=minhas`)
await espera(1000)
await page.locator('a[href^="/atendimento/"]').first().click()
await espera(1000)
await page.getByRole('button', { name: /Resumir/ }).click()
await espera(800)
await print('02-conversa')

await page.getByRole('button', { name: /Sugerir resposta/ }).click()
await espera(1000)
await print('03-copiloto')

await page.getByRole('button', { name: /Transferir/ }).first().click()
await page.getByRole('dialog').getByRole('button', { name: /Orçamentos/ }).click()
await page.getByRole('button', { name: /Usar o resumo/ }).click()
await espera(800)
await print('04-transferir')
await page.keyboard.press('Escape')

// Paciente marca a avaliação sozinho pelo WhatsApp (celular ao lado do painel)
await page.goto(`${BASE}/agenda`)
await espera(800)
await page.getByRole('button', { name: 'Testar no celular' }).click()
await page.getByRole('button', { name: 'Pedro', exact: true }).click()
await espera(400)
for (const texto of ['oi', 'Quero marcar uma avaliação']) {
  await page.getByLabel('Mensagem do cliente').fill(texto)
  await page.getByLabel('Enviar').click()
  await espera(900)
}
await page.getByRole('button', { name: 'Ver opções' }).last().click()
await espera(300)
await page.locator('ul li button').filter({ hasText: / às / }).nth(2).click()
await espera(1200)
await print('05-agenda-pelo-whatsapp')
await page.getByRole('button', { name: 'Fechar o celular' }).click()

// Gestora: equipe, agenda, treinamento e desempenho da IA
await entrar('helena')
await page.goto(`${BASE}/equipe`)
await espera(1000)
await print('06-equipe-filas')

await page.goto(`${BASE}/agenda`)
await espera(1000)
await print('07-agenda')

await page.goto(`${BASE}/conhecimento?aba=desempenho`)
await espera(1200)
await print('08-desempenho-ia', { fullPage: true })

await page.goto(`${BASE}/conhecimento?aba=orientacoes`)
await espera(800)
await page.getByRole('button', { name: '+ Nova orientação' }).click()
await page.getByLabel('Título').fill('Gestante vai para a recepção')
await page.getByLabel('O que a IA deve fazer').fill('Se a paciente disser que está grávida, não responda sobre procedimentos: passe para a recepção marcar com a dentista.')
await page.getByLabel('Palavras que disparam').fill('grávida, gestante, gravidez')
await page.getByLabel('Fila').selectOption({ label: 'Recepção' })
await espera(300)
await print('09-nova-orientacao')
await page.getByRole('button', { name: 'Salvar' }).click()
await espera(800)
await print('10-orientacoes', { fullPage: true })

await page.goto(`${BASE}/conhecimento?aba=testar`)
await espera(600)
await page.getByText('Incluir orientações em rascunho').click()
await page.getByLabel('Pergunta de teste').fill('Estou grávida, posso fazer clareamento?')
await page.getByRole('button', { name: 'Perguntar' }).click()
await espera(1000)
await print('11-testar-rascunho')

await page.goto(`${BASE}/conhecimento?aba=pendencias`)
await espera(800)
await print('12-sugestoes')

// Apaga a orientação de exemplo para a base voltar como estava
const token = await page.evaluate(() => localStorage.getItem('painel-token'))
const auth = { Authorization: `Bearer ${token}` }
const orientacoes = await (await fetch(`${BASE}/api/orientacoes`, { headers: auth })).json()
for (const o of orientacoes.filter((o) => o.titulo === 'Gestante vai para a recepção')) {
  await fetch(`${BASE}/api/orientacoes/${o.id}`, { method: 'DELETE', headers: auth })
}

await browser.close()
console.log('Prints gerados em', PASTA)
