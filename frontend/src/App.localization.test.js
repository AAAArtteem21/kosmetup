import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createApp, nextTick, ref } from 'vue'
import App from './App.vue'
import { setLocale } from './i18n'

vi.mock('./useZakolyuka', () => ({
  useZakolyuka: () => globalThis.__mockZakolyuka,
}))

const LANDING_FORM = {
  name: 'Zakolyuka',
  address: 'Запорожье, ул. Соборная, 1',
  phone: '+380 61 000 00 00',
  email: 'hello@zakolyuka.com',
  instagram: 'https://instagram.com/zakolyuka',
  telegram: 'https://t.me/zakolyuka',
  working_hours: 'Пн–Сб, 9:00–19:00',
  map_url: 'https://maps.example.com/zakolyuka',
  hero_title: '',
  hero_subtitle: '',
  services_title: '',
  services_empty_text: '',
  works_title: '',
  works_lead: '',
  payment_note: '',
}

function baseMock(overrides = {}) {
  const noop = vi.fn()
  return {
    isStaff: false,
    authReady: ref(true),
    canAccessDashboard: ref(false),
    user: ref(null),
    staffActive: ref('Обзор'),
    clientActive: ref('Главная'),
    unread: ref(0),
    bookingsRescheduleCount: ref(0),
    staffBookings: ref([]),
    allStaffBookings: ref([]),
    clientBookings: ref([]),
    filteredStaffBookings: ref([]),
    filteredClients: ref([]),
    services: ref([]),
    appointment: ref(null),
    notifications: ref([]),
    statistics: ref({}),
    monthlyStatistics: ref({}),
    revenue: ref({}),
    overviewRevenue: ref({}),
    profitSummary: ref({ net_profit: 0 }),
    revenueChart: ref({ labels: [], values: [] }),
    popularServiceStats: ref([]),
    popularServices: ref([]),
    expenses: ref([]),
    schedules: ref([]),
    exceptions: ref([]),
    certificateOrders: ref([]),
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
    profileForm: ref({ email: '', first_name: '', last_name: '', care_notes: '', telegram_chat_id: '' }),
    passwordForm: ref({ old_password: '', new_password: '', confirm_password: '' }),
    passwordBusy: ref(false),
    passwordError: ref(''),
    passwordSuccess: ref(''),
    landingForm: ref({ ...LANDING_FORM }),
    landingBusy: ref(false),
    saveLanding: noop,
    saveProfile: noop,
    submitPasswordChange: noop,
    resendVerificationEmail: noop,
    deleteAccountOpen: ref(false),
    deleteAccountPassword: ref(''),
    deleteAccountBusy: ref(false),
    deleteAccountError: ref(''),
    exportAccountData: noop,
    openDeleteAccount: noop,
    closeDeleteAccount: noop,
    confirmDeleteAccount: noop,
    studioInfo: ref({}),
    landingServices: ref([]),
    landingPortfolio: ref([]),
    loadPublicLanding: noop,
    toast: ref(''),
    pageError: ref(''),
    loading: ref(false),
    userName: ref('Косметолог'),
    userInitial: ref('К'),
    todayLabel: ref('Сегодня'),
    staffTitle: ref('Здравствуйте'),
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
    resetConfirmMode: ref(false),
    resetConfirmError: ref(''),
    resetConfirmBusy: ref(false),
    resetConfirmDone: ref(false),
    submitAuth: noop,
    submitForgotPassword: noop,
    goToRole: noop,
    goToStaffSection: noop,
    goToClientSection: noop,
    openBooking: noop,
    logout: noop,
    loadDashboard: noop,
    formatNotificationDate: vi.fn(() => 'сегодня'),
    ...overrides,
  }
}

