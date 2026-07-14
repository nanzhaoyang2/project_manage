<template>
  <div class="page-wrap">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px">
      <h2 style="font-size:18px;font-weight:700;color:var(--gray-900);letter-spacing:-0.3px">周报管理</h2>
    </div>

    <!-- 周选择 -->
    <div class="week-selector">
      <div class="week-nav">
        <button @click="changeWeek(-1)" title="上一周">&lsaquo;</button>
        <span class="week-label">{{ weekLabel }}</span>
        <button @click="changeWeek(1)" title="下一周">&rsaquo;</button>
      </div>
      <span class="week-today-btn" @click="goToday">回到本周</span>
    </div>

    <!-- 操作条 -->
    <div class="action-bar">
      <button class="btn btn-primary" @click="openAdd">
        <svg width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"><line x1="7" y1="1" x2="7" y2="13"/><line x1="1" y1="7" x2="13" y2="7"/></svg>
        新增记录
      </button>
      <button class="btn btn-ghost" @click="openImportTasks">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
        从任务导入
      </button>
      <button class="btn btn-ghost" @click="exportExcel">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
        导出 Excel
      </button>
      <button class="btn btn-ghost" @click="openSummary">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="8" y1="13" x2="16" y2="13"/><line x1="8" y1="17" x2="16" y2="17"/></svg>
        小结
      </button>
    </div>

    <!-- 周内容 -->
    <div v-for="day in weekDays" :key="day.date" class="day-group">
      <div class="day-header">
        <div><span class="day-date">{{ day.display }}</span><span class="day-weekday">{{ day.weekday }}</span></div>
        <button class="btn btn-ghost btn-sm" @click="openAddForDate(day.date)">+ 添加</button>
      </div>
      <div v-if="!day.items.length" style="padding:20px;text-align:center;color:var(--gray-400);font-size:13px">暂无记录</div>
      <div v-else class="day-items">
        <div v-for="item in day.items" :key="item.id" class="day-item">
          <div class="item-content">
            <div class="item-task" style="white-space:pre-wrap">{{ item.task_content }}</div>
            <div class="item-meta">
              <span v-if="item.start_time || item.end_time">{{ item.start_time || '--:--' }} - {{ item.end_time || '--:--' }}</span>
              <span v-if="item.name && item.name !== '南朝阳'">{{ item.name }}</span>
              <span v-if="item.collaborator">协同: {{ item.collaborator }}</span>
            </div>
          </div>
          <div class="item-actions">
            <button class="btn btn-ghost btn-icon" title="编辑" @click="openEdit(item)">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17 3a2.85 2.83 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5Z"/><path d="m15 5 4 4"/></svg>
            </button>
            <button class="btn btn-danger-ghost btn-icon" title="删除" @click="delItem(item)">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="3,6 5,6 21,6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/><line x1="10" y1="11" x2="10" y2="17"/><line x1="14" y1="11" x2="14" y2="17"/></svg>
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- 新增/编辑 弹窗 -->
    <div v-if="itemModalOpen" class="modal-mask" @click.self="itemModalOpen = false">
      <div class="modal">
        <div class="modal-header">
          <h2>{{ editingId ? '编辑记录' : '新增记录' }}</h2>
          <button class="modal-close" @click="itemModalOpen = false">&times;</button>
        </div>
        <div class="modal-body">
          <div class="form-row">
            <div class="form-group">
              <label>姓名</label>
              <input type="text" v-model="form.name" />
            </div>
            <div class="form-group">
              <label>日期 *</label>
              <input type="date" v-model="form.report_date" />
            </div>
          </div>
          <div class="form-group">
            <label>任务内容 *</label>
            <textarea v-model="form.task_content" placeholder="请输入任务内容，如：&#10;1. 周会&#10;2. LMS导出功能开发"></textarea>
          </div>
          <div class="form-row">
            <div class="form-group">
              <label>起始时间</label>
              <input type="time" v-model="form.start_time" />
            </div>
            <div class="form-group">
              <label>截至时间</label>
              <input type="time" v-model="form.end_time" />
            </div>
          </div>
          <div class="form-group">
            <label>协同人</label>
            <input type="text" v-model="form.collaborator" placeholder="可选" />
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-ghost" @click="itemModalOpen = false">取消</button>
          <button class="btn btn-primary" :class="{ loading: saving }" @click="saveItem">保存</button>
        </div>
      </div>
    </div>

    <!-- 从任务导入 弹窗 -->
    <div v-if="importModalOpen" class="modal-mask" @click.self="importModalOpen = false">
      <div class="modal" style="width:640px">
        <div class="modal-header">
          <h2>从任务列表导入</h2>
          <button class="modal-close" @click="importModalOpen = false">&times;</button>
        </div>
        <div class="modal-body">
          <div class="form-group">
            <label>导入到日期 *</label>
            <input type="date" v-model="importDate" />
          </div>
          <div class="form-group">
            <label>筛选任务</label>
            <div class="import-filter-row">
              <select v-model="importProject" class="import-filter-select">
                <option value="">全部项目</option>
                <option value="CRM">CRM</option>
                <option value="LMS">LMS</option>
                <option value="PSM">PSM</option>
              </select>
              <select v-model="importStatus" class="import-filter-select">
                <option value="">全部状态</option>
                <option value="1">开发中</option>
                <option value="2">测试中</option>
                <option value="3">发布中</option>
                <option value="4">已发布</option>
              </select>
            </div>
            <div class="import-filter-row" style="margin-top:8px">
              <input type="text" v-model="importTaskNo" placeholder="编号，如 3258" style="flex:1" @keyup.enter="searchTasks" />
              <input type="text" v-model="importKeyword" placeholder="标题关键字" style="flex:1" @keyup.enter="searchTasks" />
              <button type="button" class="btn btn-primary btn-sm" @click="searchTasks">查询</button>
            </div>
          </div>
          <div class="form-group">
            <label>选择任务</label>
            <div class="checkbox-list">
              <label v-for="t in importList" :key="t.id" class="checkbox-item">
                <input type="checkbox" :value="t.id" v-model="importChecked" @change="updateImportPreview" />
                <div class="task-info">
                  <div class="task-title">{{ t.title }}</div>
                  <div class="task-meta">编号: {{ t.task_no || '-' }} | 项目: {{ t.project || '-' }} | 状态: {{ STATUS_NAME[t.status] || '-' }}</div>
                </div>
              </label>
              <div v-if="!importList.length" style="padding:20px;text-align:center;color:var(--gray-400)">设置筛选条件后点击查询，可多次查询，勾选后生成预览</div>
            </div>
          </div>
          <div class="form-group">
            <label>内容预览（可编辑）</label>
            <textarea v-model="importPreview" placeholder="选中任务后自动生成，可自由编辑" style="min-height:100px"></textarea>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-ghost" @click="importModalOpen = false">取消</button>
          <button class="btn btn-primary" @click="importSelectedTasks">导入选中任务</button>
        </div>
      </div>
    </div>

    <!-- 本周小结 弹窗 -->
    <div v-if="summaryModalOpen" class="modal-mask" @click.self="summaryModalOpen = false">
      <div class="modal" style="width:640px">
        <div class="modal-header">
          <h2>本周小结</h2>
          <button class="modal-close" @click="summaryModalOpen = false">&times;</button>
        </div>
        <div class="modal-body">
          <div class="form-group">
            <label>AI Coding 工具（可选，可多选）</label>
            <div class="tag-select">
              <span v-for="tool in aiTools" :key="tool" class="tag-option" :class="{ selected: summaryTools.includes(tool) }" @click="toggleTool(tool)">
                <svg class="check-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round"><polyline points="20 6 9 17 4 12"/></svg>{{ tool }}
              </span>
            </div>
          </div>
          <div class="form-group">
            <label>AI 占比（可选，0-100）</label>
            <div class="input-suffix">
              <input type="number" v-model="summaryRatio" min="0" max="100" placeholder="80" />
              <span class="suffix">%</span>
            </div>
          </div>
          <div class="form-group" style="margin-bottom:0">
            <button class="btn btn-primary" @click="generateSummary">生成</button>
          </div>
          <div v-if="summaryResultWrap" class="form-divider"></div>
          <div v-if="summaryResultWrap" class="form-group">
            <label>总结（可直接编辑）</label>
            <textarea v-model="summaryResult" style="min-height:180px"></textarea>
            <button class="btn btn-ghost btn-sm" style="margin-top:10px" @click="copySummary">复制</button>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-ghost" @click="summaryModalOpen = false">关闭</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { api } from '../api'
