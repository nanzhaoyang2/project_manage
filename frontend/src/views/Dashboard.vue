<template>
  <div class="page-wrap">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:18px;gap:12px;flex-wrap:wrap">
      <div>
        <h2 class="dash-title">工作台概览</h2>
        <p class="dash-sub">实时反映任务与周报的整体进展</p>
      </div>
      <button class="btn btn-primary btn-sm" @click="loadAll">
        <svg width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M21 12a9 9 0 1 1-3-6.7L21 8"/><path d="M21 3v5h-5"/></svg>
        刷新
      </button>
    </div>

    <!-- KPI 卡片 -->
    <div class="kpi-grid" v-if="data">
      <div class="kpi-card kpi-total" @click="gotoTasks()">
        <div class="kpi-value">{{ data.kpi.total }}</div>
        <div class="kpi-label">任务总数</div>
        <div class="kpi-foot">点击查看全部任务</div>
      </div>
      <div class="kpi-card" v-for="s in data.status_distribution" :key="s.status"
           :style="{ '--accent': s.color }" @click="gotoTasks(s.status)">
        <div class="kpi-dot" :style="{ background: s.color }"></div>
        <div class="kpi-value">{{ s.count }}</div>
        <div class="kpi-label">{{ s.name }}</div>
      </div>
      <div class="kpi-card kpi-week">
        <div class="kpi-week-row">
          <span class="kpi-week-num" style="color:var(--primary)">+{{ data.kpi.week_added }}</span>
          <span class="kpi-week-label">本周新增</span>
        </div>
        <div class="kpi-week-row">
          <span class="kpi-week-num" style="color:var(--success)">{{ data.kpi.week_completed }}</span>
          <span class="kpi-week-label">本周完成</span>
        </div>
      </div>
    </div>

    <!-- 图表面板 -->
    <div class="panel-grid" v-if="data">
      <!-- 状态分布 环形图 -->
      <div class="panel">
        <div class="panel-head">任务状态分布</div>
        <div class="donut-wrap">
          <svg viewBox="0 0 200 200" class="donut">
            <circle cx="100" cy="100" r="70" fill="none" stroke="var(--gray-100)" stroke-width="22"/>
            <circle v-for="(seg, i) in donutSegments" :key="i" cx="100" cy="100" r="70" fill="none"
                    :stroke="seg.color" stroke-width="22" stroke-linecap="butt"
                    :stroke-dasharray="seg.dash" :stroke-dashoffset="seg.offset"
                    transform="rotate(-90 100 100)"/>
            <text x="100" y="94" text-anchor="middle" class="donut-total">{{ data.kpi.total }}</text>
            <text x="100" y="114" text-anchor="middle" class="donut-cap">任务</text>
          </svg>
          <div class="donut-legend">
            <div class="legend-item" v-for="s in data.status_distribution" :key="s.status">
              <span class="legend-dot" :style="{ background: s.color }"></span>
              <span class="legend-name">{{ s.name }}</span>
              <span class="legend-val">{{ s.count }}</span>
            </div>
          </div>
        </div>
      </div>

      <!-- 项目分布 条形图 -->
      <div class="panel">
        <div class="panel-head">各项目任务数</div>
        <div class="bars">
          <div class="bar-row" v-for="p in data.project_distribution" :key="p.project">
            <div class="bar-label">{{ p.project }}</div>
            <div class="bar-track">
              <div class="bar-fill" :style="{ width: barPct(p.count) + '%', background: p.color }">
                <span class="bar-num">{{ p.count }}</span>
              </div>
            </div>
          </div>
          <div v-if="projectMax === 0" class="bars-empty">暂无项目任务数据</div>
        </div>
      </div>

      <!-- 趋势 折线/面积图 -->
      <div class="panel panel-full">
        <div class="panel-head">
          近 8 周趋势
          <span class="panel-legend">
            <span class="pl"><i style="background:var(--primary)"></i>新增</span>
            <span class="pl"><i style="background:var(--success)"></i>完成</span>
          </span>
        </div>
        <svg viewBox="0 0 560 210" class="trend" preserveAspectRatio="none">
          <line v-for="g in gridLines" :key="'g'+g" :x1="padL" :x2="560-padR" :y1="g" :y2="g" class="trend-grid"/>
          <path :d="addedArea" class="trend-area"/>
          <polyline :points="addedLine" class="trend-line" style="stroke:var(--primary)"/>
          <polyline :points="compLine" class="trend-line" style="stroke:var(--success)"/>
          <g v-for="(p, i) in trendPoints" :key="i">
            <circle :cx="p.x" :cy="p.yAdded" r="3.5" fill="var(--primary)"/>
            <circle :cx="p.x" :cy="p.yComp" r="3.5" fill="var(--success)"/>
            <text :x="p.x" :y="202" text-anchor="middle" class="trend-x">{{ p.week }}</text>
          </g>
        </svg>
      </div>
    </div>

    <!-- 本周任务动态 -->
    <div class="panel panel-full week-section" v-if="data">
      <div class="panel-head">本周任务</div>
      <div class="week-cols">
        <div class="week-col">
          <div class="week-col-head">
            <span class="week-badge add">+{{ data.kpi.week_added }}</span> 本周新增
          </div>
          <div class="week-list">
            <div class="week-item" v-for="t in data.week_added_tasks" :key="'a'+t.id" @click="gotoTasks()">
              <span class="wk-no" v-if="t.task_no">{{ t.task_no }}</span>
              <span class="wk-title">{{ t.title }}</span>
              <span class="wk-proj" :class="projTag(t.project)">{{ t.project || '—' }}</span>
              <span class="wk-time">{{ t.created_at }}</span>
            </div>
            <div v-if="!data.week_added_tasks.length" class="week-empty">本周暂无新增任务</div>
          </div>
        </div>
        <div class="week-col">
          <div class="week-col-head">
            <span class="week-badge done">{{ data.kpi.week_completed }}</span> 本周完成
          </div>
          <div class="week-list">
            <div class="week-item" v-for="t in data.week_completed_tasks" :key="'c'+t.id" @click="gotoTasks(4)">
              <span class="wk-no" v-if="t.task_no">{{ t.task_no }}</span>
              <span class="wk-title">{{ t.title }}</span>
              <span class="wk-proj" :class="projTag(t.project)">{{ t.project || '—' }}</span>
              <span class="wk-time">{{ t.updated_at }}</span>
            </div>
            <div v-if="!data.week_completed_tasks.length" class="week-empty">本周暂无完成任务</div>
          </div>
        </div>
      </div>
    </div>

    <!-- 底部：Redmine 状态 + 最近动态 -->
    <div class="bottom-grid" v-if="data">
      <div class="panel">
        <div class="panel-head">Redmine 集成</div>
        <div class="rm-state" v-if="data.redmine.configured">
          <span class="rm-dot" :class="data.redmine.has_cookie ? 'ok' : 'warn'"></span>
          <div>
            <div class="rm-title">{{ data.redmine.has_cookie ? '已配置' : '未填写 Cookie' }}</div>
            <div class="rm-sub">{{ data.redmine.base }}</div>
          </div>
        </div>
        <div class="rm-state" v-else>
          <span class="rm-dot warn"></span>
          <div>
            <div class="rm-title">尚未配置</div>
            <div class="rm-sub">到「系统设置」填写 Redmine Cookie</div>
          </div>
        </div>
        <router-link to="/settings" class="rm-link">前往设置 →</router-link>
      </div>

      <div class="panel">
        <div class="panel-head">最近动态</div>
        <div class="feed">
          <div class="feed-item" v-for="(r, i) in data.recent" :key="i">
            <span class="feed-tag" :class="feedCls(r.action)">{{ feedText(r.action) }}</span>
            <div class="feed-body">
              <div class="feed-detail">{{ r.detail || r.action }}</div>
              <div class="feed-meta">{{ r.operator || '系统' }} · {{ r.created_at }}</div>
            </div>
          </div>
          <div v-if="!data.recent.length" class="feed-empty">暂无操作记录</div>
        </div>
      </div>
    </div>

    <div v-if="!data && !loading" class="empty">
      <div class="empty-title">加载失败</div>
      <div class="empty-desc">请点击右上角刷新重试</div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api'

