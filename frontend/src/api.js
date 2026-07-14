// 统一请求封装。开发模式下浏览器访问 localhost:5273，/api 经 Vite 代理转发到后端 5290，
// 全程同源，Session Cookie 自动携带（credentials: 'same-origin'）。

export async function request(path, options = {}) {
  const opts = {
    credentials: 'same-origin',
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {})
    }
  }
  return fetch(path, opts)
}

// 返回解析后的 JSON；401 自动跳登录页；业务错误抛出 message。
async function apiJSON(path, options = {}) {
  const res = await request(path, options)
  if (res.status === 401) {
    // 会话失效，跳回登录
    if (window.location.pathname !== '/login') window.location.href = '/login'
    throw new Error('unauthorized')
  }
  let data = {}
  try { data = await res.json() } catch (e) { /* 空 body */ }
  if (!res.ok) {
    throw new Error(data.error || `请求失败 (${res.status})`)
  }
  return data
}

export const api = {
  get: (path) => apiJSON(path),
  post: (path, body) => apiJSON(path, { method: 'POST', body: body ? JSON.stringify(body) : undefined }),
  put: (path, body) => apiJSON(path, { method: 'PUT', body: JSON.stringify(body) }),
  del: (path) => apiJSON(path, { method: 'DELETE' }),
  patch: (path, body) => apiJSON(path, { method: 'PATCH', body: JSON.stringify(body) }),
  request
}

export function esc(s) {
  if (!s) return ''
  return String(s)
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;').replace(/'/g, '&#39;')
}

export function formatNewlines(text) {
  if (!text) return ''
  return esc(text).replace(/\n/g, '<br>')
}