import { toast } from '../toast'

const WEEKDAY_NAMES = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
const STATUS_NAME = { 1: '开发中', 2: '测试中', 3: '发布中', 4: '已发布' }

const currentWeekStart = ref(getMonday(new Date()))
const weekLabel = ref('')
const weekItems = ref([])
const weekDays = computed(() => {
  const days = []
  for (let i = 0; i < 7; i++) {
    const d = new Date(currentWeekStart.value)
    d.setDate(d.getDate() + i)
    const dateStr = formatDate(d)
    days.push({
      date: dateStr,
      display: formatDisplayDate(d),
      weekday: WEEKDAY_NAMES[i],
      items: weekItems.value.filter(it => it.report_date === dateStr)
    })
  }
  return days
})

function getMonday(d) {
  d = new Date(d)
  const day = d.getDay()
  const diff = d.getDate() - day + (day === 0 ? -6 : 1)
  d.setDate(diff)
  return d
}
function formatDate(d) {
  return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0')
}
function formatDisplayDate(d) {
  return d.getFullYear() + '/' + String(d.getMonth() + 1).padStart(2, '0') + '/' + String(d.getDate()).padStart(2, '0')
}
function updateWeekLabel() {
  const end = new Date(currentWeekStart.value)
  end.setDate(end.getDate() + 6)
  weekLabel.value = formatDisplayDate(currentWeekStart.value) + ' — ' + formatDisplayDate(end)
}
function changeWeek(delta) {
  const d = new Date(currentWeekStart.value)
  d.setDate(d.getDate() + delta * 7)
  currentWeekStart.value = d
  updateWeekLabel()
  loadWeekItems()
}
function goToday() {
  currentWeekStart.value = getMonday(new Date())
  updateWeekLabel()
  loadWeekItems()
}

