import { reactive } from 'vue'
import { request } from '../api'

export const auth = reactive({
  user: null,
  loaded: false
})

export async function loadUser() {
  try {
    const res = await request('/api/me')
    if (res.status === 401) {
      auth.user = null
    } else {
      const d = await res.json()
      auth.user = d.user
    }
  } catch (e) {
    auth.user = null
  }
  auth.loaded = true
  return auth.user
}

export async function login(username, password) {
  const res = await request('/api/login', {
    method: 'POST',
    body: JSON.stringify({ username, password })
  })
  const d = await res.json().catch(() => ({}))
  if (!res.ok) {
    throw new Error(d.error || '登录失败')
  }
  auth.user = d.user
  return d
}

export async function logout() {
  try {
    await request('/api/logout', { method: 'POST' })
  } catch (e) { /* ignore */ }
  auth.user = null
}
