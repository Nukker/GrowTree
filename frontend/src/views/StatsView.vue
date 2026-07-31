<template>
  <div class="page">
    <div class="row header">
      <button class="btn btn-sm" @click="$router.back()">← 返回</button>
      <h2 class="page-title" style="margin: 0 0 0 8px">📊 成长报告</h2>
    </div>

    <p v-if="!childStore.currentId" class="empty">请先在「我的」里选择一个孩子</p>

    <template v-else>
      <div class="row seg">
        <button
          v-for="opt in rangeOptions"
          :key="opt.days"
          class="btn btn-sm"
          :class="{ 'btn-primary': days === opt.days }"
          @click="setRange(opt.days)"
        >
          {{ opt.label }}
        </button>
      </div>

      <div v-if="loading" class="empty">加载中…</div>

      <template v-else-if="data">
        <!-- overview cards -->
        <div class="grid">
          <div class="stat-card">
            <div class="num">{{ data.overview.total_minutes }}</div>
            <div class="lbl">总时长(分钟)</div>
          </div>
          <div class="stat-card">
            <div class="num">{{ data.overview.active_days }}</div>
            <div class="lbl">学习天数</div>
          </div>
          <div class="stat-card">
            <div class="num">{{ data.overview.record_count }}</div>
            <div class="lbl">记录条数</div>
          </div>
          <div class="stat-card">
            <div class="num">{{ data.overview.avg_minutes_per_day }}</div>
            <div class="lbl">日均(分钟)</div>
          </div>
        </div>

        <!-- streak -->
        <div class="card streak">
          <div class="streak-item">
            <span class="fire">🔥</span>
            <div>
              <div class="num">{{ data.streak.current }} 天</div>
              <div class="lbl">当前连续打卡</div>
            </div>
          </div>
          <div class="divider"></div>
          <div class="streak-item">
            <span class="fire">🏆</span>
            <div>
              <div class="num">{{ data.streak.longest }} 天</div>
              <div class="lbl">历史最长</div>
            </div>
          </div>
        </div>

        <!-- daily trend bar chart -->
        <div class="card">
          <strong>每日时长趋势</strong>
          <div v-if="hasTrend" class="chart">
            <div v-for="(p, i) in data.daily_trend" :key="i" class="bar-col">
              <div class="bar-wrap">
                <div
                  class="bar"
                  :style="{ height: barHeight(p.minutes) }"
                  :title="`${p.date} · ${p.minutes} 分钟`"
                ></div>
              </div>
              <div class="bar-x">{{ shortDate(p.date) }}</div>
            </div>
          </div>
          <p v-else class="empty small">这段时间还没有记录</p>
        </div>

        <!-- subject distribution -->
        <div class="card">
          <strong>学科分布</strong>
          <p v-if="!data.subjects.length" class="empty small">暂无数据</p>
          <div v-for="s in data.subjects" :key="s.subject_id" class="subj-row">
            <div class="subj-head">
              <span>{{ s.subject_name }}</span>
              <div class="spacer"></div>
              <span class="muted">{{ s.minutes }} 分钟 · {{ s.percent }}%</span>
            </div>
            <div class="track">
              <div class="fill" :style="{ width: s.percent + '%' }"></div>
            </div>
          </div>
        </div>

        <!-- mastery -->
        <div class="card">
          <strong>掌握度分布</strong>
          <div class="row mastery">
            <span class="pill good">好 {{ data.mastery.good }}</span>
            <span class="pill normal">一般 {{ data.mastery.normal }}</span>
            <span class="pill review">需复习 {{ data.mastery.review }}</span>
          </div>
        </div>
      </template>
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'

import { recordApi } from '@/api'
import { useChildStore } from '@/stores/child'

const childStore = useChildStore()

const rangeOptions = [
  { days: 7, label: '近 7 天' },
  { days: 30, label: '近 30 天' },
  { days: 0, label: '全部' },
]
const days = ref(7)
const data = ref(null)
const loading = ref(false)

const maxMinutes = computed(() =>
  data.value ? Math.max(1, ...data.value.daily_trend.map((p) => p.minutes)) : 1,
)
const hasTrend = computed(
  () => data.value && data.value.daily_trend.some((p) => p.minutes > 0),
)

function barHeight(minutes) {
  const pct = Math.round((minutes / maxMinutes.value) * 100)
  return `${minutes > 0 ? Math.max(pct, 4) : 0}%`
}

function shortDate(iso) {
  // 2024-01-10 -> 1/10
  const [, m, d] = iso.split('-')
  return `${Number(m)}/${Number(d)}`
}

async function load() {
  if (!childStore.currentId) return
  loading.value = true
  try {
    data.value = await recordApi.stats(childStore.currentId, days.value)
  } finally {
    loading.value = false
  }
}

function setRange(d) {
  days.value = d
}

watch([days, () => childStore.currentId], load)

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
.seg {
  gap: 8px;
  margin-bottom: 12px;
}
.grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
  margin-bottom: 12px;
}
.stat-card {
  background: var(--gt-card, #fff);
  border: 1px solid var(--gt-border);
  border-radius: 12px;
  padding: 14px;
  text-align: center;
}
.stat-card .num {
  font-size: 24px;
  font-weight: 700;
  color: var(--gt-green-dark, #2d7a46);
}
.stat-card .lbl,
.streak .lbl {
  font-size: 12px;
  color: var(--gt-muted);
  margin-top: 4px;
}
.streak {
  display: flex;
  align-items: center;
}
.streak-item {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 10px;
  justify-content: center;
}
.streak .fire {
  font-size: 28px;
}
.streak .num {
  font-size: 20px;
  font-weight: 700;
}
.streak .divider {
  width: 1px;
  align-self: stretch;
  background: var(--gt-border);
}
.chart {
  display: flex;
  align-items: flex-end;
  gap: 3px;
  height: 120px;
  margin-top: 12px;
  overflow-x: auto;
}
.bar-col {
  flex: 1;
  min-width: 12px;
  display: flex;
  flex-direction: column;
  align-items: center;
  height: 100%;
}
.bar-wrap {
  flex: 1;
  width: 100%;
  display: flex;
  align-items: flex-end;
  justify-content: center;
}
.bar {
  width: 70%;
  min-height: 0;
  background: var(--gt-green, #4caf72);
  border-radius: 3px 3px 0 0;
  transition: height 0.2s;
}
.bar-x {
  font-size: 9px;
  color: var(--gt-muted);
  margin-top: 4px;
  white-space: nowrap;
  transform: scale(0.9);
}
.subj-row {
  margin-top: 12px;
}
.subj-head {
  display: flex;
  font-size: 14px;
  margin-bottom: 4px;
}
.track {
  height: 8px;
  background: var(--gt-border);
  border-radius: 4px;
  overflow: hidden;
}
.fill {
  height: 100%;
  background: var(--gt-green, #4caf72);
  border-radius: 4px;
  transition: width 0.3s;
}
.mastery {
  gap: 8px;
  margin-top: 12px;
}
.mastery .pill.good {
  background: #e8f5ee;
  color: var(--gt-green-dark, #2d7a46);
}
.mastery .pill.normal {
  background: #eef2f7;
  color: #52606d;
}
.mastery .pill.review {
  background: #fdECEC;
  color: var(--gt-danger, #d9534f);
}
.small {
  font-size: 13px;
}
</style>