async function loadWeekItems() {
  const ws = formatDate(currentWeekStart.value)
  try {
    const data = await api.get('/api/weekly-report/items?week_start=' + ws)
    weekItems.value = data.items
  } catch (e) {
    toast('加载失败', 'error')
  }
}

// 新增/编辑
const itemModalOpen = ref(false)
const editingId = ref(null)
const saving = ref(false)
const form = reactive({ name: '南朝阳', report_date: '', task_content: '', start_time: '09:30', end_time: '18:30', collaborator: '' })

function openAdd() {
  editingId.value = null
  form.name = '南朝阳'
  form.report_date = formatDate(new Date())
  form.task_content = ''
  form.start_time = '09:30'
  form.end_time = '18:30'
  form.collaborator = ''
  itemModalOpen.value = true
}
function openAddForDate(dateStr) {
  openAdd()
  form.report_date = dateStr
}
function openEdit(item) {
  editingId.value = item.id
  form.name = item.name
  form.report_date = item.report_date
  form.task_content = item.task_content
  form.start_time = item.start_time
  form.end_time = item.end_time
  form.collaborator = item.collaborator
  itemModalOpen.value = true
}
async function saveItem() {
  if (!form.report_date) { toast('请选择日期', 'error'); return }
  if (!form.task_content.trim()) { toast('请输入任务内容', 'error'); return }
  saving.value = true
  const payload = {
    name: form.name.trim() || '南朝阳',
    report_date: form.report_date,
    task_content: form.task_content.trim(),
    start_time: form.start_time,
    end_time: form.end_time,
    collaborator: form.collaborator.trim()
  }
  try {
    if (editingId.value) {
      await api.put('/api/weekly-report/items/' + editingId.value, payload)
      toast('记录已更新', 'success')
    } else {
      await api.post('/api/weekly-report/items', payload)
      toast('记录已添加', 'success')
    }
    itemModalOpen.value = false
    loadWeekItems()
  } catch (e) {
    toast(e.message || '保存失败', 'error')
  } finally {
    saving.value = false
  }
}
async function delItem(item) {
  if (!confirm('确定删除此条记录？')) return
  try {
    await api.del('/api/weekly-report/items/' + item.id)
    toast('记录已删除', 'success')
    loadWeekItems()
  } catch (e) {
    toast(e.message || '删除失败', 'error')
  }
}

