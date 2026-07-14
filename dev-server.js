/**
 * 一键启动开发环境（前后端分离）
 *  - 后端 Flask API   -> backend/app.py  (venv python)   端口 5290
 *  - 前端 Vue + Vite  -> frontend (npm run dev)          端口 5273
 *
 * 浏览器访问 http://localhost:5273 即可，Vite 代理会把 /api 转发到后端 5290。
 * 按 Ctrl+C 同时关闭前后端。
 */
const { spawn } = require('child_process')
const path = require('path')
const fs = require('fs')

const root = __dirname
const isWin = process.platform === 'win32'

const venvPython = isWin
  ? path.join(root, '.venv', 'Scripts', 'python.exe')
  : path.join(root, '.venv', 'bin', 'python')
const fallbackPython = 'python3'
const backendDir = path.join(root, 'backend')
const frontendDir = path.join(root, 'frontend')

const BACKEND_PORT = process.env.PORT || '5290'
const FRONTEND_PORT = process.env.FRONTEND_PORT || '5273'

const children = []

const pidFile = path.join(root, 'dev-server.pid')
try { fs.writeFileSync(pidFile, String(process.pid)) } catch (e) {}

function log(name, chunk) {
  const text = chunk.toString().replace(/\n$/, '')
  if (!text) return
  text.split('\n').forEach((l) => console.log(`\x1b[36m[${name}]\x1b[0m ${l}`))
}

function pickPython() {
  if (fs.existsSync(venvPython)) return venvPython
  return fallbackPython
}

function startBackend() {
  const py = pickPython()
  console.log(`\x1b[36m[dev]\x1b[0m 启动后端: ${py} (端口 ${BACKEND_PORT})`)
  const p = spawn(py, ['app.py'], {
    cwd: backendDir,
    env: { ...process.env, PORT: BACKEND_PORT },
    windowsHide: true
  })
  p.stdout.on('data', (c) => log('backend', c))
  p.stderr.on('data', (c) => log('backend', c))
  p.on('exit', (code) => { if (code) console.log(`\x1b[31m[backend] 进程退出，code=${code}\x1b[0m`) })
  children.push(p)
}

function startFrontend() {
  if (!fs.existsSync(path.join(frontendDir, 'node_modules'))) {
    console.log('\x1b[36m[dev]\x1b[0m 首次运行，安装前端依赖 (npm install)...')
    const install = spawn(isWin ? 'npm.cmd' : 'npm', ['install'], {
      cwd: frontendDir,
      shell: true,
      stdio: 'inherit',
      windowsHide: true
    })
    install.on('exit', (code) => {
      if (code !== 0) {
        console.error('\x1b[31m[dev] npm install 失败，请检查网络或手动执行。\x1b[0m')
        process.exit(1)
      }
      launchFrontend()
    })
  } else {
    launchFrontend()
  }
}

function launchFrontend() {
  console.log(`\x1b[36m[dev]\x1b[0m 启动前端: npm run dev (端口 ${FRONTEND_PORT})`)
  const p = spawn(isWin ? 'npm.cmd' : 'npm', ['run', 'dev'], {
    cwd: frontendDir,
    shell: true,
    env: { ...process.env, PORT: FRONTEND_PORT },
    windowsHide: true
  })
  p.stdout.on('data', (c) => log('frontend', c))
  p.stderr.on('data', (c) => log('frontend', c))
  children.push(p)
}

function shutdown() {
  console.log('\n\x1b[36m[dev]\x1b[0m 正在关闭前后端服务...')
  children.forEach((p) => { try { p.kill('SIGTERM') } catch (e) { /* ignore */ } })
  try { fs.unlinkSync(pidFile) } catch (e) { /* ignore */ }
  setTimeout(() => process.exit(0), 600)
}

process.on('SIGINT', shutdown)
process.on('SIGTERM', shutdown)

console.log('='.repeat(60))
console.log('  开发环境启动中')
console.log('  前端: http://localhost:' + FRONTEND_PORT)
console.log('  后端: http://localhost:' + BACKEND_PORT)
console.log('  按 Ctrl+C 停止全部服务')
console.log('='.repeat(60))

startBackend()
startFrontend()
