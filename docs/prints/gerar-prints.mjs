// Gera os prints do README dirigindo o fluxo real no navegador.
// Uso: node docs/prints/gerar-prints.mjs [http://localhost:5173]
// (backend e frontend rodando). Começa aplicando o modelo de móveis com conversas de exemplo.
import { createRequire } from 'node:module'
import { dirname } from 'node:path'
import { fileURLToPath } from 'node:url'

// require aceita NODE_PATH, útil quando o Playwright está instalado globalmente
const { chromium } = createRequire(import.meta.url)('playwright')

const BASE = process.argv[2] ?? 'http://localhost:5173'
const PASTA = dirname(fileURLToPath(import.meta.url))
const espera = (ms) => new Promise((r) => setTimeout(r, ms))

const browser = await chromium.launch()
const contexto = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2, locale: 'pt-BR' })
const page = await contexto.newPage()

const aplicar = (codigo) => fetch(`${BASE}/api/negocio/modelos/${codigo}/aplicar?exemplos=true`, { method: 'POST' })
await aplicar('moveis')

async function cliente(nome) {
  await page.getByRole('button', { name: new RegExp(nome) }).click()
  await espera(300)
}
async function diz(texto) {
  await page.getByLabel('Mensagem do cliente').fill(texto)
  await page.getByRole('button', { name: 'Enviar' }).click()
  await espera(900)
}

// Início, como o visitante vê na primeira vez (com o guia de 1 minuto)
await page.goto(`${BASE}/inicio`)
await espera(1500)
await page.screenshot({ path: `${PASTA}/00-inicio.png` })

await page.goto(`${BASE}/simulador`)
await espera(800)

await cliente('Rafael Lima')
await diz('Quanto custa uma cozinha planejada?')
await diz('Quero falar com um consultor')

await cliente('Juliana Prado')
await diz('Me chamo Juliana, quero um closet')
await diz('Vocês fazem painel ripado?')
await diz('Vocês vendem colchão?')
await diz('E sofá retrátil?')
await page.screenshot({ path: `${PASTA}/02-ia-transfere.png` })

await cliente('Mariana Costa')
await diz('oi')
await page.getByRole('button', { name: 'Ver opções' }).last().click()
await espera(300)
await page.getByRole('button', { name: 'Cozinha' }).click()
await espera(900)
await diz('Qual o prazo de entrega?')
await diz('Dá pra parcelar no cartão?')
await page.screenshot({ path: `${PASTA}/01-simulador.png` })

// Painel de atendimento
await page.goto(`${BASE}/atendimento`)
await page.evaluate(() => localStorage.setItem('atendente', 'Ana'))
await page.reload()
await espera(1000)
await page.getByRole('button', { name: /Atender próximo/ }).click()
await espera(1000)
await page.getByRole('button', { name: '👍 Certa' }).first().click()
await espera(600)
await page.getByLabel('Resposta do atendente').fill('Rafael, a cozinha depende do tamanho. Posso agendar uma medição gratuita?')
await page.getByRole('button', { name: 'Enviar', exact: true }).click()
await espera(800)
await fetch(`${BASE}/api/simulador/mensagens`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ telefone: '5511987650002', texto: 'Pode ser! Sábado de manhã dá?' }),
})
await espera(1200)
await page.screenshot({ path: `${PASTA}/03-atendimento.png` })

await page.goto(`${BASE}/leads`)
await espera(1200)
await page.screenshot({ path: `${PASTA}/04-leads-metricas.png` })

await page.goto(`${BASE}/conhecimento?aba=testar`)
await espera(800)
await page.getByRole('button', { name: 'O que é a base de conhecimento' }).click()
await page.getByLabel('Pergunta de teste').fill('Vocês fazem porta de correr de vidro no closet?')
await page.getByRole('button', { name: 'Perguntar' }).click()
await espera(1000)
await page.getByText('De onde a IA tirou a resposta').click()
await espera(400)
await page.screenshot({ path: `${PASTA}/05-base-conhecimento.png` })

await page.goto(`${BASE}/conhecimento?aba=memoria`)
await espera(800)
await page.screenshot({ path: `${PASTA}/06-memoria.png` })

await page.goto(`${BASE}/conhecimento?aba=pendencias`)
await espera(800)
await page.screenshot({ path: `${PASTA}/07-pendencias.png` })

// Testar como cliente: o celular ao lado do painel, na conversa que a Ana assumiu
const rafael = await (await fetch(`${BASE}/api/simulador/conversas/5511987650002`)).json()
await page.goto(`${BASE}/atendimento/${rafael.id}`)
await espera(1000)
await page.getByRole('button', { name: 'Testar como cliente' }).click()
await page.getByRole('button', { name: 'Rafael', exact: true }).click()
await espera(1200)
await page.screenshot({ path: `${PASTA}/10-testar-como-cliente.png` })
await page.getByRole('button', { name: 'Fechar', exact: true }).click()

// Um sistema, qualquer negócio: tela de configurações e o mesmo atendimento como clínica
await page.goto(`${BASE}/configuracoes`)
await espera(1200)
await page.screenshot({ path: `${PASTA}/08-configuracoes.png` })

await aplicar('clinica')
await page.goto(`${BASE}/simulador`)
await espera(1200)
await cliente('Juliana Prado')
await diz('oi')
await diz('Me chamo Juliana, quero colocar aparelho')
await diz('Quanto tempo dura o tratamento com aparelho?')
await espera(600)
await page.screenshot({ path: `${PASTA}/09-clinica.png` })
await aplicar('moveis')

await browser.close()
console.log('Prints gerados em', PASTA)
