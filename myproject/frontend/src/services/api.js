const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api'

let csrfToken = ''

async function readResponse(response) {
  const contentType = response.headers.get('content-type') || ''
  const text = await response.text()
  if (!text) return null
  if (contentType.includes('application/json')) {
    try {
      return JSON.parse(text)
    } catch (error) {
      throw new Error('The server returned invalid JSON. Check that the backend is running and the API URL is correct.')
    }
  }
  return text
}

function messageFromResponse(data, fallback) {
  if (!data) return fallback
  if (typeof data === 'string') return data.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim() || fallback
  return data.error || data.detail || data.message || fallback
}

export async function getCsrfToken() {
  if (csrfToken) return csrfToken
  const response = await fetch(`${API_BASE}/csrf/`, { credentials: 'include' })
  const data = await readResponse(response)
  if (!response.ok) throw new Error(messageFromResponse(data, 'Could not connect to the backend API.'))
  if (!data?.csrfToken) throw new Error('Could not get a CSRF token. Make sure the Django backend is running.')
  csrfToken = data.csrfToken
  return csrfToken
}

async function sendRequest(path, options, method, retrying = false) {
  const headers = { ...(options.headers || {}) }
  if (options.body && !(options.body instanceof FormData)) headers['Content-Type'] = 'application/json'
  if (!['GET', 'HEAD', 'OPTIONS'].includes(method)) headers['X-CSRFToken'] = await getCsrfToken()
  const response = await fetch(`${API_BASE}${path}`, { ...options, method, headers, credentials: 'include' })
  const data = await readResponse(response)

  if (response.status === 403 && !retrying && !['GET', 'HEAD', 'OPTIONS'].includes(method)) {
    csrfToken = ''
    return sendRequest(path, options, method, true)
  }

  if (!response.ok) throw new Error(messageFromResponse(data, 'Request failed'))
  if (path === '/admin/login/' || path === '/admin/logout/') csrfToken = ''
  return data
}

export async function apiRequest(path, options = {}) {
  const method = options.method || 'GET'
  return sendRequest(path, options, method)
}

export function submitTourBooking(payload) {
  return apiRequest('/bookings/tours/', { method: 'POST', body: JSON.stringify(payload) })
}

export function submitTransferBooking(payload) {
  return apiRequest('/bookings/transfers/', { method: 'POST', body: JSON.stringify(payload) })
}

export const adminApi = {
  login: (payload) => apiRequest('/admin/login/', { method: 'POST', body: JSON.stringify(payload) }),
  logout: () => apiRequest('/admin/logout/', { method: 'POST', body: JSON.stringify({}) }),
  profile: () => apiRequest('/admin/profile/'),
  dashboard: () => apiRequest('/admin/dashboard/'),
  customers: () => apiRequest('/admin/customers/'),
  reports: () => apiRequest('/admin/reports/'),
  settings: () => apiRequest('/admin/settings/'),
  updateSettings: (payload) => apiRequest('/admin/settings/', { method: 'PATCH', body: JSON.stringify(payload) }),
  changePassword: (payload) => apiRequest('/admin/change-password/', { method: 'POST', body: JSON.stringify(payload) }),
  bookings: (params = '') => apiRequest(`/admin/bookings/${params}`),
  booking: (type, reference) => apiRequest(`/admin/bookings/${type}/${reference}/`),
  updateBooking: (type, reference, payload) => apiRequest(`/admin/bookings/${type}/${reference}/`, { method: 'PATCH', body: JSON.stringify(payload) }),
  deleteBooking: (type, reference) => apiRequest(`/admin/bookings/${type}/${reference}/`, { method: 'DELETE' }),
  resend: (type, reference) => apiRequest(`/admin/bookings/${type}/${reference}/resend/`, { method: 'POST', body: JSON.stringify({}) }),
  notifications: () => apiRequest('/admin/notifications/'),
  markNotifications: (payload) => apiRequest('/admin/notifications/', { method: 'POST', body: JSON.stringify(payload) }),
  deleteNotification: (id) => apiRequest(`/admin/notifications/${id}/`, { method: 'DELETE' }),
}

export { API_BASE }