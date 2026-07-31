import axios from 'axios'

// Single axios instance for all API calls. Base URL is /api (proxied in dev,
// same-origin in production where FastAPI serves both static files and /api).
const client = axios.create({
  baseURL: '/api',
  timeout: 15000,
})

// Attach JWT from localStorage on every request.
client.interceptors.request.use((config) => {
  const token = localStorage.getItem('growtree_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// Unwrap the {code, data, msg} envelope; reject on non-zero code.
client.interceptors.response.use(
  (response) => {
    const body = response.data
    if (body && typeof body.code !== 'undefined') {
      if (body.code === 0) return body.data
      return Promise.reject(new Error(body.msg || 'request failed'))
    }
    return body
  },
  (error) => {
    // On auth failure, drop the token and bounce to login.
    if (error.response?.status === 401) {
      localStorage.removeItem('growtree_token')
      if (window.location.pathname !== '/login') {
        window.location.href = '/login'
      }
    }
    const msg = error.response?.data?.msg || error.message || 'network error'
    return Promise.reject(new Error(msg))
  },
)

export default client
