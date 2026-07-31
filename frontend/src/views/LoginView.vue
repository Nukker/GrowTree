<template>
  <div class="auth-page">
    <div class="brand">
      <div class="logo">🌱</div>
      <h1>GrowTree</h1>
      <p class="muted">统一记录孩子的启蒙学习</p>
    </div>

    <div class="card">
      <div class="field">
        <label>账号（手机号 / 邮箱）</label>
        <input v-model="account" class="input" placeholder="请输入账号" autocomplete="username" />
      </div>
      <div class="field">
        <label>密码</label>
        <input
          v-model="password"
          type="password"
          class="input"
          placeholder="请输入密码"
          autocomplete="current-password"
          @keyup.enter="onLogin"
        />
      </div>
      <p v-if="error" class="error-text">{{ error }}</p>
      <button class="btn btn-primary btn-block" :disabled="loading" @click="onLogin">
        {{ loading ? '登录中…' : '登录' }}
      </button>
      <p class="muted switch">
        还没有账号？<router-link to="/register">去注册</router-link>
      </p>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const authStore = useAuthStore()

const account = ref('')
const password = ref('')
const error = ref('')
const loading = ref(false)

async function onLogin() {
  error.value = ''
  if (!account.value || !password.value) {
    error.value = '请输入账号和密码'
    return
  }
  loading.value = true
  try {
    await authStore.login(account.value, password.value)
    router.push('/')
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.auth-page {
  max-width: 420px;
  margin: 0 auto;
  padding: 48px 20px;
}
.brand {
  text-align: center;
  margin-bottom: 28px;
}
.logo {
  font-size: 48px;
}
.brand h1 {
  color: var(--gt-green);
  margin: 8px 0 4px;
}
.switch {
  text-align: center;
  margin-top: 16px;
}
.switch a {
  color: var(--gt-green);
  text-decoration: none;
}
</style>
