import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/login',
    name: 'login',
    component: () => import('@/views/LoginView.vue'),
    meta: { public: true },
  },
  {
    path: '/register',
    name: 'register',
    component: () => import('@/views/RegisterView.vue'),
    meta: { public: true },
  },
  {
    path: '/',
    component: () => import('@/layouts/TabLayout.vue'),
    children: [
      { path: '', name: 'home', component: () => import('@/views/HomeView.vue') },
      { path: 'timeline', name: 'timeline', component: () => import('@/views/TimelineView.vue') },
      { path: 'catalog', name: 'catalog', component: () => import('@/views/CatalogView.vue') },
      { path: 'me', name: 'me', component: () => import('@/views/MeView.vue') },
      { path: 'messages', name: 'messages', component: () => import('@/views/MessagesView.vue') },
      {
        path: 'notify-settings',
        name: 'notify-settings',
        component: () => import('@/views/NotifySettingsView.vue'),
      },
      { path: 'stats', name: 'stats', component: () => import('@/views/StatsView.vue') },
      {
        path: 'content',
        name: 'content-library',
        component: () => import('@/views/ContentLibraryView.vue'),
      },
      {
        path: 'content/category/:categoryId',
        name: 'content-list',
        component: () => import('@/views/ContentListView.vue'),
      },
      {
        path: 'content/unit/:unitId',
        name: 'content-detail',
        component: () => import('@/views/ContentDetailView.vue'),
      },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// Auth guard: public routes pass; everything else needs a token.
router.beforeEach((to) => {
  const token = localStorage.getItem('growtree_token')
  if (!to.meta.public && !token) {
    return { name: 'login' }
  }
  if (to.meta.public && token && (to.name === 'login' || to.name === 'register')) {
    return { name: 'home' }
  }
  return true
})

export default router
