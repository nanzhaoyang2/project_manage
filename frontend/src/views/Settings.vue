<template>
  <div class="page-wrap">
    <h2 style="font-size:18px;font-weight:700;color:var(--gray-900);letter-spacing:-0.3px;margin-bottom:16px">系统设置</h2>

    <div class="card" style="border-radius:var(--radius-lg);padding:24px">
      <div style="display:flex;gap:16px;margin-bottom:20px;border-bottom:1px solid var(--gray-200);padding-bottom:12px">
        <button class="btn btn-sm settings-tab active">Redmine 配置</button>
      </div>

      <!-- Redmine -->
      <div>
        <div class="form-group">
          <label>Redmine Cookie <span class="save-hint">（用于抓取任务页面）</span></label>
          <textarea v-model="redmineCookie" :placeholder="redminePlaceholder" style="min-height:100px;font-family:'SF Mono',Consolas,monospace;font-size:12px"></textarea>
          <div class="save-hint" style="margin-top:8px;display:block;line-height:1.7">
            获取方式：<br>
            1. 浏览器登录 Redmine → F12 打开开发者工具 → Network 标签<br>
            2. 刷新页面，点任意请求，找 Request Headers 里的 <code>Cookie:</code> 字段<br>
            3. 复制整行值（不含 "Cookie:" 本身）粘贴到上方
          </div>
        </div>
        <div :class="['import-hint', redmineState]" v-if="redmineMsg">{{ redmineMsg }}</div>
        <button class="btn btn-primary" :class="{ loading: savingRedmine }" @click="saveRedmine" style="margin-top:12px">保存 Redmine 配置</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { api } from '../api'
import { toast } from '../toast'

const redmineCookie = ref('')
const redminePlaceholder = ref('粘贴浏览器里的 Cookie 值，格式：history_last_tab=history; _redmine_session=...')
const redmineMsg = ref('')
const redmineState = ref('')
const savingRedmine = ref(false)

async function loadRedmine() {
  try {
    const data = await api.get('/api/settings/redmine')
    if (data.configured) {
      redminePlaceholder.value = '已配置（' + data.preview + '）。如需更新，粘贴新 Cookie 覆盖'
      redmineMsg.value = '当前已配置 Cookie'
      redmineState.value = 'ok'
    }
  } catch (e) { /* ignore */ }
}

async function saveRedmine() {
  const cookie = redmineCookie.value.trim()
  if (!cookie) { toast('请输入 Cookie', 'error'); return }
  savingRedmine.value = true
  redmineMsg.value = ''
  redmineState.value = ''
  try {
    await api.post('/api/settings/redmine', { cookie })
    toast('配置保存成功', 'success')
    redminePlaceholder.value = '已配置。如需更新，粘贴新 Cookie 覆盖'
    redmineMsg.value = '当前已配置 Cookie'
    redmineState.value = 'ok'
  } catch (e) {
    toast(e.message || '保存失败', 'error')
  } finally {
    savingRedmine.value = false
  }
}

onMounted(() => {
  loadRedmine()
})
</script>

<style scoped>
.settings-tab { background: transparent; color: var(--gray-500); border: 1px solid transparent; padding: 6px 14px; font-size: 13px; font-weight: 500; cursor: pointer; transition: all .2s; border-radius: 6px; }
.settings-tab:hover { background: var(--gray-50); color: var(--gray-700); }
.settings-tab.active { background: var(--primary-light); color: var(--primary); font-weight: 600; border-color: rgba(99,102,241,.2); }
code { background: var(--gray-100); padding: 1px 5px; border-radius: 4px; font-size: 11px; }
</style>
