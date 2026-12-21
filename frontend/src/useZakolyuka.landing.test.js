import { afterEach, describe, expect, it, vi } from 'vitest'
import { createApp, nextTick } from 'vue'
import { setLocale } from './i18n'

const apiRequest = vi.fn()

vi.mock('./api', () => ({
  apiRequest: (...args) => apiRequest(...args),
  clearTokens: vi.fn(),
  hasSession: vi.fn(() => false),
  logout: vi.fn(),
  signIn: vi.fn(),
  signUp: vi.fn(),
}))

async function flush() {
  await Promise.resolve()
  await Promise.resolve()
  await nextTick()
}

describe('cosmetologist landing content', () => {
  let app
  let container

  afterEach(() => {
    if (app) app.unmount()
    if (container) container.remove()
    app = null
    container = null
    apiRequest.mockReset()
    window.history.pushState({}, '', '/')
  })

  it('loads studio content into the editor and saves it through PATCH /studio/', async () => {
    setLocale('uk')
    window.history.pushState({}, '', '/staff')
    const studio = {
      name: 'Zakolyuka',
      address: 'Київ, вул. Нова, 1',
      phone: '+380 44 000 00 00',
      email: 'hello@zakolyuka.com',
      instagram: 'https://instagram.com/zakolyuka',
      telegram: 'https://t.me/zakolyuka',
      working_hours: 'Пн–Сб 09:00–20:00',
      map_url: '',
      hero_title: 'Турбота про шкіру',
      hero_subtitle: 'Текст студії',
      services_title: 'Послуги',
      services_empty_text: 'Каталог скоро з’явиться',
      works_title: 'Роботи',
      works_lead: 'Результати процедур',
      payment_note: 'Оплата після візиту',
    }
    apiRequest.mockImplementation(async (path, options = {}) => {
      if (path === '/studio/' && options.method === 'PATCH') {
        return { ...studio, ...JSON.parse(options.body), address: 'Київ, вул. Оновлена, 2' }
      }
      if (path === '/studio/') return studio
      return []
    })

    const { useZakolyuka } = await import('./useZakolyuka')
    let state
    container = document.createElement('div')
    document.body.append(container)
    app = createApp({
      setup() {
        state = useZakolyuka()
        return () => null
      },
    })
    app.mount(container)
    await flush()

    expect(state.studioInfo.value.hero_title).toBe('Турбота про шкіру')
    expect(state.studioInfo.value.services_empty_text).toBe('Каталог скоро з’явиться')

    state.user.value = { role: 'cosmetologist' }
    await state.loadPublicLanding()
    expect(state.landingForm.value.name).toBe('Zakolyuka')
    expect(state.landingForm.value.hero_subtitle).toBe('Текст студії')
    expect(state.landingForm.value.payment_note).toBe('Оплата після візиту')
    expect(state.landingForm.value.hero_title).toBe('Турбота про шкіру')

    state.landingForm.value.address = 'Київ, вул. Оновлена, 2'
    await state.saveLanding()

    const patchCall = apiRequest.mock.calls.find(([path, options]) => path === '/studio/' && options?.method === 'PATCH')
    expect(patchCall).toBeTruthy()
    expect(JSON.parse(patchCall[1].body)).toMatchObject({
      name: 'Zakolyuka',
      address: 'Київ, вул. Оновлена, 2',
      hero_title: 'Турбота про шкіру',
      payment_note: 'Оплата після візиту',
    })
    expect(state.studioInfo.value.address).toBe('Київ, вул. Оновлена, 2')
    expect(state.landingForm.value.address).toBe('Київ, вул. Оновлена, 2')
    expect(state.landingBusy.value).toBe(false)
    expect(state.toast.value).toBe('Оформлення сайту збережено')
  })
})
