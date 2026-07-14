<template>
  <div class="modal-mask" @click.self="$emit('close')">
    <div class="modal">
      <div class="modal-header">
        <h2>{{ isEdit ? '编辑任务' : '新增任务' }}{{ task && task.task_no ? ' #' + task.task_no : '' }}</h2>
        <button class="modal-close" @click="$emit('close')">&times;</button>
      </div>
      <div class="modal-body">
        <input type="hidden" v-model="form.id" />
        <div class="form-group" v-if="!isEdit">
          <label>从 Redmine 导入 <span class="save-hint">（可选，粘贴链接后点抓取）</span></label>
          <div style="display:flex;gap:8px">
            <input type="text" v-model="redmineUrl" placeholder="粘贴 Redmine 任务链接，如 https://redmine.yanwentech.com/issues/4238" style="flex:1" />
            <button type="button" class="btn btn-primary btn-sm" :class="{ loading: importing }" @click="importFromRedmine">
              抓取
            </button>
          </div>
          <div :class="['import-hint', importState]" v-if="importMsg">{{ importMsg }}</div>
        </div>
        <div class="form-row">
          <div class="form-group">
            <label>任务编号</label>
            <input type="text" v-model="form.task_no" placeholder="如 3258" />
          </div>
          <div class="form-group">
            <label>所属项目 *</label>
            <select v-model="form.project" class="form-dropdown-select">
              <option value="CRM">CRM</option>
              <option value="LMS">LMS</option>
              <option value="PSM">PSM</option>
            </select>
          </div>
        </div>
        <div class="form-group">
          <label>任务标题 *</label>
          <input type="text" v-model="form.title" placeholder="请输入任务标题" />
        </div>
        <div class="form-group">
          <label>任务描述</label>
          <textarea v-model="form.description" placeholder="请输入任务描述"></textarea>
        </div>
        <div class="form-group">
          <label>状态</label>
          <select v-model.number="form.status">
            <option :value="1">开发中</option>
            <option :value="2">测试中</option>
            <option :value="3">发布中</option>
            <option :value="4">已发布</option>
          </select>
        </div>
        <div class="form-group">
          <label>备注</label>
          <textarea v-model="form.remark" placeholder="请输入备注"></textarea>
        </div>
      </div>
      <div class="modal-footer">
        <button class="btn btn-ghost" @click="$emit('close')">取消</button>
        <button class="btn btn-primary" :class="{ loading: saving }" @click="save">{{ isEdit ? '保存' : '创建' }}</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, watch } from 'vue'
import { api } from '../api'
import { toast } from '../toast'

const props = defineProps({
  task: { type: Object, default: null }
})
const emit = defineEmits(['close', 'saved'])

const isEdit = computed(() => !!(props.task && props.task.id))

const form = reactive({ id: '', task_no: '', project: 'CRM', title: '', description: '', status: 1, remark: '' })
const redmineUrl = ref('')
const importing = ref(false)
const importMsg = ref('')
const importState = ref('')
const saving = ref(false)

// 当传入的 task 变化（打开编辑）时同步表单
watch(() => props.task, (t) => {
  if (t) {
    form.id = t.id
    form.task_no = t.task_no || ''
    form.project = t.project || 'CRM'
    form.title = t.title
    form.description = t.description || ''
    form.status = t.status
    form.remark = t.remark || ''
  } else {
    form.id = ''
    form.task_no = ''
    form.project = 'CRM'
    form.title = ''
    form.description = ''
    form.status = 1
    form.remark = ''
  }
  importMsg.value = ''
  importState.value = ''
  redmineUrl.value = ''
}, { immediate: true })

async function importFromRedmine() {
  const url = redmineUrl.value.trim()
  if (!url) { toast('请输入链接', 'error'); return }
  importing.value = true
  importMsg.value = ''
  importState.value = ''
  try {
    const data = await api.get('/api/import/redmine?url=' + encodeURIComponent(url))
    if (data.error) { importMsg.value = data.error; importState.value = 'err'; return }
    if (data.issue_id) form.task_no = data.issue_id
    if (data.title) form.title = data.title
    if (data.description) form.description = data.description
    if (data.status) form.status = data.status
    const parts = []
    if (data.tracker) parts.push('类型:' + data.tracker)
    if (data.redmine_status) parts.push('Redmine状态:' + data.redmine_status)
    if (data.assignee) parts.push('指派:' + data.assignee)
    toast('导入成功' + (parts.length ? '（' + parts.join('，') + '）' : ''), 'success')
    importMsg.value = '已抓取'
    importState.value = 'ok'
  } catch (e) {
    importMsg.value = e.message || '抓取失败'
    importState.value = 'err'
  } finally {
    importing.value = false
  }
}

async function save() {
  if (!form.title.trim()) { toast('请输入任务标题', 'error'); return }
  saving.value = true
  const payload = {
    task_no: form.task_no.trim(),
    project: form.project,
    title: form.title.trim(),
    description: form.description.trim(),
    remark: form.remark.trim(),
    status: Number(form.status)
  }
  try {
    if (isEdit.value) {
      await api.put('/api/tasks/' + form.id, payload)
      toast('任务更新成功', 'success')
    } else {
      await api.post('/api/tasks', payload)
      toast('任务创建成功', 'success')
    }
    emit('saved')
    emit('close')
  } catch (e) {
    toast(e.message || '保存失败', 'error')
  } finally {
    saving.value = false
  }
}
</script>

<style scoped>
.form-dropdown-select { width: 100%; }
</style>
