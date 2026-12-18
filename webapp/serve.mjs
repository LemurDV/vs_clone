// Мини-сервер стенда «Выживача». Отдаёт файлы webapp и маппит прод-пути сцены:
// scene.js грузит ассеты как /game/vs/assets/* (так же их ждёт бот-репо), а
// Phaser лежит в libs/. Запуск: npm run stand → http://127.0.0.1:5175/?dev=1
import { createServer } from 'node:http'
import { readFile } from 'node:fs/promises'
import { extname, join, normalize } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = normalize(fileURLToPath(new URL('.', import.meta.url)))
const port = Number(process.env.PORT) || 5175

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.json': 'application/json',
}

// Прод-пути сцены маппим на webapp, остальное — файлы webapp как есть
// (страница стенда лежит в корне, её относительные импорты идут как /scene.js и т.п.)
function resolve(url) {
  const path = decodeURIComponent(new URL(url, 'http://x').pathname)
  if (path === '/' || path === '/index.html') return join(root, 'index.html')
  if (path.startsWith('/game/vs/')) return join(root, path.slice('/game/vs/'.length))
  return join(root, path)
}

createServer(async (req, res) => {
  try {
    const file = resolve(req.url)
    if (!file || !normalize(file).startsWith(root)) {
      res.writeHead(404)
      res.end('not found')
      return
    }
    const data = await readFile(file)
    res.writeHead(200, { 'Content-Type': MIME[extname(file).toLowerCase()] || 'application/octet-stream' })
    res.end(data)
  } catch {
    res.writeHead(404)
    res.end('not found')
  }
}).listen(port, '127.0.0.1', () => {
  console.log(`Стенд «Выживача»: http://127.0.0.1:${port}/?dev=1`)
})
