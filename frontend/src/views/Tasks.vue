<template>
  <div class="page-wrap">
    <!-- 操作工具条 -->
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;gap:12px;flex-wrap:wrap">
      <h2 style="font-size:18px;font-weight:700;color:var(--gray-900);letter-spacing:-0.3px">开发任务管理</h2>
      <div style="display:flex;gap:10px">
        <button class="btn btn-ghost" @click="exportTasks">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
          导出
        </button>
        <button class="btn btn-primary" @click="openAdd">
          <svg width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"><line x1="7" y1="1" x2="7" y2="13"/><line x1="1" y1="7" x2="13" y2="7"/></svg>
          新增任务
        </button>
      </div>
    </div>

    <!-- 筛选栏 -->
    <div class="filter-bar">
      <div class="filter-item">
        <span class="filter-label">编号</span>
        <input class="filter-input" type="text" v-model="filters.taskNo" placeholder="如 3258" @keyup.enter="loadTasks" />
      </div>
      <div class="filter-item">
        <span class="filter-label">标题</span>
        <input class="filter-input filter-input-wide" type="text" v-model="filters.title" placeholder="输入关键字" @keyup.enter="loadTasks" />
      </div>
      <div class="filter-item">
        <span class="filter-label">项目</span>
        <BaseDropdown v-model="filters.project" :options="projectOptions" placeholder="全部" />
      </div>
      <div class="filter-item">
        <span class="filter-label">状态</span>
        <BaseDropdown v-model="filters.status" :options="statusOptions" placeholder="全部" />
      </div>
      <div class="filter-divider"></div>
      <button class="btn btn-primary btn-sm" :class="{ loading: loading }" @click="loadTasks">
        <svg width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="6" cy="6" r="4.5"/><line x1="10" y1="10" x2="13" y2="13"/></svg>
        搜索
      </button>
      <button class="btn btn-ghost btn-sm" @click="resetFilter">重置</button>
    </div>

    <!-- 统计卡片 -->
    <div class="stats-bar" v-if="stats">
      <div class="stat-card" @click="showFilteredByStatus(0)">
        <div class="stat-info"><span class="stat-value">{{ stats.total }}</span><span class="stat-label">总任务</span></div>
      </div>
      <div class="stat-card" @click="showFilteredByStatus(1)">
        <span class="stat-dot" style="background:var(--primary)"></span>
        <div class="stat-info"><span class="stat-value">{{ stats.developing }}</span><span class="stat-label">开发中</span></div>
      </div>
      <div class="stat-card" @click="showFilteredByStatus(2)">
        <span class="stat-dot" style="background:#06b6d4"></span>
        <div class="stat-info"><span class="stat-value">{{ stats.testing }}</span><span class="stat-label">测试中</span></div>
      </div>
      <div class="stat-card" @click="showFilteredByStatus(3)">
        <span class="stat-dot" style="background:var(--success)"></span>
        <div class="stat-info"><span class="stat-value">{{ stats.releasing }}</span><span class="stat-label">发布中</span></div>
      </div>
      <div class="stat-card" @click="showFilteredByStatus(4)">
        <span class="stat-dot" style="background:var(--gray-400)"></span>
        <div class="stat-info"><span class="stat-value">{{ stats.released }}</span><span class="stat-label">已发布</span></div>
      </div>
    </div>

    <!-- 任务表格 -->
    <div class="card">
      <div class="table-wrapper">
        <table>
          <thead>
            <tr>
              <th class="col-taskno">任务号</th>
              <th class="col-project">项目</th>
              <th class="col-title">标题</th>
              <th class="col-desc">描述 <span class="save-hint">点击查看</span></th>
              <th class="col-remark">备注 <span class="save-hint">双击编辑</span></th>
              <th class="col-status">状态 <span class="save-hint">点击切换</span></th>
              <th class="col-time">更新时间</th>
              <th class="col-action">操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="t in tasks" :key="t.id">
              <td style="vertical-align:middle;font-size:12px;color:var(--gray-500)">
                <a href="javascript:void(0)" @click="openDetail(t.id)" style="color:var(--primary);text-decoration:none;cursor:pointer">{{ t.task_no || '-' }}</a>
              </td>
              <td style="vertical-align:middle"><span class="tag" :class="projectTagCls(t.project)">{{ t.project }}</span></td>
              <td><div class="cell-text" @click="toggleCell($event)" :title="t.title">{{ t.title }}</div></td>
              <td><div class="cell-text desc-cell" @click="openDesc(t)" title="点击查看完整描述" v-html="formatNewlines(t.description || '（无描述）')"></div></td>
              <td><div class="cell-text" @click="toggleCell($event)" @dblclick="editRemark(t, $event)" v-html="formatNewlines(t.remark || '-')"></div></td>
              <td style="vertical-align:middle">
                <StatusDropdown :modelValue="t.status" @pick="(s) => onStatusPick(t, s)" />
              </td>
              <td style="vertical-align:middle"><span class="time-text">{{ t.updated_at || '' }}</span></td>
              <td style="vertical-align:middle">
                <div class="action-group">
                  <button class="btn btn-ghost btn-icon" title="编辑" @click="openEdit(t)">
                    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17 3a2.85 2.83 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5Z"/><path d="m15 5 4 4"/></svg>
                  </button>
                  <button class="btn btn-danger-ghost btn-icon" title="删除" @click="delTask(t)">
                    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="3,6 5,6 21,6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/><line x1="10" y1="11" x2="10" y2="17"/><line x1="14" y1="11" x2="14" y2="17"/></svg>
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <div v-if="!tasks.length" class="empty">
        <div class="empty-icon">📄</div>
        <div class="empty-title">暂无任务</div>
        <div class="empty-desc">点击右上角「新增任务」开始创建</div>
      </div>
    </div>

    <div class="pagination-bar" v-if="tasks.length">
      <div class="page-info">{{ pageInfo }}</div>
      <div class="page-btn-group" v-html="paginationHtml" @click="onPageClick"></div>
    </div>

    <!-- 新增 / 编辑 弹窗 -->
    <TaskFormModal v-if="showForm" :task="editingTask" @close="showForm = false" @saved="loadTasks" />

    <!-- 详情弹窗 -->
    <div v-if="detailTask" class="modal-mask" @click.self="detailTask = null">
      <div class="modal" style="width:640px;max-height:80vh;display:flex;flex-direction:column">
        <div class="modal-header">
          <h2>任务详情 {{ detailTask.task_no ? '#' + detailTask.task_no : '' }}</h2>
          <button class="modal-close" @click="detailTask = null">&times;</button>
        </div>
        <div class="modal-body" style="overflow-y:auto;flex:1;min-height:0">
          <div style="display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-bottom:20px">
            <div><label style="font-size:12px;color:var(--gray-500);font-weight:600;display:block;margin-bottom:4px">任务编号</label><div style="font-size:14px">{{ detailTask.task_no || '-' }}</div></div>
            <div><label style="font-size:12px;color:var(--gray-500);font-weight:600;display:block;margin-bottom:4px">所属项目</label><div><span class="tag" :class="projectTagCls(detailTask.project)">{{ detailTask.project }}</span></div></div>
            <div><label style="font-size:12px;color:var(--gray-500);font-weight:600;display:block;margin-bottom:4px">状态</label><div><span class="tag" :class="'status-' + detailTask.status">{{ STATUS[detailTask.status] }}</span></div></div>
            <div><label style="font-size:12px;color:var(--gray-500);font-weight:600;display:block;margin-bottom:4px">更新时间</label><div style="font-size:13px;color:var(--gray-600)">{{ detailTask.updated_at || '-' }}</div></div>
          </div>
          <div style="margin-bottom:16px"><label style="font-size:12px;color:var(--gray-500);font-weight:600;display:block;margin-bottom:6px">任务标题</label><div style="font-size:15px;font-weight:600;color:var(--gray-900)">{{ detailTask.title }}</div></div>
          <div style="margin-bottom:16px"><label style="font-size:12px;color:var(--gray-500);font-weight:600;display:block;margin-bottom:6px">任务描述</label><div style="font-size:14px;line-height:1.7;color:var(--gray-700);background:var(--gray-50);padding:12px;border-radius:8px;white-space:pre-wrap;min-height:60px" v-html="formatNewlines(detailTask.description || '无')"></div></div>
          <div><label style="font-size:12px;color:var(--gray-500);font-weight:600;display:block;margin-bottom:6px">备注</label><div style="font-size:14px;line-height:1.7;color:var(--gray-700);background:var(--gray-50);padding:12px;border-radius:8px;white-space:pre-wrap;min-height:40px" v-html="formatNewlines(detailTask.remark || '无')"></div></div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-ghost" @click="detailTask = null">关闭</button>
          <button class="btn btn-primary" @click="editFromDetail">编辑</button>
        </div>
      </div>
    </div>

    <!-- 描述查看弹窗 -->
    <div v-if="descTask" class="modal-mask" @click.self="descTask = null">
      <div class="modal" style="width:640px;max-height:80vh;display:flex;flex-direction:column">
        <div class="modal-header">
          <h2>任务描述 {{ descTask.task_no ? '#' + descTask.task_no : '' }}</h2>
          <button class="modal-close" @click="descTask = null">&times;</button>
        </div>
        <div class="modal-body" style="overflow-y:auto;flex:1;min-height:0">
          <div style="display:flex;align-items:center;gap:10px;margin-bottom:14px">
            <span class="tag" :class="projectTagCls(descTask.project)">{{ descTask.project }}</span>
            <span style="font-size:14px;font-weight:600;color:var(--gray-900)">{{ descTask.title }}</span>
          </div>
          <div style="font-size:14px;line-height:1.85;color:var(--gray-700);background:var(--gray-50);padding:16px;border-radius:10px;white-space:pre-wrap;word-break:break-word;min-height:80px" v-html="formatNewlines(descTask.description || '（无描述）')"></div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-ghost" @click="descTask = null">关闭</button>
          <button class="btn btn-primary" @click="editFromDesc">编辑</button>
        </div>
      </div>
    </div>

    <!-- 状态筛选列表弹窗 -->
    <div v-if="statsModalOpen" class="modal-mask" @click.self="statsModalOpen = false">
      <div class="modal" style="width:720px;max-height:80vh;display:flex;flex-direction:column">
        <div class="modal-header">
          <div style="display:flex;align-items:center;gap:12px">
            <h2>{{ statsModalTitle }}</h2>
            <span class="tag" :class="'status-' + statsStatusFilter" v-if="statsStatusFilter">{{ STATUS[statsStatusFilter] }}</span>
          </div>
          <button class="modal-close" @click="statsModalOpen = false">&times;</button>
        </div>
        <div class="modal-body" style="overflow-y:auto;flex:1;min-height:0">
          <table style="table-layout:auto">
            <thead>
              <tr>
                <th style="width:60px">#</th>
                <th style="width:80px">任务号</th>
                <th style="width:70px">项目</th>
                <th>标题</th>
                <th style="width:100px">状态</th>
                <th style="width:130px">更新时间</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(t, i) in statsTasks" :key="t.id">
                <td><span class="task-id">#{{ String(t.id).padStart(3,'0') }}</span></td>
                <td style="font-size:12px;color:var(--gray-500)">{{ t.task_no }}</td>
                <td><span class="tag" :class="projectTagCls(t.project)">{{ t.project }}</span></td>
                <td>{{ t.title }}</td>
                <td><span class="tag" :class="'status-' + t.status">{{ STATUS[t.status] }}</span></td>
                <td><span class="time-text">{{ t.updated_at }}</span></td>
              </tr>
            </tbody>
          </table>
          <div v-if="!statsTasks.length" class="empty" style="padding:40px 20px"><div class="empty-title">暂无任务</div></div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { api, formatNewlines } from '../api'