const router = useRouter()
const data = ref(null)
const loading = ref(false)

const R = 70
const C = 2 * Math.PI * R
const padL = 36, padR = 16, padT = 16, padB = 28
const W = 560, H = 210

async function loadAll() {
  loading.value = true
  try {
    data.value = await api.get('/api/dashboard/stats')
  } catch (e) {
    data.value = null
  } finally {
    loading.value = false
  }
}

function gotoTasks(status) {
  router.push(status ? { path: '/tasks', query: { status } } : { path: '/tasks' })
}

function projTag(p) {
  return { CRM: 'tag-crm', LMS: 'tag-lms', PSM: 'tag-psm' }[p] || 'tag-lms'
}

// ---- 环形图 ----
const donutSegments = computed(() => {
  const dist = data.value?.status_distribution || []
  const total = dist.reduce((s, d) => s + d.count, 0)
  let acc = 0
  return dist.map(d => {
    const frac = total > 0 ? d.count / total : 0
    const seg = {
      color: d.color,
      dash: `${frac * C} ${C - frac * C}`,
      offset: -acc * C,
    }
    acc += frac
    return seg
  })
})

// ---- 项目条形图 ----
const projectMax = computed(() =>
  Math.max(0, ...(data.value?.project_distribution || []).map(p => p.count))
)
function barPct(c) {
  return projectMax.value > 0 ? Math.round((c / projectMax.value) * 100) : 0
}