describe('localized App interface and landing editor', () => {
  let app
  let container

  function mount(overrides = {}) {
    const mock = baseMock(overrides)
    globalThis.__mockZakolyuka = mock
    container = document.createElement('div')
    document.body.append(container)
    app = createApp(App)
    app.mount(container)
    return mock
  }

  beforeEach(() => {
    setLocale('uk')
  })

  afterEach(() => {
    if (app) app.unmount()
    if (container) container.remove()
    app = null
    container = null
    delete globalThis.__mockZakolyuka
  })

  it('starts in Ukrainian and switches the public landing to Russian', async () => {
    mount()

    const landing = container.querySelector('.public-landing')
    expect(landing.textContent).toContain('Дбайливий догляд, увага до деталей')
    expect(landing.textContent).toContain('Наші послуги')
    expect(landing.textContent).toContain('Каталог послуг скоро з\'явиться.')
    expect(landing.textContent).toContain('Онлайн-оплата не потрібна')

    const ukButton = container.querySelector('[data-locale="uk"]')
    const ruButton = container.querySelector('[data-locale="ru"]')
    expect(ukButton.classList.contains('active')).toBe(true)
    expect(ukButton.getAttribute('aria-pressed')).toBe('true')
    expect(ruButton.getAttribute('aria-label')).toBe('Русский')

    ruButton.click()
    await nextTick()

    expect(landing.textContent).toContain('Мягкий уход, внимание к деталям')
    expect(landing.textContent).toContain('Наши услуги')
    expect(landing.textContent).toContain('Онлайн-оплата не требуется')
    expect(localStorage.getItem('zakolyuka.locale')).toBe('ru')
    expect(document.documentElement.lang).toBe('ru')
    expect(ruButton.getAttribute('aria-pressed')).toBe('true')
  })

  it('renders cosmetologist landing content over the localized defaults', () => {
    mount({
      studioInfo: ref({
        name: 'Zakolyuka Studio',
        hero_title: 'Авторський догляд',
        hero_subtitle: 'Текст від косметолога',
        services_title: 'Послуги студії',
        services_empty_text: 'Каталог оновлюється',
        works_title: 'Галерея робіт',
        works_lead: 'Результати, які можна побачити',
        payment_note: 'Оплата після візиту в студії',
      }),
      landingPortfolio: ref([{
        id: 1,
        title: 'Чищення',
        caption: '',
        media_type: 'image',
        image: '/media/work.jpg',
        views_count: 3,
      }]),
    })

    const landing = container.querySelector('.public-landing')
    expect(landing.querySelector('.public-landing-head h2').textContent).toBe('Авторський догляд')
    expect(landing.textContent).toContain('Текст від косметолога')
    expect(landing.textContent).toContain('Послуги студії')
    expect(landing.textContent).toContain('Каталог оновлюється')
    expect(landing.textContent).toContain('Галерея робіт')
    expect(landing.textContent).toContain('Результати, які можна побачити')
    expect(landing.querySelector('.public-payment-note').textContent).toBe('Оплата після візиту в студії')
  })

  it('shows landing content inputs in the cosmetologist profile and saves them', async () => {
    const saveLanding = vi.fn()
    const landingForm = ref({ ...LANDING_FORM })
    mount({
      isStaff: true,
      canAccessDashboard: ref(true),
      user: ref({ role: 'cosmetologist', username: 'demo', email_verified: true }),
      staffActive: ref('Профиль'),
      landingForm,
      saveLanding,
    })

    const editor = container.querySelector('.landing-editor')
    expect(editor).not.toBeNull()
    expect(editor.textContent).toContain('Оформлення сайту')

    const nameInput = editor.querySelector('input')
    expect(nameInput.value).toBe('Zakolyuka')
    nameInput.value = 'Zakolyuka Kyiv'
    nameInput.dispatchEvent(new Event('input'))
    await nextTick()
    expect(landingForm.value.name).toBe('Zakolyuka Kyiv')

    editor.querySelector('form').dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }))
    await nextTick()
    expect(saveLanding).toHaveBeenCalledOnce()
  })
})
