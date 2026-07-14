import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// 前后端分离开发：Vite 跑在 5273，后端 API 跑在 5290。
// 通过代理把 /api 与 /login 转发到后端，浏览器全程同源（localhost:5273），
// 无需处理 CORS，Session Cookie 也能正常下发。
export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5273,
    host: '0.0.0.0',
    strictPort: true,
    proxy: {
      // 仅代理 API；前端页面（含 /login 登录页）由 Vite 自身以 SPA 模式托管
      '/api': {
        target: 'http://localhost:5290',
        changeOrigin: true
      }
    }
  },
  build: {
    outDir: 'dist',
    chunkSizeWarningLimit: 1500
  },
  optimizeDeps: {
    // 只扫描前端入口，避免把 public/report 里的静态幻灯片页面当作依赖入口处理
    entries: ['index.html']
  }
})
