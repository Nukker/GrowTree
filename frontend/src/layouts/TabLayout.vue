<template>
  <div class="tab-layout">
    <router-view />

    <nav class="tabbar">
      <router-link to="/" class="tab" :class="{ active: isActive('home') }">
        <span class="icon">🏠</span><span class="label">首页</span>
      </router-link>
      <router-link to="/timeline" class="tab" :class="{ active: isActive('timeline') }">
        <span class="icon">📅</span><span class="label">时间线</span>
      </router-link>
      <router-link to="/catalog" class="tab" :class="{ active: isActive('catalog') }">
        <span class="icon">📚</span><span class="label">类目</span>
      </router-link>
      <router-link to="/me" class="tab" :class="{ active: isActive('me') }">
        <span class="icon">👤</span><span class="label">我的</span>
      </router-link>
    </nav>
  </div>
</template>

<script setup>
import { onMounted } from 'vue'
import { useRoute } from 'vue-router'

import { useAuthStore } from '@/stores/auth'
import { useChildStore } from '@/stores/child'

const route = useRoute()
const authStore = useAuthStore()
const childStore = useChildStore()

const isActive = (name) => route.name === name

onMounted(async () => {
  // Warm up session + children once the authenticated shell mounts.
  try {
    if (!authStore.parent) await authStore.fetchMe()
    await childStore.fetchChildren()
  } catch (e) {
    // 401 handling in the axios interceptor will redirect if needed.
  }
})
</script>

<style scoped>
.tabbar {
  position: fixed;
  bottom: 0;
  left: 0;
  right: 0;
  height: calc(var(--gt-tabbar-h) + env(safe-area-inset-bottom));
  padding-bottom: env(safe-area-inset-bottom);
  background: #fff;
  border-top: 1px solid var(--gt-border);
  display: flex;
  z-index: 50;
}
.tab {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-decoration: none;
  color: var(--gt-muted);
  font-size: 11px;
  gap: 2px;
}
.tab.active {
  color: var(--gt-green);
}
.icon {
  font-size: 20px;
}
</style>
