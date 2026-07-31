<template>
  <div class="page">
    <h2 class="page-title">📅 时间线</h2>

    <div v-if="!childStore.currentId" class="empty">请先在「我的」里添加并选择孩子</div>

    <template v-else>
      <div class="row filters">
        <select v-model="subjectFilter" class="select" @change="reload">
          <option :value="null">全部学科</option>
          <option v-for="s in subjects" :key="s.id" :value="s.id">{{ s.name }}</option>
        </select>
      </div>

      <div v-if="loading" class="empty">加载中…</div>
      <div v-else-if="!items.length" class="empty">还没有学习记录</div>

      <div v-else>
        <div v-for="r in items" :key="r.id" class="card rec">
          <div class="row">
            <span class="date">{{ r.learn_date }}</span>
            <div class="spacer"></div>
            <span class="pill" :class="masteryClass(r.mastery)">{{ masteryLabel(r.mastery) }}</span>
          </div>
          <div class="cat-line">
            {{ categoryName(r.category_id) }}
            <span class="muted">· {{ r.duration_min }} 分钟</span>
          </div>
          <div v-if="r.note" class="muted note">{{ r.note }}</div>
          <div class="row actions">
            <div class="spacer"></div>
            <button class="btn btn-sm" @click="edit(r)">编辑</button>
            <button class="btn btn-sm btn-danger" @click="remove(r)">删除</button>
          </div>
        </div>
        <p v-if="items.length < total" class="muted" style="text-align: center">
          <button class="btn btn-sm" @click="loadMore">加载更多（{{ items.length }}/{{ total }}）</button>
        </p>
      </div>
    </template>

    <QuickRecordModal
      v-if="editingRecord"
      :child-id="childStore.currentId"
      :category="editingCategory"
      :record="editingRecord"
      @close="editingRecord = null"
      @saved="onSaved"
    />
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'

import { catalogApi, recordApi } from '@/api'
import QuickRecordModal from '@/components/QuickRecordModal.vue'
import { useChildStore } from '@/stores/child'

const childStore = useChildStore()

const subjects = ref([])
const categoryMap = ref({}) // id -> name
const subjectFilter = ref(null)
const items = ref([])
const total = ref(0)
const page = ref(1)
const loading = ref(false)

const editingRecord = ref(null)
const editingCategory = computed(() =>
  editingRecord.value
    ? { category_id: editingRecord.value.category_id, name: categoryName(editingRecord.value.category_id) }
    : null,
)

const masteryLabel = (m) => ({ good: '好', normal: '一般', review: '需复习' })[m] || m
const masteryClass = (m) => ({ good: 'm-good', normal: 'm-normal', review: 'm-review' })[m]
const categoryName = (id) => categoryMap.value[id] || `#${id}`

async function loadReference() {
  subjects.value = await catalogApi.subjects()
  const cats = await catalogApi.categories()
  categoryMap.value = Object.fromEntries(cats.map((c) => [c.id, c.name]))
}

async function reload() {
  page.value = 1
  items.value = []
  await fetchPage()
}

async function fetchPage() {
  if (!childStore.currentId) return
  loading.value = true
  try {
    const params = { child_id: childStore.currentId, page: page.value, page_size: 20 }
    if (subjectFilter.value) params.subject_id = subjectFilter.value
    const data = await recordApi.list(params)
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

function edit(record) {
  editingRecord.value = record
}

async function remove(record) {
  if (!confirm('确定删除这条记录？')) return
  await recordApi.remove(record.id)
  await reload()
}

async function onSaved() {
  editingRecord.value = null
  await reload()
}

onMounted(async () => {
  await loadReference()
  await reload()
})
watch(() => childStore.currentId, reload)
</script>

<style scoped>
.filters {
  margin-bottom: 12px;
}
.date {
  font-weight: 600;
}
.cat-line {
  margin-top: 6px;
}
.note {
  margin-top: 6px;
}
.actions {
  margin-top: 8px;
}
.m-good {
  background: #e8f5ee;
  color: var(--gt-green-dark);
}
.m-normal {
  background: #eef1f0;
  color: var(--gt-muted);
}
.m-review {
  background: #fdeaea;
  color: var(--gt-danger);
}
</style>
