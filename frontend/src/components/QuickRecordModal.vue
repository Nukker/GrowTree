<template>
  <div class="modal-mask" @click.self="close">
    <div class="modal-sheet">
      <h3>{{ isEdit ? '编辑记录' : `打卡 · ${category?.category_name || category?.name}` }}</h3>

      <div class="field">
        <label>日期</label>
        <input v-model="form.learn_date" type="date" class="input" />
      </div>

      <div class="field" v-if="units.length">
        <label>单元（可选）</label>
        <select v-model="form.unit_id" class="select">
          <option :value="null">不指定</option>
          <option v-for="u in flatUnits" :key="u.id" :value="u.id">
            {{ u.label }}
          </option>
        </select>
      </div>

      <div class="field">
        <label>时长（分钟）</label>
        <input v-model.number="form.duration_min" type="number" min="0" class="input" />
      </div>

      <div class="field">
        <label>掌握程度</label>
        <div class="mastery-row">
          <button
            v-for="opt in masteryOptions"
            :key="opt.value"
            class="mastery-btn"
            :class="{ active: form.mastery === opt.value }"
            @click="form.mastery = opt.value"
          >
            {{ opt.label }}
          </button>
        </div>
      </div>

      <div class="field">
        <label>备注</label>
        <textarea v-model="form.note" class="textarea" placeholder="今天学了什么…"></textarea>
      </div>

      <p v-if="error" class="error-text">{{ error }}</p>
      <div class="row">
        <button class="btn btn-block" @click="close">取消</button>
        <button class="btn btn-primary btn-block" :disabled="saving" @click="onSave">
          {{ saving ? '保存中…' : '保存' }}
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'

import { catalogApi, recordApi } from '@/api'

const props = defineProps({
  childId: { type: Number, required: true },
  category: { type: Object, required: true }, // has category_id/id + category_name/name
  record: { type: Object, default: null }, // when editing
})
const emit = defineEmits(['close', 'saved'])

const isEdit = computed(() => !!props.record)
const categoryId = computed(() => props.category.category_id ?? props.category.id)

const masteryOptions = [
  { value: 'good', label: '好' },
  { value: 'normal', label: '一般' },
  { value: 'review', label: '需复习' },
]

const today = new Date().toISOString().slice(0, 10)
const form = reactive({
  learn_date: props.record?.learn_date || today,
  unit_id: props.record?.unit_id ?? null,
  duration_min: props.record?.duration_min ?? 15,
  mastery: props.record?.mastery || 'normal',
  note: props.record?.note || '',
})

const units = ref([])
const error = ref('')
const saving = ref(false)

// Flatten the unit tree into indented options for the select.
const flatUnits = computed(() => {
  const out = []
  const walk = (nodes, depth) => {
    for (const n of nodes) {
      out.push({ id: n.id, label: '　'.repeat(depth) + n.name })
      if (n.children?.length) walk(n.children, depth + 1)
    }
  }
  walk(units.value, 0)
  return out
})

onMounted(async () => {
  try {
    units.value = await catalogApi.units(categoryId.value)
  } catch (e) {
    units.value = []
  }
})

async function onSave() {
  error.value = ''
  saving.value = true
  try {
    if (isEdit.value) {
      await recordApi.update(props.record.id, {
        unit_id: form.unit_id,
        learn_date: form.learn_date,
        duration_min: form.duration_min,
        mastery: form.mastery,
        note: form.note,
      })
    } else {
      await recordApi.create({
        child_id: props.childId,
        category_id: categoryId.value,
        unit_id: form.unit_id,
        learn_date: form.learn_date,
        duration_min: form.duration_min,
        mastery: form.mastery,
        note: form.note,
      })
    }
    emit('saved')
  } catch (e) {
    error.value = e.message
  } finally {
    saving.value = false
  }
}

function close() {
  emit('close')
}
</script>

<style scoped>
.mastery-row {
  display: flex;
  gap: 8px;
}
.mastery-btn {
  flex: 1;
  padding: 10px;
  border: 1px solid var(--gt-border);
  border-radius: var(--gt-radius);
  background: #fff;
  color: var(--gt-text);
  font-size: 14px;
  cursor: pointer;
}
.mastery-btn.active {
  border-color: var(--gt-green);
  background: var(--gt-green);
  color: #fff;
}
.row .btn-block {
  flex: 1;
}
</style>
