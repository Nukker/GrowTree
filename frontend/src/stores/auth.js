import { defineStore } from 'pinia'
import { ref } from 'vue'

import { authApi } from '@/api'

export const useAuthStore = defineStore('auth', () => {
  const token = ref(localStorage.getItem('growtree_token') || '')
  const parent = ref(null)

  function setSession(newToken, parentInfo) {
    token.value = newToken
    parent.value = parentInfo
    localStorage.setItem('growtree_token', newToken)
  }

  function logout() {
    token.value = ''
    parent.value = null
    localStorage.removeItem('growtree_token')
  }

  async function login(account, password) {
    const data = await authApi.login({ account, password })
    setSession(data.token, data.parent)
  }

  async function register(account, password, nickname) {
    const data = await authApi.register({ account, password, nickname })
    setSession(data.token, data.parent)
  }

  async function fetchMe() {
    parent.value = await authApi.me()
  }

  return { token, parent, setSession, logout, login, register, fetchMe }
})
