<template>
  <div class="page">
    <h2 class="page-title">📚 类目</h2>

    <div class="lib-entry" @click="$router.push({ name: 'content-library' })">
      <span class="lib-emoji">📚</span>
      <div class="lib-text">
        <div class="lib-title">内容库</div>
        <div class="lib-sub">精选古诗、生字…点开就能学</div>
      </div>
      <span class="lib-arrow">›</span>
    </div>

    <div class="row tabs">
      <button
        v-for="s in subjects"
        :key="s.id"
        class="subject-tab"
        :class="{ active: activeSubject === s.id }"
        @click="selectSubject(s.id)"
      >
        {{ s.name }}
      </button>
    </div>

    <p v-if="childStore.current" class="muted">
      当前孩子：<strong>{{ childStore.current.name }}</strong>，勾选即纳入 TA 的学习管理
    </p>
    <p v-else class="muted">未选择孩子，勾选功能不可用（可在「我的」里添加）</p>

    <div v-if="loading" class="empty">加载中…</div>

    <div v-else>
      <div v-for="cat in categories" :key="cat.id" class="card cat">
        <div class="row">
          <label class="row" style="flex: 1; cursor: pointer">
            <input
              type="checkbox"
              :checked="enrolledIds.has(cat.id)"
              :disabled="!childStore.currentId"
              @change="toggleEnroll(cat)"
            />
            <strong>{{ cat.name }}</strong>
            <span v-if="cat.scope === 'private'" class="pill">自建</span>
          </label>
          <button class="btn btn-sm" @click="toggleUnits(cat)">
            {{ expanded === cat.id ? '收起' : '目录' }}
          </button>
        </div>

        <div v-if="expanded === cat.id" class="units">
          <div v-if="!unitTree.length" class="muted" style="padding: 8px 0">
            还没有单元目录（没有目录也可以正常打卡记录）
          </div>
          <UnitNode v-for="u in unitTree" :key="u.id" :node="u" :depth="0" />

          <div class="row add-unit">
            <input v-model="newUnitName" class="input" placeholder="新增单元名，如 Level 1" />
            <button class="btn btn-primary btn-sm" @click="addUnit(cat)">添加</button>
          </div>
        </div>
      </div>

      <div class="card add-cat">
        <div class="row">
          <input v-model="newCatName" class="input" placeholder="新增自定义大类" />
          <button class="btn btn-primary btn-sm" @click="addCategory">添加</button>
        </div>
        <p class="muted">添加到「{{ subjectName(activeSubject) }}」下，仅自己可见</p>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, h, onMounted, ref, watch } from 'vue'

import { catalogApi, enrollmentApi } from '@/api'
import { useChildStore } from '@/stores/child'

const childStore = useChildStore()

const subjects = ref([])
const activeSubject = ref(null)
const categories = ref([])
const enrolledIds = ref(new Set())
const loading = ref(false)

const expanded = ref(null)
const unitTree = ref([])
const newUnitName = ref('')
const newCatName = ref('')

// Recursive presentational component for a unit node.
const UnitNode = {
  name: 'UnitNode',
  props: { node: Object, depth: Number },
  setup(props) {
    return () =>
      h('div', {}, [
        h(
          'div',
          { class: 'unit-row', style: { paddingLeft: props.depth * 16 + 'px' } },
          `• ${props.node.name}`,
        ),
        ...(props.node.children || []).map((c) =>
          h(UnitNode, { node: c, depth: props.depth + 1 }),
        ),
      ])
  },
}

const subjectName = (id) => subjects.value.find((s) => s.id === id)?.name || ''

async function loadSubjects() {
  subjects.value = await catalogApi.subjects()
  if (subjects.value.length) selectSubject(subjects.value[0].id)
}

async function selectSubject(id) {
  activeSubject.value = id
  expanded.value = null
  await loadCategories()
}

async function loadCategories() {
  loading.value = true
  try {
    categories.value = await catalogApi.categories(activeSubject.value)
    await loadEnrolled()
  } finally {
    loading.value = false
  }
}

async function loadEnrolled() {
  if (!childStore.currentId) {
    enrolledIds.value = new Set()
    return
  }
  const list = await enrollmentApi.list(childStore.currentId)
  enrolledIds.value = new Set(list.map((c) => c.id))
}

async function toggleEnroll(cat) {
  if (!childStore.currentId) return
  try {
    if (enrolledIds.value.has(cat.id)) {
      await enrollmentApi.unenroll(childStore.currentId, cat.id)
    } else {
      await enrollmentApi.enroll(childStore.currentId, cat.id)
    }
    await loadEnrolled()
  } catch (e) {
    alert(e.message)
  }
}

async function toggleUnits(cat) {
  if (expanded.value === cat.id) {
    expanded.value = null
    return
  }
  expanded.value = cat.id
  newUnitName.value = ''
  unitTree.value = await catalogApi.units(cat.id)
}

async function addUnit(cat) {
  if (!newUnitName.value.trim()) return
  try {
    await catalogApi.createUnit({ category_id: cat.id, name: newUnitName.value.trim() })
    newUnitName.value = ''
    unitTree.value = await catalogApi.units(cat.id)
  } catch (e) {
    alert(e.message)
  }
}

async function addCategory() {
  if (!newCatName.value.trim()) return
  try {
    await catalogApi.createCategory({
      subject_id: activeSubject.value,
      name: newCatName.value.trim(),
    })
    newCatName.value = ''
    await loadCategories()
  } catch (e) {
    alert(e.message)
  }
}

onMounted(loadSubjects)
watch(() => childStore.currentId, loadEnrolled)
</script>

<style scoped>
.lib-entry {
  display: flex;
  align-items: center;
  gap: 12px;
  background: linear-gradient(135deg, #e8f5ee, #f0f7f2);
  border: 1px solid var(--gt-border);
  border-radius: 12px;
  padding: 14px;
  margin-bottom: 14px;
  cursor: pointer;
}
.lib-entry:active {
  transform: scale(0.99);
}
.lib-emoji {
  font-size: 28px;
}
.lib-text {
  flex: 1;
}
.lib-title {
  font-size: 16px;
  font-weight: 700;
  color: var(--gt-green-dark, #2d7a46);
}
.lib-sub {
  font-size: 12px;
  color: var(--gt-muted);
  margin-top: 2px;
}
.lib-arrow {
  font-size: 22px;
  color: var(--gt-green-dark, #2d7a46);
}
.tabs {
  gap: 6px;
  margin-bottom: 12px;
  flex-wrap: wrap;
}
.subject-tab {
  border: 1px solid var(--gt-border);
  border-radius: 20px;
  padding: 6px 14px;
  background: #fff;
  color: var(--gt-text);
  font-size: 14px;
  cursor: pointer;
}
.subject-tab.active {
  background: var(--gt-green);
  color: #fff;
  border-color: var(--gt-green);
}
.units {
  margin-top: 10px;
  border-top: 1px solid var(--gt-border);
  padding-top: 10px;
}
.unit-row {
  padding: 4px 0;
  font-size: 14px;
}
.add-unit,
.add-cat .row {
  gap: 8px;
  margin-top: 10px;
}
.add-unit .input,
.add-cat .input {
  flex: 1;
}
</style>
