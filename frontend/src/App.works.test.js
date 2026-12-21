import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createApp, nextTick, ref } from 'vue'
import App from './App.vue'
import { setLocale } from './i18n'

vi.mock('./useZakolyuka', () => ({
  useZakolyuka: () => globalThis.__mockZakolyuka,
}))

const WORKS = [
  {
    id: 1,
    title: 'Чистка лица',
    caption: 'Комбинированная чистка и уход после процедуры.',
    media_type: 'image',
    image: '/media/work-1.jpg',
    video: null,
    views_count: 12,
    likes_count: 3,
    is_liked: false,
  },
  {
    id: 2,
    title: 'Пилинг',
    caption: 'Видео результата через неделю.',
    media_type: 'video',
    image: null,
    video: '/media/work-2.mp4',
    views_count: 8,
    likes_count: 1,
    is_liked: true,
  },
]

function baseMock(overrides = {}) {
  const noop = vi.fn()
  return {
    isStaff: true,
    authReady: ref(true),
    canAccessDashboard: ref(true),
    user: ref({ role: 'cosmetologist', username: 'demo', email_verified: true }),
    staffActive: ref('Работы'),
    clientActive: ref('Мои работы'),
    unread: ref(0),
    bookingsRescheduleCount: ref(0),
    staffBookings: ref([]),
    clientBookings: ref([]),
    services: ref([]),
    appointment: ref(null),
    notifications: ref([]),
    portfolioWorks: ref([]),
    portfolioForm: ref({ title: '', caption: '' }),
    portfolioFile: ref(null),
    portfolioPreview: ref(null),
    portfolioBusy: ref(false),
    selectPortfolioFile: noop,
    uploadPortfolioWork: noop,
    deletePortfolioWork: noop,
    togglePortfolioLike: noop,
    openPortfolioWork: noop,
    clientPreview: ref(false),
    enterClientPreview: noop,
    exitClientPreview: noop,
    bookingOpen: ref(false),
    bookingDetail: ref(null),
    selectedClient: ref(null),
    serviceEditorOpen: ref(false),
    giftCertificateOpen: ref(false),
    privacyPolicyOpen: ref(false),
    formatServicePrice: (service) => `${service.priceMin}–${service.priceMax} ₴ · ${service.priceUnit}`,
    formatBookingPrice: () => '',
    formatNotificationDate: vi.fn(() => 'сегодня'),
    goToStaffSection: noop,
    goToClientSection: noop,
    openBooking: noop,
    logout: noop,
    loadDashboard: noop,
    studioInfo: ref({}),
    landingServices: ref([]),
    landingPortfolio: ref([]),
    userName: ref('Косметолог'),
    userInitial: ref('К'),
    todayLabel: ref('Сегодня'),
    staffTitle: ref('Здравствуйте'),
    pageError: ref(''),
    loading: ref(false),
    toast: ref(''),
    registerMode: ref(false),
    username: ref(''),
    email: ref(''),
    password: ref(''),
    firstName: ref(''),
    lastName: ref(''),
    authError: ref(''),
    authBusy: ref(false),
    consentAccepted: ref(false),
    forgotPasswordMode: ref(false),
    resetEmail: ref(''),
    resetBusy: ref(false),
    resetMessage: ref(''),
    resetError: ref(''),
    submitAuth: noop,
    submitForgotPassword: noop,
    ...overrides,
  }
}

