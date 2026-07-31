<template>
  <div class="page">
    <div class="row header">
      <h2 class="page-title" style="margin: 0">🌱 总览</h2>
      <div class="spacer"></div>
      <select
        v-if="childStore.children.length"
        :value="childStore.currentId"
        class="child-select"
        @change="onSwitchChild"
      >
        <option v-for="c in childStore.children" :key="c.id" :value="c.id">{{ c.name }}</option>
      </select>
    </div>

    <div v-if="!childStore.children.length" class="empty">
      还没有孩子。<router-link to="/me">去添加一个 →</router-link>
    </div>

    <template v-else>
      <!-- 今日计划区(置顶) -->
      <div v-if="planLoading" class="empty">加载中…</div>

      <div v-else-if="!plan.configured" class="card plan-guide" @click="openSetup">
        <div class="plan-guide-emoji">📅</div>
        <div class="plan-guide-text">
          <div class="plan-guide-title">为 TA 定制每日学习计划</div>
          <div class="plan-guide-sub">选古诗、生字…每天学几条,系统帮你安排</div>
        </div>
        <button class="btn btn-primary btn-sm">立即定制</button>
      </div>

      <div v-else class="card plan-card">
        <div class="row plan-head">
          <strong>今日计划 {{ plan.done_count }}/{{ plan.total }}</strong>
          <div class="spacer"></div>
          <button class="btn btn-sm" @click="openSetup">调整计划</button>
        </div>

        <p v-if="!plan.items.length" class="all-done">
          🎉 计划内容已全部学完!<router-link to="/content">去内容库看更多 →</router-link>
        </p>

        <div v-else class="plan-items">
          <div
            v-for="it in plan.items"
            :key="it.unit_id"
            class="plan-item"
            :class="{ done: it.done }"
            @click="openItem(it)"
          >
            <span class="pi-emoji">{{ emojiOf(it.content_type) }}</span>
            <span class="pi-name">{{ it.name }}</span>
            <span class="pi-cat">{{ it.category_name }}</span>
            <span class="pi-status">{{ it.done ? '✓' : '○' }}</span>
          </div>
        </div>
      </div>

      <!-- 在学大类区 -->
      <div v-if="loading" class="empty">加载中…</div>

      <div v-else-if="!groups.length" class="empty">
        当前孩子还没有在学的大类。<router-link to="/catalog">去类目里勾选 →</router-link>
      </div>

      <div v-for="g in groups" v-else :key="g.subject_id" class="subject-group">
        <div class="subject-name">{{ g.subject_name }}</div>
        <div
          v-for="cat in g.categories"
          :key="cat.category_id"
          class="card cat-card"
          @click="openRecord(cat)"
        >
          <div class="row">
            <strong>{{ cat.category_name }}</strong>
            <div class="spacer"></div>
            <span v-if="cat.completion_percent !== null" class="pill green">
              {{ cat.completion_percent }}%
            </span>
          </div>
          <div class="meta muted">
            <span>累计 {{ cat.total_minutes }} 分钟</span>
            <span v-if="cat.recent_learn_date">· 最近 {{ cat.recent_learn_date }}</span>
            <span v-else>· 还没记录</span>
          </div>
          <div v-if="cat.completion_percent !== null" class="progress-bar">
            <div class="progress-fill" :style="{ width: cat.completion_percent + '%' }"></div>
          </div>
          <div class="tap-hint">点击卡片快速打卡 →</div>
        </div>
      </div>
    </template>

    <QuickRecordModal
      v-if="recording"
      :child-id="childStore.currentId"
      :category="recording"
      @close="recording = null"
      @saved="onSaved"
    />

    <PlanSetupModal
      v-if="showSetup"
      :child-id="childStore.currentId"
      :child-name="childStore.current?.name || ''"
      :birthday="childStore.current?.birthday || null"
      :initial-config="plan.config"
      @close="showSetup = false"
      @saved="onPlanSaved"
    />
  </div>
</template>