// ---- 趋势图 ----
const maxV = computed(() =>
  Math.max(1, ...(data.value?.trend || []).flatMap(t => [t.added, t.completed]))
)
const trendPoints = computed(() => {
  const t = data.value?.trend || []
  const n = t.length
  return t.map((row, i) => {
    const x = padL + (n <= 1 ? 0 : (i * (W - padL - padR)) / (n - 1))
    const yAdded = H - padB - (row.added / maxV.value) * (H - padT - padB)
    const yComp = H - padB - (row.completed / maxV.value) * (H - padT - padB)
    return { x, yAdded, yComp, ...row }
  })
})
const addedLine = computed(() => trendPoints.value.map(p => `${p.x},${p.yAdded}`).join(' '))
const compLine = computed(() => trendPoints.value.map(p => `${p.x},${p.yComp}`).join(' '))
const addedArea = computed(() => {
  const pts = trendPoints.value
  if (!pts.length) return ''
  const base = H - padB
  return `M ${pts[0].x},${base} ` + pts.map(p => `L ${p.x},${p.yAdded}`).join(' ') + ` L ${pts[pts.length - 1].x},${base} Z`
})
const gridLines = computed(() => {
  const lines = []
  for (let i = 0; i <= 3; i++) {
    lines.push(padT + (i * (H - padT - padB)) / 3)
  }
  return lines
})

// ---- 动态标签 ----
function feedCls(action) {
  if (action.includes('delete')) return 't-del'
  if (action.includes('create') || action.includes('import')) return 't-add'
  if (action.includes('weekly')) return 't-week'
  return 't-upd'
}
function feedText(action) {
  if (action.includes('delete')) return '删除'
  if (action.includes('create')) return '新建'
  if (action.includes('import')) return '导入'
  if (action.includes('weekly')) return '周报'
  if (action.includes('patch')) return '修改'
  if (action.includes('update')) return '更新'
  if (action.includes('login')) return '登录'
  if (action.includes('logout')) return '登出'
  return action
}

onMounted(loadAll)
</script>

<style scoped>
.dash-title { font-size: 18px; font-weight: 700; color: var(--gray-900); letter-spacing: -0.3px; }
.dash-sub { font-size: 13px; color: var(--gray-400); margin-top: 2px; }

