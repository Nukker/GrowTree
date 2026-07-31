<template>
  <div class="page">
    <h2 class="page-title">我的</h2>

    <div class="card">
      <div class="row">
        <div>
          <div style="font-weight: 600">{{ authStore.parent?.nickname || '家长' }}</div>
          <div class="muted">{{ authStore.parent?.account }}</div>
        </div>
        <div class="spacer"></div>
        <button class="btn btn-sm" @click="onLogout">退出登录</button>
      </div>
    </div>

    <div class="card entry-list">
      <div class="entry" @click="$router.push('/stats')">
        <span>📊 成长报告</span>
        <div class="spacer"></div>
        <span class="muted small">时长 / 打卡 / 学科分布</span>
        <span class="chev">›</span>
      </div>
      <div class="entry" @click="$router.push('/messages')">
        <span>📬 消息</span>
        <div class="spacer"></div>
        <span v-if="unread > 0" class="badge">{{ unread > 99 ? '99+' : unread }}</span>
        <span class="chev">›</span>
      </div>
      <div class="entry" @click="$router.push('/notify-settings')">
        <span>🔔 触达设置</span>
        <div class="spacer"></div>
        <span class="muted small">邮件 / 企微 / 应用内</span>
        <span class="chev">›</span>
      </div>
    </div>

    <div class="card">
      <div class="row">
        <strong>孩子管理</strong>
        <div class="spacer"></div>
        <button class="btn btn-primary btn-sm" @click="openAdd">+ 添加孩子</button>
      </div>

      <p v-if="!childStore.children.length" class="empty">还没有孩子，先添加一个吧</p>

      <div v-for="c in childStore.children" :key="c.id" class="child-row">
        <label class="row" style="flex: 1; cursor: pointer">
          <input
            type="radio"
            :checked="childStore.currentId === c.id"
            @change="childStore.setCurrent(c.id)"
          />
          <div>
            <div style="font-weight: 600">{{ c.name }}</div>
            <div class="muted" v-if="c.birthday">生日 {{ c.birthday }}</div>
          </div>
        </label>
        <button class="btn btn-sm" @click="openEdit(c)">编辑</button>
        <button class="btn btn-sm btn-danger" @click="onRemove(c)">删除</button>
      </div>
      <p class="muted" style="margin-top: 8px">选中的孩子为「当前孩子」，首页与记录默认针对 TA。</p>
    </div>

    <!-- Add/Edit child modal -->
    <div v-if="showModal" class="modal-mask" @click.self="showModal = false">
      <div class="modal-sheet">
        <h3>{{ editing ? '编辑孩子' : '添加孩子' }}</h3>
        <div class="field">
          <label>昵称</label>
          <input v-model="form.name" class="input" placeholder="如：小明" />
        </div>
        <div class="field">
          <label>生日（可选）</label>
          <input v-model="form.birthday" type="date" class="input" />
        </div>
        <p v-if="error" class="error-text">{{ error }}</p>
        <button class="btn btn-primary btn-block" @click="onSave">保存</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'

import { notifyApi } from '@/api'
import { useAuthStore } from '@/stores/auth'
import { useChildStore } from '@/stores/child'

const router = useRouter()
const authStore = useAuthStore()
const childStore = useChildStore()

const unread = ref(0)
onMounted(async () => {
  try {
    unread.value = (await notifyApi.unreadCount()).count
  } catch (e) {
    // non-fatal
  }
})

const showModal = ref(false)
const editing = ref(null)
const error = ref('')
const form = reactive({ name: '', birthday: '' })

function openAdd() {
  editing.value = null
  form.name = ''
  form.birthday = ''
  error.value = ''
  showModal.value = true
}

function openEdit(child) {
  editing.value = child
  form.name = child.name
  form.birthday = child.birthday || ''
  error.value = ''
  showModal.value = true
}

async function onSave() {
  error.value = ''
  if (!form.name.trim()) {
    error.value = '请填写昵称'
    return
  }
  const payload = { name: form.name.trim(), birthday: form.birthday || null }
  try {
    if (editing.value) {
      await childStore.updateChild(editing.value.id, payload)
    } else {
      await childStore.addChild(payload)
    }
    showModal.value = false
  } catch (e) {
    error.value = e.message
  }
}

async function onRemove(child) {
  if (!confirm(`确定删除「${child.name}」？其学习记录也会一并删除。`)) return
  try {
    await childStore.removeChild(child.id)
  } catch (e) {
    alert(e.message)
  }
}

function onLogout() {
  authStore.logout()
  childStore.reset()
  router.push('/login')
}
</script>

<style scoped>
.child-row {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 0;
  border-top: 1px solid var(--gt-border);
}
.entry-list {
  padding: 0;
}
.entry {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 14px 16px;
  cursor: pointer;
  border-bottom: 1px solid var(--gt-border);
  font-size: 15px;
}
.entry:last-child {
  border-bottom: none;
}
.entry .chev {
  color: var(--gt-muted);
  font-size: 18px;
}
.entry .small {
  font-size: 12px;
}
.badge {
  background: var(--gt-danger);
  color: #fff;
  border-radius: 10px;
  padding: 1px 7px;
  font-size: 12px;
  min-width: 18px;
  text-align: center;
}
</style>
