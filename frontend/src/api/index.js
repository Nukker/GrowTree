import client from './client'

export const authApi = {
  register: (payload) => client.post('/auth/register', payload),
  login: (payload) => client.post('/auth/login', payload),
  me: () => client.get('/auth/me'),
}

export const childApi = {
  list: () => client.get('/children'),
  create: (payload) => client.post('/children', payload),
  update: (id, payload) => client.put(`/children/${id}`, payload),
  remove: (id) => client.delete(`/children/${id}`),
}

export const catalogApi = {
  subjects: () => client.get('/subjects'),
  categories: (subjectId) =>
    client.get('/categories', { params: subjectId ? { subject_id: subjectId } : {} }),
  createCategory: (payload) => client.post('/categories', payload),
  units: (categoryId) => client.get('/units', { params: { category_id: categoryId } }),
  createUnit: (payload) => client.post('/units', payload),
  updateUnit: (id, payload) => client.put(`/units/${id}`, payload),
  removeUnit: (id) => client.delete(`/units/${id}`),
}

export const enrollmentApi = {
  list: (childId) => client.get(`/children/${childId}/categories`),
  enroll: (childId, categoryId) =>
    client.post(`/children/${childId}/categories`, { category_id: categoryId }),
  unenroll: (childId, categoryId) =>
    client.delete(`/children/${childId}/categories/${categoryId}`),
}

export const recordApi = {
  create: (payload) => client.post('/records', payload),
  list: (params) => client.get('/records', { params }),
  update: (id, payload) => client.put(`/records/${id}`, payload),
  remove: (id) => client.delete(`/records/${id}`),
  setProgress: (childId, payload) => client.put(`/children/${childId}/progress`, payload),
  overview: (childId) => client.get(`/children/${childId}/overview`),
  stats: (childId, days) => client.get(`/children/${childId}/stats`, { params: { days } }),
}

export const contentApi = {
  categories: () => client.get('/content/categories'),
  units: (categoryId) => client.get('/content/units', { params: { category_id: categoryId } }),
  detail: (unitId) => client.get('/content/detail', { params: { unit_id: unitId } }),
}

export const planApi = {
  today: (childId) => client.get('/plan/today', { params: { child_id: childId } }),
  save: (childId, payload) => client.put('/plan', payload, { params: { child_id: childId } }),
}

export const notifyApi = {
  channels: () => client.get('/notify/channels'),
  saveChannel: (payload) => client.put('/notify/channels', payload),
  test: (channelType) => client.post('/notify/test', { channel_type: channelType }),
  messages: (params) => client.get('/notify/messages', { params }),
  unreadCount: () => client.get('/notify/messages/unread_count'),
  markRead: (id) => client.put(`/notify/messages/${id}/read`),
  markAllRead: () => client.put('/notify/messages/read_all'),
  reminderSettings: () => client.get('/notify/reminder-settings'),
  saveReminderSettings: (payload) => client.put('/notify/reminder-settings', payload),
  sendReminderNow: (reminderType) =>
    client.post('/notify/reminder-send-now', { reminder_type: reminderType }),
}