/* KPI */
.kpi-grid { display: grid; grid-template-columns: repeat(6, 1fr); gap: 12px; margin-bottom: 16px; }
.kpi-card {
  background: #fff; border: 1px solid var(--gray-200); border-radius: var(--radius);
  padding: 16px 18px; cursor: pointer; transition: all .2s; position: relative; overflow: hidden;
}
.kpi-card::before {
  content: ''; position: absolute; left: 0; top: 0; bottom: 0; width: 3px;
  background: var(--accent, transparent); opacity: .85;
}
.kpi-card:hover { box-shadow: var(--shadow-md); transform: translateY(-2px); border-color: var(--gray-300); }
.kpi-total { grid-column: span 1; }
.kpi-total .kpi-value { font-size: 30px; }
.kpi-value { font-size: 24px; font-weight: 700; color: var(--gray-900); letter-spacing: -0.5px; line-height: 1.1; }
.kpi-label { font-size: 12.5px; color: var(--gray-500); margin-top: 4px; font-weight: 500; }
.kpi-dot { width: 9px; height: 9px; border-radius: 50%; margin-bottom: 8px; }
.kpi-foot { font-size: 11px; color: var(--gray-400); margin-top: 8px; }
.kpi-week { display: flex; flex-direction: column; justify-content: center; gap: 10px; cursor: default; }
.kpi-week:hover { transform: none; box-shadow: var(--shadow); }
.kpi-week-row { display: flex; align-items: baseline; gap: 8px; }
.kpi-week-num { font-size: 20px; font-weight: 700; letter-spacing: -0.4px; }
.kpi-week-label { font-size: 12px; color: var(--gray-500); }

