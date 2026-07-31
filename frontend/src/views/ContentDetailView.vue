<template>
  <div class="page">
    <div class="row header">
      <button class="btn btn-sm" @click="$router.back()">← 返回</button>
      <h2 class="page-title" style="margin: 0 0 0 8px">{{ detail?.name || '内容详情' }}</h2>
    </div>

    <div v-if="loading" class="empty">加载中…</div>

    <template v-else-if="detail">
      <!-- 古诗 -->
      <div v-if="type === 'poem'" class="card content">
        <div class="poem-meta">{{ b.dynasty }} · {{ b.author }}</div>
        <p class="poem-body">{{ b.content }}</p>
        <p v-if="b.note" class="note">💡 {{ b.note }}</p>
      </div>

      <!-- 生字 -->
      <div v-else-if="type === 'character'" class="card content">
        <div class="big-char">{{ b.char }}</div>
        <div class="char-line">拼音:<strong>{{ b.pinyin }}</strong></div>
        <div class="char-line">笔画:{{ b.strokes }} · 部首:{{ b.radical }}</div>
        <div v-if="b.words?.length" class="char-line">组词:{{ b.words.join('、') }}</div>
        <p v-if="b.sentence" class="note">例句:{{ b.sentence }}</p>
      </div>

      <!-- 自然拼读 -->
      <div v-else-if="type === 'phonics'" class="card content">
        <div class="big-char">{{ b.letter }}</div>
        <div class="char-line">发音:<strong>{{ b.sound }}</strong></div>
        <div v-if="b.examples?.length" class="char-line">例词:{{ b.examples.join(', ') }}</div>
        <p v-if="b.tip" class="note">💡 {{ b.tip }}</p>
      </div>

      <!-- 单词 -->
      <div v-else-if="type === 'word'" class="card content">
        <div class="big-word">{{ b.word }}</div>
        <div class="char-line">{{ b.phonetic }}</div>
        <div class="char-line">释义:<strong>{{ b.meaning }}</strong></div>
        <div v-if="b.category" class="char-line">分类:{{ b.category }}</div>
        <p v-if="b.example" class="note">例句:{{ b.example }}</p>
      </div>

      <!-- 数字游戏 -->
      <div v-else-if="type === 'number_game'" class="card content">
        <div class="char-line">目标:<strong>{{ b.goal }}</strong></div>
        <div v-if="b.material" class="char-line">材料:{{ b.material }}</div>
        <ol v-if="b.steps?.length" class="steps">
          <li v-for="(s, i) in b.steps" :key="i">{{ s }}</li>
        </ol>
      </div>

      <!-- 百科知识 -->
      <div v-else-if="type === 'encyclopedia'" class="card content">
        <p class="enc-answer">{{ b.answer }}</p>
        <div v-if="b.tags?.length" class="row tags">
          <span v-for="t in b.tags" :key="t" class="pill">{{ t }}</span>
        </div>
      </div>

      <!-- fallback -->
      <div v-else class="card content">
        <pre class="raw">{{ b }}</pre>
      </div>

      <button class="btn btn-primary learned" @click="openModal">✅ 学过了</button>
    </template>

    <!-- duration modal -->
    <div v-if="showModal" class="modal-mask" @click.self="showModal = false">
      <div class="modal">
        <h3>记一条学习</h3>
        <p v-if="!childStore.currentId" class="empty small">
          还没选孩子,请先去「我的」选择当前孩子
        </p>
        <template v-else>
          <p class="muted">给 <strong>{{ childStore.current?.name }}</strong> 记录学习「{{ detail.name }}」</p>
          <div class="field">
            <label>学习时长(分钟)</label>
            <input v-model.number="durationMin" type="number" min="1" class="input" />
          </div>
          <div class="field">
            <label>掌握程度</label>
            <select v-model="mastery" class="input">
              <option value="good">好</option>
              <option value="normal">一般</option>
              <option value="review">需复习</option>
            </select>
          </div>
        </template>
        <div class="row modal-actions">
          <button class="btn btn-sm" @click="showModal = false">取消</button>
          <button
            class="btn btn-primary btn-sm"
            :disabled="!childStore.currentId || saving"
            @click="save"
          >
            {{ saving ? '保存中…' : '保存' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'

import { contentApi, recordApi } from '@/api'
import { useChildStore } from '@/stores/child'

const route = useRoute()
const childStore = useChildStore()

const unitId = Number(route.params.unitId)
const detail = ref(null)
const loading = ref(false)

const type = computed(() => detail.value?.content_type)
const b = computed(() => detail.value?.body || {})

const showModal = ref(false)
const durationMin = ref(10) // 预填 10 分钟
const mastery = ref('normal')
const saving = ref(false)

function openModal() {
  durationMin.value = 10
  mastery.value = 'normal'
  showModal.value = true
}

function todayIso() {
  const d = new Date()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${d.getFullYear()}-${m}-${day}`
}

async function save() {
  if (!childStore.currentId) return
  saving.value = true
  try {
    await recordApi.create({
      child_id: childStore.currentId,
      category_id: detail.value.category_id,
      unit_id: detail.value.unit_id,
      learn_date: todayIso(),
      duration_min: durationMin.value || 1,
      mastery: mastery.value,
    })
    showModal.value = false
    alert('已记进学习档案 ✅')
  } catch (e) {
    alert(e.message)
  } finally {
    saving.value = false
  }
}

async function load() {
  loading.value = true
  try {
    detail.value = await contentApi.detail(unitId)
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  if (!childStore.children.length) await childStore.fetchChildren()
  await load()
})
</script>

<style scoped>
.header {
  margin-bottom: 12px;
  align-items: center;
}
.content {
  text-align: center;
}
.poem-meta {
  color: var(--gt-muted);
  font-size: 14px;
  margin-bottom: 12px;
}
.poem-body {
  font-size: 18px;
  line-height: 2;
  color: var(--gt-text);
}
.big-char {
  font-size: 72px;
  font-weight: 700;
  color: var(--gt-green-dark, #2d7a46);
  margin-bottom: 8px;
}
.big-word {
  font-size: 40px;
  font-weight: 700;
  color: var(--gt-green-dark, #2d7a46);
}
.char-line {
  font-size: 16px;
  margin: 6px 0;
  color: var(--gt-text);
}
.note {
  margin-top: 14px;
  padding: 10px;
  background: #f0f7f2;
  border-radius: 8px;
  font-size: 14px;
  color: #52606d;
  text-align: left;
}
.enc-answer {
  font-size: 16px;
  line-height: 1.8;
  text-align: left;
  color: var(--gt-text);
}
.steps {
  text-align: left;
  padding-left: 20px;
  line-height: 1.9;
}
.tags {
  gap: 6px;
  margin-top: 12px;
  justify-content: center;
}
.raw {
  text-align: left;
  white-space: pre-wrap;
  word-break: break-all;
  font-size: 13px;
}
.learned {
  width: 100%;
  margin-top: 20px;
  padding: 14px;
  font-size: 16px;
}
.modal-mask {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.4);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 50;
}
.modal {
  background: #fff;
  border-radius: 14px;
  padding: 20px;
  width: 82%;
  max-width: 340px;
}
.modal h3 {
  margin: 0 0 12px;
}
.field {
  margin: 12px 0;
}
.field label {
  display: block;
  font-size: 13px;
  color: var(--gt-muted);
  margin-bottom: 4px;
}
.modal-actions {
  gap: 10px;
  justify-content: flex-end;
  margin-top: 16px;
}
.small {
  font-size: 13px;
}
</style>