describe('Works gallery redesign', () => {
  let app
  let container
  let mock

  beforeEach(() => {
    setLocale('ru')
  })

  function mount(overrides = {}) {
    mock = baseMock(overrides)
    globalThis.__mockZakolyuka = mock
    container = document.createElement('div')
    document.body.append(container)
    app = createApp(App)
    app.mount(container)
    return mock
  }

  afterEach(() => {
    if (app) app.unmount()
    if (container) container.remove()
    app = null
    container = null
    delete globalThis.__mockZakolyuka
  })

  it('shows staff upload, gallery cards, stats, and action handlers', async () => {
    const openPortfolioWork = vi.fn()
    const togglePortfolioLike = vi.fn()
    const deletePortfolioWork = vi.fn()
    const uploadPortfolioWork = vi.fn()
    mount({
      portfolioWorks: ref(WORKS),
      openPortfolioWork,
      togglePortfolioLike,
      deletePortfolioWork,
      uploadPortfolioWork,
    })

    const panel = container.querySelector('.works-panel')
    expect(panel).not.toBeNull()
    expect(panel.querySelector('.works-head')).not.toBeNull()
    expect(panel.querySelector('.works-count strong').textContent).toBe('2')
    expect(panel.querySelectorAll('.portfolio-card')).toHaveLength(2)
    expect(panel.querySelector('video')).not.toBeNull()
    expect(panel.querySelector('.portfolio-video-badge').textContent).toBe('Видео')

    panel.querySelector('.portfolio-photo').click()
    await nextTick()
    expect(openPortfolioWork).toHaveBeenCalledWith(WORKS[0])

    panel.querySelector('.portfolio-like')?.click()
    await nextTick()
    expect(togglePortfolioLike).not.toHaveBeenCalled()

    panel.querySelector('.portfolio-photo').click()
    await nextTick()
    expect(openPortfolioWork).toHaveBeenCalledTimes(2)

    panel.querySelector('.danger-action').click()
    await nextTick()
    expect(deletePortfolioWork).toHaveBeenCalledWith(WORKS[0])

    const title = panel.querySelector('.portfolio-upload-fields input')
    const caption = panel.querySelector('.portfolio-upload-fields textarea')
    title.value = 'Новая работа'
    title.dispatchEvent(new Event('input'))
    caption.value = 'Короткое описание'
    caption.dispatchEvent(new Event('input'))
    await nextTick()
    expect(mock.portfolioForm.value).toEqual({ title: 'Новая работа', caption: 'Короткое описание' })

    panel.querySelector('form.portfolio-upload').dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }))
    await nextTick()
    expect(uploadPortfolioWork).toHaveBeenCalledOnce()
  })

  it('shows a clear empty state and keeps the upload form in staff works', () => {
    mount({ portfolioWorks: ref([]) })
    const panel = container.querySelector('.works-panel')
    expect(panel.querySelector('.works-empty')).not.toBeNull()
    expect(panel.querySelector('.works-empty').textContent).toContain('Работ пока нет')
    expect(panel.querySelector('form.portfolio-upload')).not.toBeNull()
  })

  it('renders the client gallery with like and preview actions', async () => {
    const openPortfolioWork = vi.fn()
    const togglePortfolioLike = vi.fn()
    mount({
      isStaff: false,
      user: ref({ role: 'client', username: 'client', email_verified: true }),
      clientActive: ref('Мои работы'),
      portfolioWorks: ref(WORKS),
      openPortfolioWork,
      togglePortfolioLike,
    })

    const panel = container.querySelector('.works-panel')
    expect(panel).not.toBeNull()
    expect(panel.querySelector('.works-head h2').textContent).toBe('Работы Анастасии')
    expect(panel.querySelectorAll('.portfolio-card')).toHaveLength(2)
    expect(panel.querySelector('.works-count strong').textContent).toBe('2')
    expect(panel.querySelector('.portfolio-card-copy p').textContent).toContain('Комбинированная чистка')

    panel.querySelector('.portfolio-photo').click()
    await nextTick()
    expect(openPortfolioWork).toHaveBeenCalledWith(WORKS[0])

    panel.querySelector('.portfolio-like').click()
    await nextTick()
    expect(togglePortfolioLike).toHaveBeenCalledWith(WORKS[0])
  })

  it('opens the redesigned preview modal and closes it from the footer', async () => {
    mount({ portfolioPreview: ref(WORKS[0]) })
    const preview = container.querySelector('.portfolio-preview')
    expect(preview).not.toBeNull()
    expect(preview.querySelector('.portfolio-preview-media img').getAttribute('src')).toBe('/media/work-1.jpg')
    expect(preview.querySelector('.portfolio-preview-type').textContent).toBe('Фото работы')
    expect(preview.querySelector('h2').textContent).toBe('Чистка лица')
    expect(preview.querySelector('.portfolio-preview-caption').textContent).toContain('Комбинированная чистка')
    expect(preview.querySelector('.portfolio-preview-footer').textContent).toContain('12')

    preview.querySelector('.portfolio-preview-footer .primary-button').click()
    await nextTick()
    expect(mock.portfolioPreview.value).toBeNull()
    await new Promise((resolve) => setTimeout(resolve, 300))
    await nextTick()
    expect(container.querySelector('.portfolio-preview')).toBeNull()
  })

  it('shows redesigned public works cards on the landing', () => {
    mount({
      canAccessDashboard: ref(false),
      isStaff: false,
      user: ref(null),
      authReady: ref(true),
      landingPortfolio: ref(WORKS),
    })

    const block = container.querySelector('.public-works-block')
    expect(block).not.toBeNull()
    expect(block.querySelectorAll('.public-work-card')).toHaveLength(2)
    expect(block.querySelector('.public-work-card figcaption strong').textContent).toBe('Чистка лица')
    expect(block.querySelector('.public-work-card figcaption small').textContent).toContain('Комбинированная чистка')
    expect(block.querySelector('.public-work-meta').textContent).toContain('12')
    expect(block.querySelector('.portfolio-video-badge').textContent).toBe('Видео')
    expect(container.querySelector('.public-payment-note').textContent).toContain('Онлайн-оплата не требуется')
  })

  it('keeps the client preview switch hidden for non-cosmetologists', () => {
    mount({
      isStaff: false,
      user: ref({ role: 'client', username: 'client', email_verified: true }),
      clientActive: ref('Мои работы'),
    })
    expect(container.querySelector('.preview-switch')).toBeNull()
  })
})
