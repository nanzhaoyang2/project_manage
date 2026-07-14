<template>
  <div class="page-wrap">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px">
      <h2 style="font-size:18px;font-weight:700;color:var(--gray-900);letter-spacing:-0.3px">操作日志</h2>
    </div>

    <div class="card" style="border-radius:var(--radius-lg)">
      <div class="table-wrapper" style="min-height:300px">
        <table>
          <thead>
            <tr>
              <th style="width:90px">操作</th>
              <th style="width:100px">目标</th>
              <th>详情</th>
              <th style="width:100px">操作人</th>
              <th style="width:160px">时间</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="l in logs" :key="l.id">
              <td><span class="tag" :class="logActionCls(l.action)">{{ l.action }}</span></td>
              <td><span class="task-id">{{ l.target_no || '-' }}</span></td>
              <td style="font-size:13px;line-height:1.7" v-html="logDetail(l.detail)"></td>
              <td style="font-size:12px;color:var(--gray-500)">{{ l.operator || '-' }}</td>
              <td><span class="time-text">{{ l.created_at || '' }}</span></td>
            </tr>
          </tbody>
        </table>
      </div>
      <div v-if="!logs.length" class="empty"><div class="empty-icon">📋</div><div class="empty-title">暂无日志</div></div>
    </div>

    <div class="pagination-bar" v-if="logs.length">
      <div class="page-info">{{ pageInfo }}</div>
      <div class="page-btn-group" v-html="paginationHtml" @click="onPageClick"></div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { api } from '../api'
import { toast } from '../toast'

const PER_PAGE = 50
const currentPage = ref(1)
const total = ref(0)
const logs = ref([])

const pageInfo = computed(() => {
  const tp = Math.max(1, Math.ceil(total.value / PER_PAGE))
  return total.value === 0 ? '暂无数据' : `共 ${total.value} 条，第 ${currentPage.value}/${tp} 页`
})
const paginationHtml = computed(() => {
  const tp = Math.max(1, Math.ceil(total.value / PER_PAGE))
  let html = ''
  html += `<button class="page-btn" data-page="1" ${currentPage.value <= 1 ? 'disabled' : ''}>&laquo;</button>`
  html += `<button class="page-btn" data-page="${currentPage.value - 1}" ${currentPage.value <= 1 ? 'disabled' : ''}>&lsaquo;</button>`
  for (let i = 1; i <= tp; i++) {
    html += `<button class="page-btn ${i === currentPage.value ? 'active' : ''}" data-page="${i}">${i}</button>`
  }
  html += `<button class="page-btn" data-page="${currentPage.value + 1}" ${currentPage.value >= tp ? 'disabled' : ''}>&rsaquo;</button>`
  html += `<button class="page-btn" data-page="${tp}" ${currentPage.value >= tp ? 'disabled' : ''}>&raquo;</button>`
  return html
})
function onPageClick(e) {
  const btn = e.target.closest('.page-btn')
  if (!btn || btn.disabled) return
  const p = parseInt(btn.dataset.page, 10)
  if (p && p !== currentPage.value) { currentPage.value = p; loadLogs() }
}
function logActionCls(a) {
  if (a === 'create') return 'status-1'
  if (a === 'delete') return 'status-2'
  if (a === 'update') return 'status-3'
  return 'status-4'
}
function logDetail(d) {
  return (d || '').replace(/ \| /g, '<br>')
}

async function loadLogs() {
  try {
    const data = await api.get(`/api/logs?page=${currentPage.value}&per_page=${PER_PAGE}`)
    logs.value = data.logs
    total.value = data.total
  } catch (e) {
    toast('加载失败', 'error')
  }
}

onMounted(loadLogs)
</script>