import { toast } from '../toast'
import BaseDropdown from '../components/BaseDropdown.vue'
import StatusDropdown from '../components/StatusDropdown.vue'
import TaskFormModal from '../components/TaskFormModal.vue'

const STATUS = { 1: '开发中', 2: '测试中', 3: '发布中', 4: '已发布' }
const STATUS_CLS = { 1: 'status-1', 2: 'status-2', 3: 'status-3', 4: 'status-4' }

const route = useRoute()

const PER_PAGE = 10
const currentPage = ref(1)
const total = ref(0)
const tasks = ref([])
const stats = ref(null)
const loading = ref(false)

const projectOptions = [
  { value: '', label: '全部' },
  { value: 'CRM', label: 'CRM' },
  { value: 'LMS', label: 'LMS' },
  { value: 'PSM', label: 'PSM' }
]
const statusOptions = [
  { value: '', label: '全部' },
  { value: 1, label: '开发中' },
  { value: 2, label: '测试中' },
  { value: 3, label: '发布中' },
  { value: 4, label: '已发布' }
]

const filters = reactive({ taskNo: '', title: '', project: '', status: '' })

const showForm = ref(false)
const editingTask = ref(null)
const detailTask = ref(null)
const descTask = ref(null)

const statsModalOpen = ref(false)
const statsStatusFilter = ref(0)
const statsModalTitle = ref('')
const statsTasks = ref([])