// 从任务导入
const importModalOpen = ref(false)
const importDate = ref('')
const importProject = ref('')
const importStatus = ref('')
const importTaskNo = ref('')
const importKeyword = ref('')
const importList = ref([])
const importChecked = ref([])
const importPreview = ref('')
const importCache = {}

function openImportTasks() {
  importDate.value = formatDate(new Date())
  importTaskNo.value = ''
  importKeyword.value = ''
  importProject.value = ''
  importStatus.value = ''
  importPreview.value = ''
  importList.value = []
  importChecked.value = []
  Object.keys(importCache).forEach(k => delete importCache[k])
  importModalOpen.value = true
}
async function searchTasks() {
  const taskNo = importTaskNo.value.trim()
  const keyword = importKeyword.value.trim()
  const project = importProject.value
  const status = importStatus.value
  if (!taskNo && !keyword && !project && !status) {
    toast('请至少填写一个筛选条件', 'error')
    return
  }
  try {
    const params = new URLSearchParams()
    if (taskNo) params.set('task_no', taskNo)
    if (keyword) params.set('q', keyword)
    if (project) params.set('project', project)
    if (status) params.set('status', status)
    params.set('per_page', 50)
    const data = await api.get('/api/tasks?' + params.toString())
    if (data.error) { toast(data.error, 'error'); return }
    if (!data.tasks.length) { toast('未找到匹配的任务', 'info'); return }
    data.tasks.forEach(t => {
      if (!importCache[t.id]) {
        importCache[t.id] = t
        importList.value.push(t)
      }
    })
    toast('找到 ' + data.tasks.length + ' 条（已合并去重）', 'success')
  } catch (e) {
    toast(e.message || '查询失败', 'error')
  }
}
function updateImportPreview() {
  const titles = importChecked.value.map(id => {
    const t = importCache[id]
    return (importChecked.value.indexOf(id) + 1) + '. ' + (t ? t.title : '')
  })
  importPreview.value = titles.join('\n')
}
async function importSelectedTasks() {
  const date = importDate.value
  if (!date) { toast('请选择日期', 'error'); return }
  const content = importPreview.value.trim()
  if (!content) { toast('请选中任务或编辑内容', 'error'); return }
  try {
    await api.post('/api/weekly-report/items', {
      report_date: date, task_content: content, start_time: '09:30', end_time: '18:30'
    })
    toast('导入成功', 'success')
    importModalOpen.value = false
    loadWeekItems()
  } catch (e) {
    toast(e.message || '导入失败', 'error')
  }
}

function exportExcel() {
  const ws = formatDate(currentWeekStart.value)
  window.location.href = '/api/weekly-report/export?week_start=' + ws
  toast('正在导出 Excel...', 'info')
}

// 本周小结
const summaryModalOpen = ref(false)
const aiTools = ['claude code', 'codex', 'opencode', 'cursor', 'github copilot', 'gemini cli']
const summaryTools = ref([])
const summaryRatio = ref('')
const summaryResultWrap = ref(false)
const summaryResult = ref('')

function openSummary() {
  summaryTools.value = []
  summaryRatio.value = ''
  summaryResultWrap.value = false
  summaryResult.value = ''
  summaryModalOpen.value = true
}
function toggleTool(tool) {
  const i = summaryTools.value.indexOf(tool)
  if (i >= 0) summaryTools.value.splice(i, 1)
  else summaryTools.value.push(tool)
}
function weekdayName(dateStr) {
  const d = new Date(dateStr + 'T00:00:00')
  const names = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']
  return names[d.getDay()]
}

