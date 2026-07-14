import { createRouter, createWebHistory } from 'vue-router'
import { auth, loadUser } from '../store/auth'

const routes = [
  { path: '/login', name: 'login', component: () => import('../views/Login.vue'), meta: { public: true, title: '登录' } },
  {
    path: '/',
    component: () => import('../layouts/MainLayout.vue'),
    redirect: '/dashboard',
    children: [
      { path: 'dashboard', name: 'dashboard', component: () => import('../views/Dashboard.vue'), meta: { title: '工作台概览' } },
      { path: 'tasks', name: 'tasks', component: () => import('../views/Tasks.vue'), meta: { title: '开发任务管理' } },
      { path: 'logs', name: 'logs', component: () => import('../views/Logs.vue'), meta: { title: '操作日志' } },
      { path: 'weekly', name: 'weekly', component: () => import('../views/Weekly.vue'), meta: { title: '周报管理' } },
      { path: 'settings', name: 'settings', component: () => import('../views/Settings.vue'), meta: { title: '系统设置' } },
      { path: 'report', name: 'report', component: () => import('../views/Report.vue'), meta: { title: '转正报告' } }
    ]
  },
  { path: '/:pathMatch(.*)*', redirect: '/tasks' }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach(async (to) => {
  if (!auth.loaded) {
    await loadUser()
  }
  if (to.meta.public) {
    return auth.user ? { path: '/tasks' } : true
  }
  if (!auth.user) {
    return { path: '/login' }
  }
  return true
})

export default router
