<template>
  <div class="status-dd" ref="root">
    <div class="status-tag" :class="['s' + modelValue, { open }]" @click="toggle">
      <span class="status-dot"></span>
      <span class="stxt">{{ STATUS[modelValue] }}</span>
      <span class="status-arrow"></span>
    </div>
    <Teleport to="body">
      <div
        v-if="open"
        class="status-dd-menu show"
        :style="{ top: pos.top + 'px', left: pos.left + 'px' }"
        @click.stop
      >
        <div
          v-for="s in [1,2,3,4]"
          :key="s"
          class="status-dd-item"
          :class="{ selected: modelValue === s }"
          @click="pick(s)"
        >
          <span class="status-dot" :style="{ background: dotColor(s) }"></span>
          {{ STATUS[s] }}
        </div>
      </div>
    </Teleport>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'

const props = defineProps({
  modelValue: { type: Number, required: true }
})
const emit = defineEmits(['update:modelValue', 'pick'])

const STATUS = { 1: '开发中', 2: '测试中', 3: '发布中', 4: '已发布' }
const root = ref(null)
const open = ref(false)
const pos = ref({ top: 0, left: 0 })

function dotColor(s) {
  return { 1: '#6366f1', 2: '#06b6d4', 3: '#10b981', 4: '#94a3b8' }[s]
}

function toggle() {
  if (open.value) {
    close()
    return
  }
  const rect = root.value.getBoundingClientRect()
  const menuW = 150
  const menuH = 200
  let top = rect.bottom + 6
  let left = rect.left
  if (left + menuW > window.innerWidth - 8) left = Math.max(8, window.innerWidth - menuW - 8)
  if (top + menuH > window.innerHeight - 8) top = rect.top - menuH - 6
  if (top < 8) top = 8
  pos.value = { top, left }
  open.value = true
}

function close() {
  open.value = false
}

function pick(s) {
  emit('update:modelValue', s)
  emit('pick', s)
  close()
}

function onDocClick(e) {
  if (open.value && root.value && !root.value.contains(e.target)) close()
}
function onScroll() { if (open.value) close() }

onMounted(() => {
  document.addEventListener('click', onDocClick)
  window.addEventListener('scroll', onScroll, true)
  window.addEventListener('resize', onScroll)
})
onUnmounted(() => {
  document.removeEventListener('click', onDocClick)
  window.removeEventListener('scroll', onScroll, true)
  window.removeEventListener('resize', onScroll)
})
</script>