const pageInfo = computed(() => {
  const tp = Math.max(1, Math.ceil(total.value / PER_PAGE))
  return total.value === 0 ? '暂无数据' : `共 ${total.value} 条，第 ${currentPage.value}/${tp} 页`
})

const paginationHtml = computed(() => {
  const tp = Math.max(1, Math.ceil(total.value / PER_PAGE))
  let html = ''
  html += `<button class="page-btn" data-page="1" ${currentPage.value <= 1 ? 'disabled' : ''} title="首页">&laquo;</button>`
  html += `<button class="page-btn" data-page="${currentPage.value - 1}" ${currentPage.value <= 1 ? 'disabled' : ''} title="上一页">&lsaquo;</button>`
  let start = Math.max(1, currentPage.value - 2)
  let end = Math.min(tp, currentPage.value + 2)
  if (end - start < 4) {
    if (start === 1) end = Math.min(tp, start + 4)
    else start = Math.max(1, end - 4)
  }
  for (let i = start; i <= end; i++) {
    html += `<button class="page-btn ${i === currentPage.value ? 'active' : ''}" data-page="${i}">${i}</button>`
  }
  html += `<button class="page-btn" data-page="${currentPage.value + 1}" ${currentPage.value >= tp ? 'disabled' : ''} title="下一页">&rsaquo;</button>`
  html += `<button class="page-btn" data-page="${tp}" ${currentPage.value >= tp ? 'disabled' : ''} title="末页">&raquo;</button>`
  return html
})

