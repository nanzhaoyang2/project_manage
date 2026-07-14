<template>
  <div class="login-bg">
    <div class="login-card">
      <div class="login-logo">T</div>
      <h1>开发任务管理系统</h1>
      <p v-if="error" class="login-error">{{ error }}</p>
      <form @submit.prevent="onSubmit">
        <div class="form-group">
          <label>用户名</label>
          <input type="text" v-model="username" autofocus required />
        </div>
        <div class="form-group">
          <label>密码</label>
          <input type="password" v-model="password" required />
        </div>
        <button type="submit" class="login-btn" :class="{ loading: loading }">
          {{ loading ? '登录中...' : '登录' }}
        </button>
      </form>
      <div class="login-hint">默认账号 admin / admin（可在环境变量 APP_USER / APP_PASS 修改）</div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { login } from '../store/auth'

const router = useRouter()
const username = ref('')
const password = ref('')
const error = ref('')
const loading = ref(false)

async function onSubmit() {
  error.value = ''
  loading.value = true
  try {
    await login(username.value, password.value)
    router.push('/tasks')
  } catch (e) {
    error.value = e.message || '登录失败'
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-bg { min-height: 100vh; display: flex; align-items: center; justify-content: center; background: linear-gradient(135deg, #f0f4ff 0%, #faf5ff 50%, #fef3f2 100%); }
.login-card { background: rgba(255,255,255,.9); backdrop-filter: blur(20px); border: 1px solid rgba(226,232,240,.6); border-radius: 18px; padding: 40px; width: 360px; box-shadow: 0 20px 40px -8px rgba(0,0,0,.12), 0 8px 16px -4px rgba(0,0,0,.06); }
.login-logo { width: 48px; height: 48px; background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%); border-radius: 12px; display: flex; align-items: center; justify-content: center; color: #fff; font-weight: 700; font-size: 20px; margin: 0 auto 16px; box-shadow: 0 4px 12px rgba(99,102,241,.3); }
h1 { font-size: 20px; font-weight: 700; color: #0f172a; text-align: center; margin-bottom: 28px; letter-spacing: -0.4px; }
.form-group { margin-bottom: 18px; }
label { display: block; margin-bottom: 7px; font-size: 13px; font-weight: 600; color: #334155; }
input { width: 100%; padding: 11px 14px; border: 1px solid #e2e8f0; border-radius: 10px; font-size: 14px; font-family: inherit; background: #f8fafc; transition: all .2s; }
input:focus { outline: none; border-color: #6366f1; box-shadow: 0 0 0 3px rgba(99,102,241,.1); background: #fff; }
.login-btn { width: 100%; padding: 11px; border: none; border-radius: 10px; cursor: pointer; font-size: 14px; font-weight: 600; font-family: inherit; background: linear-gradient(135deg, #6366f1 0%, #7c3aed 100%); color: #fff; box-shadow: 0 2px 8px rgba(99,102,241,.25); transition: all .2s; }
.login-btn:hover { box-shadow: 0 4px 16px rgba(99,102,241,.35); transform: translateY(-1px); }
.login-btn:active { transform: scale(.98); }
.login-btn.loading { opacity: .7; pointer-events: none; }
.login-error { background: #fef2f2; color: #ef4444; padding: 10px 14px; border-radius: 8px; font-size: 13px; margin-bottom: 18px; text-align: center; }
.login-hint { text-align: center; font-size: 12px; color: #94a3b8; margin-top: 20px; }
</style>