async function generateSummary() {
  // AI 工具与占比均为「可选」；未填也不阻止生成
  const rawTools = summaryTools.value
  const ratioRaw = String(summaryRatio.value ?? '').trim()
  const ratio = parseInt(ratioRaw, 10)
  if (ratioRaw !== '' && (isNaN(ratio) || ratio < 0 || ratio > 100)) {
    toast('AI 占比需为 0-100 之间的数字', 'error')
    return
  }

  const ws = formatDate(currentWeekStart.value)
  let items = []
  try {
    const data = await api.get('/api/weekly-report/items?week_start=' + ws)
    items = data.items || []
  } catch (e) {
    toast('加载本周任务失败', 'error')
    return
  }
  if (!items.length) {
    toast('本周暂无任务记录，无法生成小结', 'info')
    return
  }

  // 收集所有任务内容：跨条目、按行拆分，去掉行内序号/项目符号前缀并去重
  const seen = new Set()
  const titles = []
  items.forEach(it => {
    ;(it.task_content || '').split('\n').forEach(line => {
      const t = line
        .replace(/^[\s\d]+[.、)]\s*/, '') // 去行首 1. / 1、 / 1)
        .replace(/^[-•*]\s*/, '')          // 去行首 - • *
        .trim()
      if (!t || seen.has(t)) return
      seen.add(t)
      titles.push(t)
    })
  })
  if (!titles.length) {
    toast('本周任务无可用内容，无法生成小结', 'info')
    return
  }

  // 组装小结：AI Coding工具（顶） + 编号列表 + AI占比（底）
  const lines = []
  if (rawTools.length) lines.push('AI Coding工具：' + rawTools.join('、'))
  titles.forEach((t, i) => lines.push((i + 1) + '. ' + t))
  if (ratioRaw !== '' && !isNaN(ratio)) lines.push('AI占比：' + ratio + '%')

  summaryResult.value = lines.join('\n')
  summaryResultWrap.value = true
}
function copySummary() {
  const text = summaryResult.value
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(text).then(
      () => toast('已复制到剪贴板', 'success'),
      () => toast('复制失败', 'error')
    )
  } else {
    toast('复制失败', 'error')
  }
}

onMounted(() => {
  updateWeekLabel()
  loadWeekItems()
})
</script>