function onPageClick(e) {
  const btn = e.target.closest('.page-btn')
  if (!btn || btn.disabled) return
  const p = parseInt(btn.dataset.page, 10)
  if (p && p !== currentPage.value) {
    currentPage.value = p
    loadTasks()
  }
}

function projectTagCls(p) {
  return { CRM: 'tag-crm', LMS: 'tag-lms', PSM: 'tag-psm' }[p] || 'tag-lms'
}

function toggleCell(e) {
  e.currentTarget.classList.toggle('expanded')
}

async function loadStats() {
  try {
    stats.value = await api.get('/api/tasks/stats')
  } catch (e) { /* ignore */ }
}

async function loadTasks() {
  loading.value = true
  const params = new URLSearchParams()
  if (filters.taskNo) params.set('task_no', filters.taskNo)
  if (filters.title) params.set('q', filters.title)
  if (filters.status) params.set('status', String(filters.status))
  if (filters.project) params.set('project', filters.project)
  params.set('page', String(currentPage.value))
  params.set('per_page', String(PER_PAGE))
  try {
    const data = await api.get('/api/tasks?' + params.toString())
    tasks.value = data.tasks
    total.value = data.total
    loadStats()
  } catch (e) {
    toast('加载失败', 'error')
  } finally {
    loading.value = false
  }
}

