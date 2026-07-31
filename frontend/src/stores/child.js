import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

import { childApi } from '@/api'

export const useChildStore = defineStore('child', () => {
  const children = ref([])
  const currentId = ref(
    localStorage.getItem('growtree_child_id')
      ? Number(localStorage.getItem('growtree_child_id'))
      : null,
  )

  const current = computed(
    () => children.value.find((c) => c.id === currentId.value) || null,
  )

  function setCurrent(id) {
    currentId.value = id
    if (id) localStorage.setItem('growtree_child_id', String(id))
    else localStorage.removeItem('growtree_child_id')
  }

  async function fetchChildren() {
    children.value = await childApi.list()
    // Ensure a sensible current child.
    if (!children.value.find((c) => c.id === currentId.value)) {
      setCurrent(children.value.length ? children.value[0].id : null)
    }
  }

  async function addChild(payload) {
    const child = await childApi.create(payload)
    await fetchChildren()
    setCurrent(child.id)
    return child
  }

  async function updateChild(id, payload) {
    await childApi.update(id, payload)
    await fetchChildren()
  }

  async function removeChild(id) {
    await childApi.remove(id)
    if (currentId.value === id) setCurrent(null)
    await fetchChildren()
  }

  function reset() {
    children.value = []
    setCurrent(null)
  }

  return {
    children,
    currentId,
    current,
    setCurrent,
    fetchChildren,
    addChild,
    updateChild,
    removeChild,
    reset,
  }
})
