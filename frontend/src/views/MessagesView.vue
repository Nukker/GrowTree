<template>
  <div class="page">
    <div class="row header">
      <button class="btn btn-sm" @click="$router.back()">← 返回</button>
      <h2 class="page-title" style="margin: 0 0 0 8px">📬 消息</h2>
      <div class="spacer"></div>
      <button v-if="items.length" class="btn btn-sm" @click="readAll">全部已读</button>
    </div>

    <div v-if="loading" class="empty">加载中…</div>
    <div v-else-if="!items.length" class="empty">还没有消息</div>

    <div v-else>
      <div
        v-for="m in items"
        :key="m.id"
        class="card msg"
        :class="{ unread: !m.is_read }"
        @click="open(m)"
      >
        <div class="row">
          <span v-if="!m.is_read" class="dot"></span>
          <strong>{{ m.title }}</strong>
          <div class="spacer"></div>
          <span class="muted time">{{ formatTime(m.created_at) }}</span>
        </div>
        <div v-if="m.content" class="content muted">{{ m.content }}</div>
      </div>
      <p v-if="items.length < total" class="muted" style="text-align: center">
        <button class="btn btn-sm" @click="loadMore">加载更多（{{ items.length }}/{{ total }}）</button>
      </p>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'

import { notifyApi } from '@/api'

const items = ref([])
const total = ref(0)
const page = ref(1)
const loading = ref(false)

const formatTime = (iso) => (iso ? iso.replace('T', ' ').slice(0, 16) : '')

async function fetchPage() {
  loading.value = true
  try {
    const data = await notifyApi.messages({ page: page.value, page_size: 20 })
    items.value = page.value === 1 ? data.items : [...items.value, ...data.items]
    total.value = data.total
  } finally {
    loading.value = false
  }
}

async function loadMore() {
  page.value += 1
  await fetchPage()
}

async function open(m) {
  if (m.is_read) return
  try {
    await notifyApi.markRead(m.id)
    m.is_read = true
  } catch (e) {
    // non-fatal
  }
}

async function readAll() {
  await notifyApi.markAllRead()
  items.value.forEach((m) => (m.is_read = true))
}

onMounted(async () => {
  page.value = 1
  await fetchPage()
})
</script>

<style scoped>
.header {
  margin-bottom: 12px;
  align-items: center;
}
.msg {
  cursor: pointer;
}
.msg.unread {
  border-left: 3px solid var(--gt-green);
}
.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--gt-danger);
  display: inline-block;
  margin-right: 6px;
}
.time {
  font-size: 12px;
}
.content {
  margin-top: 6px;
  font-size: 14px;
}
</style>