function resetFilter() {
  filters.taskNo = ''
  filters.title = ''
  filters.project = ''
  filters.status = ''
  currentPage.value = 1
  loadTasks()
}

async function openDetail(id) {
  try {
    detailTask.value = await api.get('/api/tasks/' + id)
  } catch (e) {
    toast('加载失败', 'error')
  }
}

function openEdit(t) {
  editingTask.value = t
  showForm.value = true
}

function editFromDetail() {
  const t = detailTask.value
  detailTask.value = null
  openEdit(t)
}

function openDesc(t) {
  descTask.value = t
}

function editFromDesc() {
  const t = descTask.value
  descTask.value = null
  openEdit(t)
}

async function onStatusPick(t, s) {
  try {
    await api.patch('/api/tasks/' + t.id, { status: s })
    t.status = s
    toast('状态已更新', 'success')
    loadStats()
  } catch (e) {
    toast(e.message || '更新失败', 'error')
    loadTasks()
  }
}

async function delTask(t) {
  if (!confirm('确定删除任务 ' + (t.task_no ? '#' + t.task_no : '#' + t.id) + ' ？')) return
  try {
    await api.del('/api/tasks/' + t.id)
    toast('任务已删除', 'success')
    loadTasks()
  } catch (e) {
    toast(e.message || '删除失败', 'error')
  }
}

async function editRemark(t, e) {
  const cell = e.currentTarget
  if (cell.querySelector('input')) return
  const current = (t.remark && t.remark !== '-') ? t.remark : ''
  cell.innerHTML = ''
  const inp = document.createElement('input')
  inp.className = 'inline-input'
  inp.value = current
  cell.appendChild(inp)
  inp.focus()
  inp.select()
  inp.onblur = () => {
    const val = inp.value.trim()
    if (val !== current) saveInline(t, 'remark', val)
    else loadTasks()
  }
  inp.onkeydown = (ev) => {
    if (ev.key === 'Enter') inp.blur()
    if (ev.key === 'Escape') loadTasks()
  }
}

async function saveInline(t, field, value) {
  try {
    await api.patch('/api/tasks/' + t.id, { [field]: value })
    if (field === 'remark') toast('备注已更新', 'success')
  } catch (e) {
    toast(e.message || '更新失败', 'error')
  }
  loadTasks()
}

async function showFilteredByStatus(status) {
  statsStatusFilter.value = status
  statsModalTitle.value = status === 0 ? '全部任务' : STATUS[status] + ' 任务'
  const params = new URLSearchParams()
  if (status !== 0) params.set('status', String(status))
  params.set('per_page', '9999')
  try {
    const data = await api.get('/api/tasks?' + params.toString())
    statsTasks.value = data.tasks
    statsModalOpen.value = true
  } catch (e) { /* ignore */ }
}

function exportTasks() {
  const params = new URLSearchParams()
  if (filters.taskNo) params.set('task_no', filters.taskNo)
  if (filters.title) params.set('q', filters.title)
  if (filters.status) params.set('status', String(filters.status))
  if (filters.project) params.set('project', filters.project)
  window.location.href = '/api/tasks/export?' + params.toString()
  toast('正在导出任务列表...', 'info')
}

function openAdd() {
  editingTask.value = null
  showForm.value = true
}

onMounted(() => {
  const q = route.query.status
  if (q !== undefined && q !== '') {
    const s = parseInt(q, 10)
    if ([1, 2, 3, 4].includes(s)) filters.status = s
  }
  loadTasks()
})
</script>
