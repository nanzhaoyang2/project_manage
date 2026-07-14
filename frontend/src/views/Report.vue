<template>
  <div class="report-wrap">
    <iframe src="/report/index.html" class="report-frame" title="转正报告"></iframe>
  </div>
</template>

<script setup>
// 转正报告是一个独立的幻灯片页面（原 report/ 目录），直接通过 iframe 嵌入。
// 它复用同一套 /api 接口，经 Vite 代理携带登录态访问，无需额外改造。
</script>

<style scoped>
.report-wrap { position: absolute; inset: 0; background: #0f172a; }
.report-frame { width: 100%; height: 100%; border: none; background: #fff; }
</style>