/* Panels */
.panel-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-bottom: 14px; }
.panel-full { grid-column: 1 / -1; }
.panel { background: #fff; border: 1px solid var(--gray-200); border-radius: var(--radius-lg); padding: 18px 20px; box-shadow: var(--shadow-sm); }
.panel-head { font-size: 14px; font-weight: 700; color: var(--gray-800); margin-bottom: 14px; display: flex; align-items: center; justify-content: space-between; }
.panel-legend { display: flex; gap: 14px; font-size: 12px; color: var(--gray-500); font-weight: 500; }
.panel-legend .pl { display: inline-flex; align-items: center; gap: 5px; }
.panel-legend .pl i { width: 10px; height: 3px; border-radius: 2px; display: inline-block; }

/* Donut */
.donut-wrap { display: flex; align-items: center; gap: 22px; }
.donut { width: 160px; height: 160px; flex-shrink: 0; }
.donut-total { font-size: 30px; font-weight: 700; fill: var(--gray-900); }
.donut-cap { font-size: 12px; fill: var(--gray-400); }
.donut-legend { flex: 1; display: flex; flex-direction: column; gap: 9px; }
.legend-item { display: flex; align-items: center; gap: 8px; font-size: 13px; }
.legend-dot { width: 9px; height: 9px; border-radius: 50%; flex-shrink: 0; }
.legend-name { color: var(--gray-600); }
.legend-val { margin-left: auto; font-weight: 700; color: var(--gray-900); }

/* Bars */
.bars { display: flex; flex-direction: column; gap: 16px; padding-top: 4px; }
.bar-row { display: flex; align-items: center; gap: 12px; }
.bar-label { width: 46px; font-size: 13px; font-weight: 600; color: var(--gray-700); flex-shrink: 0; }
.bar-track { flex: 1; background: var(--gray-100); border-radius: 8px; height: 26px; overflow: hidden; }
.bar-fill { height: 100%; border-radius: 8px; min-width: 26px; display: flex; align-items: center; justify-content: flex-end; padding-right: 9px; transition: width .5s cubic-bezier(.4,0,.2,1); }
.bar-num { font-size: 12px; font-weight: 700; color: #fff; }
.bars-empty { color: var(--gray-400); font-size: 13px; text-align: center; padding: 20px 0; }

/* Trend */
.trend { width: 100%; height: 210px; }
.trend-grid { stroke: var(--gray-100); stroke-width: 1; }
.trend-line { fill: none; stroke-width: 2.5; stroke-linejoin: round; stroke-linecap: round; }
.trend-area { fill: rgba(99,102,241,.10); }
.trend-x { font-size: 10px; fill: var(--gray-400); }

/* Bottom */
.bottom-grid { display: grid; grid-template-columns: 1fr 2fr; gap: 14px; }
.rm-state { display: flex; align-items: center; gap: 12px; }
.rm-dot { width: 11px; height: 11px; border-radius: 50%; flex-shrink: 0; }
.rm-dot.ok { background: var(--success); box-shadow: 0 0 0 4px rgba(16,185,129,.15); }
.rm-dot.warn { background: var(--warning); box-shadow: 0 0 0 4px rgba(245,158,11,.15); }
.rm-title { font-size: 14px; font-weight: 700; color: var(--gray-900); }
.rm-sub { font-size: 12px; color: var(--gray-400); margin-top: 2px; word-break: break-all; }
.rm-link { display: inline-block; margin-top: 14px; font-size: 13px; font-weight: 600; color: var(--primary); text-decoration: none; }
.rm-link:hover { text-decoration: underline; }

.feed { display: flex; flex-direction: column; gap: 2px; }
.feed-item { display: flex; gap: 12px; padding: 10px 0; border-bottom: 1px solid var(--gray-100); }
.feed-item:last-child { border-bottom: none; }
.feed-tag { flex-shrink: 0; align-self: flex-start; font-size: 11px; font-weight: 600; padding: 3px 9px; border-radius: 6px; height: fit-content; }
.t-add { background: #eef2ff; color: #4f46e5; }
.t-upd { background: #ecfeff; color: #0e7490; }
.t-del { background: #fef2f2; color: #b91c1c; }
.t-week { background: #f0fdf4; color: #15803d; }
.feed-body { flex: 1; min-width: 0; }
.feed-detail { font-size: 13.5px; color: var(--gray-800); line-height: 1.5; word-break: break-word; }
.feed-meta { font-size: 11.5px; color: var(--gray-400); margin-top: 3px; }
.feed-empty { color: var(--gray-400); font-size: 13px; text-align: center; padding: 24px 0; }

@media (max-width: 900px) {
  .kpi-grid { grid-template-columns: repeat(3, 1fr); }
  .panel-grid, .bottom-grid { grid-template-columns: 1fr; }
}

/* 本周任务 */
.week-cols { display: grid; grid-template-columns: 1fr 1fr; gap: 22px; }
.week-col-head { display: flex; align-items: center; gap: 9px; font-size: 13.5px; font-weight: 700; color: var(--gray-700); margin-bottom: 10px; }
.week-badge { font-size: 12px; font-weight: 700; padding: 2px 9px; border-radius: 999px; }
.week-badge.add { background: #eef2ff; color: #4f46e5; }
.week-badge.done { background: #f0fdf4; color: #15803d; }
.week-list { display: flex; flex-direction: column; gap: 4px; max-height: 320px; overflow-y: auto; }
.week-item { display: flex; align-items: center; gap: 10px; padding: 9px 10px; border-radius: 9px; cursor: pointer; transition: background .15s; }
.week-item:hover { background: var(--gray-50); }
.wk-no { font-family: 'SF Mono', 'Fira Code', monospace; font-size: 11px; color: var(--gray-400); font-weight: 600; flex-shrink: 0; }
.wk-title { flex: 1; min-width: 0; font-size: 13.5px; color: var(--gray-800); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.wk-proj { font-size: 11px; font-weight: 600; padding: 2px 9px; border-radius: 6px; flex-shrink: 0; }
.wk-time { font-size: 11px; color: var(--gray-400); white-space: nowrap; font-variant-numeric: tabular-nums; flex-shrink: 0; }
.week-empty { color: var(--gray-400); font-size: 13px; text-align: center; padding: 28px 0; }
@media (max-width: 700px) {
  .week-cols { grid-template-columns: 1fr; }
}
</style>