<style scoped>
.week-selector { display: flex; align-items: center; gap: 16px; }
.week-nav { display: flex; align-items: center; gap: 8px; }
.week-nav button { width: 36px; height: 36px; display: flex; align-items: center; justify-content: center; border: 1px solid var(--gray-200); border-radius: var(--radius); background: #fff; cursor: pointer; font-size: 16px; color: var(--gray-600); transition: all .15s; }
.week-nav button:hover { background: var(--gray-50); border-color: var(--gray-300); }
.week-label { font-size: 16px; font-weight: 600; color: var(--gray-800); min-width: 220px; text-align: center; }
.week-today-btn { font-size: 13px; color: var(--primary); cursor: pointer; font-weight: 500; }
.week-today-btn:hover { text-decoration: underline; }
.action-bar { padding: 0 0 16px; display: flex; gap: 10px; }
.day-group { margin: 0 0 16px; background: #fff; border-radius: var(--radius-lg); border: 1px solid var(--gray-200); box-shadow: var(--shadow); overflow: hidden; }
.day-header { padding: 14px 20px; background: linear-gradient(180deg, var(--gray-50) 0%, #f8fafc 100%); border-bottom: 1px solid var(--gray-200); display: flex; justify-content: space-between; align-items: center; }
.day-date { font-size: 15px; font-weight: 600; color: var(--gray-800); }
.day-weekday { font-size: 13px; color: var(--gray-500); margin-left: 8px; }
.day-items { padding: 0; }
.day-item { padding: 14px 20px; border-bottom: 1px solid rgba(226,232,240,.5); display: flex; align-items: flex-start; gap: 16px; transition: background .15s; }
.day-item:last-child { border-bottom: none; }
.day-item:hover { background: rgba(99,102,241,.02); }
.item-content { flex: 1; min-width: 0; }
.item-task { font-size: 14px; color: var(--gray-800); white-space: pre-wrap; line-height: 1.6; }
.item-meta { display: flex; gap: 16px; margin-top: 6px; font-size: 12px; color: var(--gray-400); }
.item-meta span { display: flex; align-items: center; gap: 4px; }
.item-actions { display: flex; gap: 4px; flex-shrink: 0; }
.checkbox-list { max-height: 300px; overflow-y: auto; }
.checkbox-item { display: flex; align-items: center; gap: 10px; padding: 10px 12px; border-radius: 8px; cursor: pointer; transition: background .12s; }
.checkbox-item:hover { background: var(--gray-50); }
.task-info { flex: 1; min-width: 0; }
.task-title { font-size: 14px; color: var(--gray-800); }
.task-meta { font-size: 12px; color: var(--gray-400); }
.import-filter-row { display: flex; gap: 8px; align-items: center; }
.import-filter-select { padding: 10px 14px; border: 1px solid var(--gray-200); border-radius: var(--radius); font-size: 14px; font-family: inherit; background: var(--gray-50); color: var(--gray-700); transition: all .2s; }
.import-filter-select:focus { outline: none; border-color: var(--primary); box-shadow: 0 0 0 3px rgba(99,102,241,.1); background: #fff; }
.checkbox-inline-list { display: flex; flex-wrap: wrap; gap: 10px 20px; }
.checkbox-inline { display: inline-flex; align-items: center; gap: 8px; font-size: 14px; color: var(--gray-700); cursor: pointer; user-select: none; -webkit-user-select: none; }
.checkbox-item input[type="checkbox"], .checkbox-inline input[type="checkbox"] { appearance: none; -webkit-appearance: none; width: 18px; height: 18px; margin: 0; flex-shrink: 0; border: 2px solid var(--gray-300); border-radius: 6px; background: #fff; cursor: pointer; position: relative; transition: background .15s ease, border-color .15s ease; }
.checkbox-item input[type="checkbox"]:hover, .checkbox-inline input[type="checkbox"]:hover { border-color: var(--primary); }
.checkbox-item input[type="checkbox"]:checked, .checkbox-inline input[type="checkbox"]:checked { background: var(--primary); border-color: var(--primary); }
.checkbox-item input[type="checkbox"]:checked::after, .checkbox-inline input[type="checkbox"]:checked::after { content: ''; position: absolute; left: 5px; top: 1px; width: 5px; height: 9px; border: solid #fff; border-width: 0 2px 2px 0; transform: rotate(45deg); }
.checkbox-item input[type="checkbox"]:focus-visible, .checkbox-inline input[type="checkbox"]:focus-visible { outline: none; box-shadow: 0 0 0 3px rgba(99,102,241,.2); }
.tag-select { display: flex; flex-wrap: wrap; gap: 8px; }
.tag-option { display: inline-flex; align-items: center; gap: 5px; padding: 7px 16px; border-radius: 20px; font-size: 13px; font-weight: 500; border: 1.5px solid var(--gray-200); background: #fff; color: var(--gray-600); cursor: pointer; user-select: none; transition: all .15s ease; line-height: 1.4; }
.tag-option:hover { border-color: var(--primary); color: var(--primary); background: var(--primary-light); }
.tag-option.selected { background: linear-gradient(135deg, #6366f1 0%, #7c3aed 100%); border-color: transparent; color: #fff; box-shadow: 0 2px 8px rgba(99,102,241,.25); }
.tag-option .check-icon { display: none; width: 14px; height: 14px; flex-shrink: 0; }
.tag-option.selected .check-icon { display: block; }
.form-divider { height: 1px; background: var(--gray-200); margin: 20px 0; }
.input-suffix { position: relative; display: flex; align-items: center; }
.input-suffix input { padding-right: 36px !important; }
.input-suffix .suffix { position: absolute; right: 14px; font-size: 14px; color: var(--gray-400); pointer-events: none; font-weight: 500; }
</style>

