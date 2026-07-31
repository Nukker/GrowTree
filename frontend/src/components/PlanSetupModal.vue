<template>
  <div class="modal-mask" @click.self="$emit('close')">
    <div class="modal">
      <h3>定制每日学习计划</h3>
      <p class="muted">给 <strong>{{ childName }}</strong> 选内容 + 每天学几条,系统按顺序推进。</p>

      <div v-if="loading" class="empty small">加载中…</div>
      <p v-else-if="!cats.length" class="empty small">内容库还在准备中,敬请期待</p>

      <template v-else>
        <div class="field">
          <label>学习内容(可多选)</label>
          <div class="cat-list">
            <label v-for="c in cats" :key="c.id" class="cat-item">
              <input type="checkbox" :value="c.id" v-model="selected" />
              <span class="emoji">{{ emojiOf(c.content_type) }}</span>
              <span class="cat-name">{{ c.name }}</span>
              <span class="cat-meta">{{ c.subject_name }} · {{ c.item_count }} 条</span>
            </label>
          </div>
        </div>

        <div class="field">
          <label>每日目标(条)</label>
          <input v-model.number="dailyCount" type="number" min="1" max="20" class="input" />
        </div>
      </template>

      <div class="row modal-actions">
        <button class="btn btn-sm" @click="$emit('close')">取消</button>
        <button
          class="btn btn-primary btn-sm"
          :disabled="saving || !selected.length"
          @click="save"
        >
          {{ saving ? '保存中…' : '保存' }}
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'

import { contentApi, planApi } from '@/api'

const props = defineProps({
  childId: { type: Number, required: true },
  childName: { type: String, default: '' },
  birthday: { type: String, default: null },
  // existing config when adjusting an existing plan
  initialConfig: { type: Object, default: null },
})
const emit = defineEmits(['close', 'saved'])

const EMOJI = {
  poem: '📜',
  character: '🈶',
  phonics: '🔤',
  word: '🍎',
  number_game: '🔢',
  encyclopedia: '🌍',
}
const emojiOf = (t) => EMOJI[t] || '📖'

const cats = ref([])
const loading = ref(false)
const saving = ref(false)
const selected = ref([])
const dailyCount = ref(3)

// Age (years) from birthday, for sensible UI defaults only.
function ageYears() {
  if (!props.birthday) return null
  const b = new Date(props.birthday)
  if (Number.isNaN(b.getTime())) return null
  const now = new Date()
  let a = now.getFullYear() - b.getFullYear()
  const m = now.getMonth() - b.getMonth()
  if (m < 0 || (m === 0 && now.getDate() < b.getDate())) a--
  return a
}

function applyDefaults() {
  const a = ageYears()
  if (a === null) {
    dailyCount.value = 3
    selected.value = cats.value.map((c) => c.id)
  } else if (a < 4) {
    dailyCount.value = 2
    const poem = cats.value.find((c) => c.content_type === 'poem')
    selected.value = poem ? [poem.id] : cats.value.slice(0, 1).map((c) => c.id)
  } else if (a <= 5) {
    dailyCount.value = 3
    selected.value = cats.value
      .filter((c) => ['poem', 'character'].includes(c.content_type))
      .map((c) => c.id)
  } else {
    dailyCount.value = 4
    selected.value = cats.value.map((c) => c.id)
  }
}

async function save() {
  if (!selected.value.length) return
  saving.value = true
  try {
    await planApi.save(props.childId, {
      category_ids: selected.value,
      daily_count: dailyCount.value || 1,
    })
    emit('saved')
  } catch (e) {
    alert(e.message)
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  loading.value = true
  try {
    cats.value = await contentApi.categories()
    if (props.initialConfig) {
      selected.value = [...(props.initialConfig.category_ids || [])]
      dailyCount.value = props.initialConfig.daily_count || 3
    } else {
      applyDefaults()
    }
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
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
  width: 86%;
  max-width: 360px;
  max-height: 82vh;
  overflow-y: auto;
}
.modal h3 {
  margin: 0 0 8px;
}
.field {
  margin: 14px 0;
}
.field > label {
  display: block;
  font-size: 13px;
  color: var(--gt-muted);
  margin-bottom: 6px;
}
.cat-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.cat-item {
  display: flex;
  align-items: center;
  gap: 8px;
  border: 1px solid var(--gt-border);
  border-radius: 10px;
  padding: 10px;
  cursor: pointer;
}
.cat-item .emoji {
  font-size: 20px;
}
.cat-name {
  font-weight: 600;
  color: var(--gt-text);
}
.cat-meta {
  margin-left: auto;
  font-size: 12px;
  color: var(--gt-muted);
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
