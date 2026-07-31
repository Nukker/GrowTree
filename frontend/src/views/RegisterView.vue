<template>
  <div class="auth-page">
    <div class="brand">
      <div class="logo">🌱</div>
      <h1>注册 GrowTree</h1>
    </div>

    <div class="card">
      <div class="field">
        <label>账号（手机号 / 邮箱）</label>
        <input v-model="account" class="input" placeholder="至少 3 个字符" />
      </div>
      <div class="field">
        <label>昵称（可选）</label>
        <input v-model="nickname" class="input" placeholder="如：小明爸爸" />
      </div>
      <div class="field">
        <label>密码</label>
        <input v-model="password" type="password" class="input" placeholder="至少 6 位" />
      </div>
      <p v-if="error" class="error-text">{{ error }}</p>
      <button class="btn btn-primary btn-block" :disabled="loading" @click="onRegister">
        {{ loading ? '注册中…' : '注册并登录' }}
      </button>
      <p class="muted switch">
        已有账号？<router-link to="/login">去登录</router-link>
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
const nickname = ref('')
const password = ref('')
const error = ref('')
const loading = ref(false)

async function onRegister() {
  error.value = ''
  if (account.value.length < 3 || password.value.length < 6) {
    error.value = '账号至少 3 个字符，密码至少 6 位'
    return
  }
  loading.value = true
  try {
    await authStore.register(account.value, password.value, nickname.value)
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
  font-size: 22px;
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
