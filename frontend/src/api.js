const API_HOST = import.meta.env.VITE_API_HOST
const API_ROOT = API_HOST ? `https://${API_HOST}/api` : '/api'
const ACCESS_KEY = 'zakolyuka.access'
const REFRESH_KEY = 'zakolyuka.refresh'

function saveTokens({ access, refresh }) {
  if (access) localStorage.setItem(ACCESS_KEY, access)
  if (refresh) localStorage.setItem(REFRESH_KEY, refresh)
}

// Preserve an existing session created before switching to persistent storage.
for (const key of [ACCESS_KEY, REFRESH_KEY]) {
  const legacyToken = sessionStorage.getItem(key)
  if (legacyToken && !localStorage.getItem(key)) localStorage.setItem(key, legacyToken)
  sessionStorage.removeItem(key)
}

export function clearTokens() {
  localStorage.removeItem(ACCESS_KEY)
  localStorage.removeItem(REFRESH_KEY)
}

let refreshInFlight
async function refreshAccessToken() {
  const refresh = localStorage.getItem(REFRESH_KEY)
  if (!refresh) return false
  if (!refreshInFlight) {
    refreshInFlight = fetch(`${API_ROOT}/auth/token/refresh/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh }),
    }).then(async (response) => {
      if (!response.ok) return false
      const tokens = await response.json()
      saveTokens({ access: tokens.access, refresh: tokens.refresh || refresh })
      return true
    }).catch(() => false).finally(() => { refreshInFlight = null })
  }
  return refreshInFlight
}

export async function apiRequest(path, options = {}, canRefresh = true) {
  const { responseType, ...requestOptions } = options
  const headers = new Headers(requestOptions.headers || {})
  if (requestOptions.body && !(requestOptions.body instanceof FormData)) headers.set('Content-Type', 'application/json')
  const access = localStorage.getItem(ACCESS_KEY)
  if (access) headers.set('Authorization', `Bearer ${access}`)

  const response = await fetch(`${API_ROOT}${path}`, { ...requestOptions, headers })
  if (response.status === 401 && canRefresh && await refreshAccessToken()) {
    return apiRequest(path, options, false)
  }

  if (!response.ok) {
    const data = await response.json().catch(() => ({}))
    const detail = data.detail || data.non_field_errors?.[0] || Object.values(data).flat()[0]
    const error = new Error(typeof detail === 'string' ? detail : `Ошибка API (${response.status})`)
    error.status = response.status
    error.data = data
    throw error
  }
  if (response.status === 204) return null
  if (responseType === 'blob') return response.blob()
  const body = await response.text()
  if (!body.trim()) return null
  return JSON.parse(body)
}

export async function signIn(username, password) {
  const tokens = await apiRequest('/auth/token/', {
    method: 'POST', body: JSON.stringify({ username, password }),
  }, false)
  saveTokens(tokens)
  try {
    return await apiRequest('/auth/me/')
  } catch (error) {
    clearTokens()
    throw error
  }
}

export async function signUp(payload) {
  const result = await apiRequest('/auth/register/', {
    method: 'POST', body: JSON.stringify(payload),
  }, false)
  saveTokens(result)
  return result.user
}

export function hasSession() {
  return Boolean(localStorage.getItem(ACCESS_KEY) || localStorage.getItem(REFRESH_KEY))
}

export async function logout() {
  for (let attempt = 0; attempt < 2; attempt += 1) {
    const refresh = localStorage.getItem(REFRESH_KEY)
    if (!refresh) break
    try {
      await apiRequest('/auth/logout/', {
        method: 'POST',
        body: JSON.stringify({ refresh }),
      })
      break
    } catch {
      // If the access token was stale, apiRequest may have rotated the refresh
      // token before retrying. Revoke that rotated token as well.
      const rotated = localStorage.getItem(REFRESH_KEY)
      if (!rotated || rotated === refresh) break
    }
  }
  clearTokens()
}
