<template>
  <div class="page">
    <div class="row header">
      <button class="btn btn-sm" @click="$router.back()">← 返回</button>
      <h2 class="page-title" style="margin: 0 0 0 8px">📚 内容库</h2>
    </div>

    <p class="muted">精选启蒙内容,点开浏览,学过了可一键记进 TA 的学习档案。</p>

    <div v-if="loading" class="empty">加载中…</div>
    <p v-else-if="!cats.length" class="empty">内容库还在准备中,敬请期待</p>

    <div v-else class="grid">
      <div
        v-for="c in cats"
        :key="c.id"
        class="cat-card"
        @click="open(c)"
      >
        <div class="emoji">{{ emojiOf(c.content_type) }}</div>
        <div class="name">{{ c.name }}</div>
        <div class="meta">{{ c.subject_name }} · {{ c.item_count }} 条</div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import { contentApi } from '@/api'

const router = useRouter()
const cats = ref([])
const loading = ref(false)

const EMOJI = {
  poem: '📜',
  character: '🈶',
  phonics: '🔤',
  word: '🍎',
  number_game: '🔢',
  encyclopedia: '🌍',
}
const emojiOf = (t) => EMOJI[t] || '📖'

function open(c) {
  router.push({ name: 'content-list', params: { categoryId: c.id }, query: { name: c.name } })
}

async function load() {
  loading.value = true
  try {
    cats.value = await contentApi.categories()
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
.grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
  margin-top: 12px;
}
.cat-card {
  background: var(--gt-card, #fff);
  border: 1px solid var(--gt-border);
  border-radius: 12px;
  padding: 18px 14px;
  text-align: center;
  cursor: pointer;
  transition: transform 0.1s, box-shadow 0.1s;
}
.cat-card:active {
  transform: scale(0.97);
}
.cat-card .emoji {
  font-size: 34px;
}
.cat-card .name {
  font-size: 16px;
  font-weight: 700;
  margin-top: 6px;
  color: var(--gt-text);
}
.cat-card .meta {
  font-size: 12px;
  color: var(--gt-muted);
  margin-top: 4px;
}
</style>
