import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const ACCESS_KEY = 'zakolyuka.access'
const REFRESH_KEY = 'zakolyuka.refresh'

function response({ status = 200, data = null } = {}) {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => data,
    text: async () => {
      if (data === null || data === undefined) return ''
      return typeof data === 'string' ? data : JSON.stringify(data)
    },
    blob: async () => new Blob(['file']),
  }
}

describe('api client', () => {
  let fetchMock

  beforeEach(async () => {
    vi.resetModules()
    localStorage.clear()
    sessionStorage.clear()
    fetchMock = vi.fn()
    vi.stubGlobal('fetch', fetchMock)
  })

  afterEach(() => {
    vi.unstubAllGlobals()
    localStorage.clear()
  })

  it('signs in, stores tokens, and loads the current user', async () => {
    const { signIn } = await import('./api')
    fetchMock
      .mockResolvedValueOnce(response({ data: { access: 'access-1', refresh: 'refresh-1' } }))
      .mockResolvedValueOnce(response({ data: { id: 1, role: 'client' } }))

    const user = await signIn('client', 'password')

    expect(user).toEqual({ id: 1, role: 'client' })
    expect(fetchMock.mock.calls[0][0]).toBe('/api/auth/token/')
    expect(fetchMock.mock.calls[0][1].body).toBe(JSON.stringify({ username: 'client', password: 'password' }))
    expect(localStorage.getItem(ACCESS_KEY)).toBe('access-1')
    expect(localStorage.getItem(REFRESH_KEY)).toBe('refresh-1')
    const headers = fetchMock.mock.calls[1][1].headers
    expect(headers.get('Authorization')).toBe('Bearer access-1')
  })

  it('signs up, saves returned tokens, and returns the created user', async () => {
    const { signUp } = await import('./api')
    fetchMock.mockResolvedValueOnce(response({
      status: 201,
      data: {
        user: { id: 2, username: 'new-client' },
        access: 'access-2',
        refresh: 'refresh-2',
      },
    }))

    const user = await signUp({ username: 'new-client', password: 'password' })

    expect(user).toEqual({ id: 2, username: 'new-client' })
    expect(localStorage.getItem(ACCESS_KEY)).toBe('access-2')
    expect(localStorage.getItem(REFRESH_KEY)).toBe('refresh-2')
  })

  it('refreshes an expired access token once and replays the request', async () => {
    const { apiRequest } = await import('./api')
    localStorage.setItem(ACCESS_KEY, 'old-access')
    localStorage.setItem(REFRESH_KEY, 'old-refresh')
    fetchMock
      .mockResolvedValueOnce(response({ status: 401, data: { detail: 'expired' } }))
      .mockResolvedValueOnce(response({ data: { access: 'new-access', refresh: 'new-refresh' } }))
      .mockResolvedValueOnce(response({ data: { results: [1] } }))

    const result = await apiRequest('/bookings/bookings/')

    expect(result).toEqual({ results: [1] })
    expect(fetchMock.mock.calls.map(([url]) => url)).toEqual([
      '/api/bookings/bookings/',
      '/api/auth/token/refresh/',
      '/api/bookings/bookings/',
    ])
    expect(localStorage.getItem(ACCESS_KEY)).toBe('new-access')
    expect(fetchMock.mock.calls[2][1].headers.get('Authorization')).toBe('Bearer new-access')
  })

  it('does not set JSON content type for FormData and handles 204 responses', async () => {
    const { apiRequest } = await import('./api')
    fetchMock.mockResolvedValueOnce(response({ status: 204 }))

    const result = await apiRequest('/portfolio/works/', {
      method: 'POST',
      body: new FormData(),
    })

    expect(result).toBeNull()
    const headers = fetchMock.mock.calls[0][1].headers
    expect(headers.has('Content-Type')).toBe(false)
  })

  it('clears saved tokens when loading the profile after sign-in fails', async () => {
    const { signIn } = await import('./api')
    fetchMock
      .mockResolvedValueOnce(response({ data: { access: 'access-3', refresh: 'refresh-3' } }))
      .mockResolvedValueOnce(response({ status: 500, data: { detail: 'Server error' } }))

    await expect(signIn('client', 'password')).rejects.toMatchObject({ status: 500 })

    expect(localStorage.getItem(ACCESS_KEY)).toBeNull()
    expect(localStorage.getItem(REFRESH_KEY)).toBeNull()
  })

  it('extracts the first API validation message and keeps the status', async () => {
    const { apiRequest } = await import('./api')
    fetchMock.mockResolvedValueOnce(response({ status: 400, data: { email: ['Укажите почту'] } }))

    await expect(apiRequest('/auth/register/', { method: 'POST', body: '{}' }))
      .rejects.toMatchObject({ message: 'Укажите почту', status: 400 })
  })

  it('revokes the refresh token on logout and clears local tokens', async () => {
    const { logout } = await import('./api')
    localStorage.setItem(ACCESS_KEY, 'access')
    localStorage.setItem(REFRESH_KEY, 'refresh')
    fetchMock.mockResolvedValueOnce(response({ status: 204 }))

    await logout()

    expect(fetchMock).toHaveBeenCalledOnce()
    expect(fetchMock.mock.calls[0][0]).toBe('/api/auth/logout/')
    expect(fetchMock.mock.calls[0][1].body).toBe(JSON.stringify({ refresh: 'refresh' }))
    expect(localStorage.getItem(ACCESS_KEY)).toBeNull()
    expect(localStorage.getItem(REFRESH_KEY)).toBeNull()
  })
})
