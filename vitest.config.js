import { defineConfig } from 'vitest/config'

// Тесты лежат рядом с игрой и импортируют её относительными путями —
// алиасы не нужны (в бот-репо пути были /game/vs/..., тут они не нужны).
export default defineConfig({
  test: {
    environment: 'happy-dom',
    include: ['tests/**/*.test.js'],
  },
})
