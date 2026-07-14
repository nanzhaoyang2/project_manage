<template>
  <div class="dropdown" ref="root">
    <input type="hidden" :value="modelValue" />
    <div class="dropdown-trigger" :class="{ active: open }" @click="toggle">
      <span class="dd-text">{{ currentLabel }}</span>
      <span class="chevron"></span>
    </div>
    <div class="dropdown-menu" :class="{ show: open }">
      <div
        v-for="opt in options"
        :key="String(opt.value)"
        class="dropdown-item"
        :class="{ selected: modelValue === opt.value }"
        @click="select(opt)"
      >{{ opt.label }}</div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'

const props = defineProps({
  modelValue: { type: [String, Number], default: '' },
  options: { type: Array, required: true }, // [{value, label}]
  placeholder: { type: String, default: '请选择' }
})
const emit = defineEmits(['update:modelValue'])

const root = ref(null)
const open = ref(false)

const currentLabel = computed(() => {
  const found = props.options.find(o => o.value === props.modelValue)
  return found ? found.label : props.placeholder
})

function toggle() {
  open.value = !open.value
}
function select(opt) {
  emit('update:modelValue', opt.value)
  open.value = false
}
function onDocClick(e) {
  if (open.value && root.value && !root.value.contains(e.target)) open.value = false
}
onMounted(() => document.addEventListener('click', onDocClick))
onUnmounted(() => document.removeEventListener('click', onDocClick))
</script>