<script setup>
import { onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'

import { planApi, recordApi } from '@/api'
import PlanSetupModal from '@/components/PlanSetupModal.vue'
import QuickRecordModal from '@/components/QuickRecordModal.vue'
import { useChildStore } from '@/stores/child'

const router = useRouter()
const childStore = useChildStore()

const groups = ref([])
const loading = ref(false)
const recording = ref(null)

const plan = ref({ configured: false, config: null, items: [], done_count: 0, total: 0 })
const planLoading = ref(false)
const showSetup = ref(false)

const EMOJI = {
  poem: '📜',
  character: '🈶',
  phonics: '🔤',
  word: '🍎',
  number_game: '🔢',
  encyclopedia: '🌍',
}
const emojiOf = (t) => EMOJI[t] || '📖'

async function loadPlan() {
  if (!childStore.currentId) {
    plan.value = { configured: false, config: null, items: [], done_count: 0, total: 0 }
    return
  }
  planLoading.value = true
  try {
    plan.value = await planApi.today(childStore.currentId)
  } catch (e) {
    plan.value = { configured: false, config: null, items: [], done_count: 0, total: 0 }
  } finally {
    planLoading.value = false
  }
}

function openSetup() {
  showSetup.value = true
}

async function onPlanSaved() {
  showSetup.value = false
  await loadPlan()
}

function openItem(it) {
  router.push({ name: 'content-detail', params: { unitId: it.unit_id } })
}

async function loadOverview() {
  if (!childStore.currentId) {
    groups.value = []
    return
  }
  loading.value = true
  try {
    groups.value = await recordApi.overview(childStore.currentId)
  } catch (e) {
    groups.value = []
  } finally {
    loading.value = false
  }
}

function onSwitchChild(e) {
  childStore.setCurrent(Number(e.target.value))
}

function openRecord(cat) {
  recording.value = cat
}

async function onSaved() {
  recording.value = null
  await Promise.all([loadOverview(), loadPlan()])
}

async function loadAll() {
  await Promise.all([loadOverview(), loadPlan()])
}

onMounted(loadAll)
watch(() => childStore.currentId, loadAll)
</script>

<style scoped>
.header {
  margin-bottom: 12px;
}
.child-select {
  border: 1px solid var(--gt-border);
  border-radius: var(--gt-radius);
  padding: 8px 10px;
  background: #fff;
  font-size: 14px;
}
.subject-name {
  font-size: 14px;
  font-weight: 700;
  color: var(--gt-muted);
  margin: 16px 0 8px;
}
.cat-card {
  cursor: pointer;
}
.meta {
  margin-top: 6px;
}
.meta span {
  margin-right: 4px;
}
.pill.green {
  background: #e8f5ee;
  color: var(--gt-green-dark);
}
.tap-hint {
  margin-top: 10px;
  font-size: 12px;
  color: var(--gt-green);
}

/* 今日计划 */
.plan-guide {
  display: flex;
  align-items: center;
  gap: 12px;
  background: linear-gradient(135deg, #e8f5ee, #f0f7f2);
  cursor: pointer;
}
.plan-guide-emoji {
  font-size: 30px;
}
.plan-guide-text {
  flex: 1;
}
.plan-guide-title {
  font-size: 16px;
  font-weight: 700;
  color: var(--gt-green-dark, #2d7a46);
}
.plan-guide-sub {
  font-size: 12px;
  color: var(--gt-muted);
  margin-top: 2px;
}
.plan-head {
  align-items: center;
}
.all-done {
  margin: 12px 0 0;
  font-size: 14px;
  color: var(--gt-text);
}
.plan-items {
  margin-top: 10px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.plan-item {
  display: flex;
  align-items: center;
  gap: 8px;
  border: 1px solid var(--gt-border);
  border-radius: 10px;
  padding: 10px 12px;
  cursor: pointer;
}
.plan-item:active {
  background: #f7f9f8;
}
.plan-item.done {
  background: #f0f7f2;
}
.pi-emoji {
  font-size: 20px;
}
.pi-name {
  font-weight: 600;
  color: var(--gt-text);
}
.plan-item.done .pi-name {
  color: var(--gt-muted);
  text-decoration: line-through;
}
.pi-cat {
  font-size: 12px;
  color: var(--gt-muted);
}
.pi-status {
  margin-left: auto;
  font-size: 16px;
  color: var(--gt-green);
}
</style>
