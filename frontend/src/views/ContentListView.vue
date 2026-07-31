<template>
  <div class="page">
    <div class="row header">
      <button class="btn btn-sm" @click="$router.back()">← 返回</button>
      <h2 class="page-title" style="margin: 0 0 0 8px">{{ title }}</h2>
    </div>

    <div v-if="loading" class="empty">加载中…</div>
    <p v-else-if="!units.length" class="empty">这个大类还没有内容</p>

    <div v-else class="list">
      <div v-for="u in units" :key="u.id" class="item" @click="open(u)">
        <span class="item-name">{{ u.name }}</span>
        <span class="arrow">›</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { contentApi } from '@/api'

const route = useRoute()
const router = useRouter()

const categoryId = Number(route.params.categoryId)
const title = computed(() => route.query.name || '内容列表')
const units = ref([])
const loading = ref(false)

function open(u) {
  router.push({ name: 'content-detail', params: { unitId: u.id } })
}

async function load() {
  loading.value = true
  try {
    units.value = await contentApi.units(categoryId)
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.header {
  margin-bottom: 12px;
  align-items: center;
}
.list {
  margin-top: 8px;
}
.item {
  display: flex;
  align-items: center;
  background: var(--gt-card, #fff);
  border: 1px solid var(--gt-border);
  border-radius: 10px;
  padding: 14px;
  margin-bottom: 8px;
  cursor: pointer;
}
.item:active {
  background: #f7f9f8;
}
.item-name {
  flex: 1;
  font-size: 16px;
  color: var(--gt-text);
}
.arrow {
  color: var(--gt-muted);
  font-size: 20px;
}
</style>
