import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { computed, createApp, nextTick, ref } from 'vue'
import App from './App.vue'
import { setLocale } from './i18n'

vi.mock('./useZakolyuka', () => ({
  useZakolyuka: () => globalThis.__mockZakolyuka,
}))

const PRICE_NOTE = 'Цена зависит от препарата — уточните у косметолога лично'

function baseMock(overrides = {}) {
  const noop = vi.fn()
  return {
    isStaff: true,
    authReady: ref(true),
    canAccessDashboard: ref(true),
    user: ref({ role: 'cosmetologist', username: 'demo' }),
    staffActive: ref('Расписание'),
    clientActive: ref('Главная'),
    unread: ref(0),
    bookingsRescheduleCount: ref(0),
    staffBookings: ref([]),
    allStaffBookings: ref([]),
    filteredStaffBookings: ref([]),
    completedStaffBookings: ref([]),
    popularServices: ref([]),
    services: ref([]),
    clientBookings: ref([]),
    appointments: ref([]),
    appointment: ref(null),
    notifications: ref([]),
    statistics: ref({}),
    monthlyStatistics: ref({}),
    revenue: ref({}),
    overviewRevenue: ref({}),
    profitSummary: ref({ net_profit: 0 }),
    revenueChart: ref({ labels: [], values: [] }),
    popularServiceStats: ref([]),
    expenses: ref([]),
    schedules: ref([]),
    exceptions: ref([]),
    certificateOrders: ref([]),
    portfolioWorks: ref([]),
    filteredClients: ref([]),
    selectedClient: ref(null),
    clientSearch: ref(''),
    staffBookingSearch: ref(''),
    staffBookingStatus: ref('all'),
    statsPeriod: ref('month'),
    scheduleExportRange: ref({ from: '2026-11-30', to: '2026-12-06' }),
    scheduleExportBusy: ref(false),
    exportSchedule: noop,
    scheduleForm: ref({ id: '', weekday: 0, start_time: '09:00', end_time: '17:00', is_active: true }),
    exceptionForm: ref({ date: '2026-12-01', is_day_off: true, start_time: '', end_time: '', reason: '' }),
    profileForm: ref({ email: '', first_name: '', last_name: '', care_notes: '', telegram_chat_id: '' }),
    serviceForm: ref({ id: '', name: '', description: '', contraindications: '', price_min: '', price_max: '', price_unit: 'за процедуру', material_cost: 0, duration_minutes: 60, image: '' }),
    serviceEditorOpen: ref(false),
    serviceFile: ref(null),
    serviceImagePreview: ref(''),
    passwordForm: ref({ old_password: '', new_password: '', confirm_password: '' }),
    passwordBusy: ref(false),
    passwordError: ref(''),
    passwordSuccess: ref(''),
    expenseForm: ref({ date: '2026-12-18', amount: '', category: 'materials', description: '' }),
    portfolioForm: ref({ title: '', caption: '' }),
    portfolioFile: ref(null),
    portfolioPreview: ref(null),
    portfolioBusy: ref(false),
    giftCertificateOpen: ref(false),
    giftCertificateBusy: ref(false),
    giftCertificateForm: ref({ amount: 1000, recipient_name: '', recipient_email: '', message: '' }),
    bookingOpen: ref(false),
    bookingBusy: ref(false),
    bookingDetail: ref(null),
    selectedServiceId: ref(''),
    selectedService: ref(null),
    selectedDate: ref('2026-12-19'),
    selectedTime: ref(''),
    availableSlots: ref([]),
    availabilityLoading: ref(false),
    bookingContactMethod: ref('telegram'),
    bookingContactValue: ref(''),
    waitlistJoined: ref(false),
    rescheduleForm: ref({ date: '', start_time: '' }),
    visitNotesBusy: ref(false),
    selectedAftercareTemplate: ref(''),
    aftercareTemplates: [],
    redeemCode: ref(''),
    redeemBusy: ref(false),
    consentAccepted: ref(false),
    privacyPolicyOpen: ref(false),
    forgotPasswordMode: ref(false),
    resetEmail: ref(''),
    resetBusy: ref(false),
    resetMessage: ref(''),
    resetError: ref(''),
    resetConfirmMode: ref(false),
    resetUid: ref(''),
    resetToken: ref(''),
    newPassword: ref(''),
    newPasswordConfirm: ref(''),
    resetConfirmBusy: ref(false),
    resetConfirmError: ref(''),
    resetConfirmDone: ref(false),
    studioInfo: ref({}),
    landingServices: ref([]),
    landingPortfolio: ref([]),
    clientPreview: ref(false),
    enterClientPreview: noop,
    exitClientPreview: noop,
    financialForm: ref({ amount_received: '', amount_spent: '' }),
    financialsBusy: ref(false),
    saveBookingFinancials: noop,
    bookingProfitPreview: computed(() => 0),
    toast: ref(''),
    pageError: ref(''),
    loading: ref(false),
    userName: ref('Косметолог'),
    userInitial: ref('К'),
    staffTitle: ref('Здравствуйте'),
    todayLabel: ref('Сегодня'),
    formatNotificationDate: vi.fn(() => 'сегодня'),
    loadDashboard: noop,
    showToast: noop,
    logout: noop,
    submitAuth: noop,
    goToRole: noop,
    goToStaffSection: noop,
    goToClientSection: noop,
    openBooking: noop,
    cancelBooking: noop,
    confirmBooking: noop,
    completeBooking: noop,
    markRead: noop,
    markNotificationRead: noop,
    openBookingDetails: noop,
    contactUrl: vi.fn(() => ''),
    openGiftCertificate: noop,
    createGiftCertificate: noop,
    issueGiftCertificate: noop,
    copyCertificateCode: noop,
    saveProfile: noop,
    editService: noop,
    saveService: noop,
    closeServiceEditor: noop,
    selectServiceFile: noop,
    archiveService: noop,
    editSchedule: noop,
    saveSchedule: noop,
    toggleSchedule: noop,
    removeSchedule: noop,
    saveException: noop,
    deleteException: noop,
    saveExpense: noop,
    deleteExpense: noop,
    joinWaitlist: noop,
    clientConfirmVisit: noop,
    requestReschedule: noop,
    resolveReschedule: noop,
    saveRescheduledBooking: noop,
    saveVisitNotes: noop,
    sendAftercare: noop,
    applyAftercareTemplate: noop,
    downloadCalendar: noop,
    redeemCertificate: noop,
    openPortfolioWork: noop,
    uploadPortfolioWork: noop,
    deletePortfolioWork: noop,
    togglePortfolioLike: noop,
    selectPortfolioFile: noop,
    submitPasswordChange: noop,
    resendVerificationEmail: noop,
    submitForgotPassword: noop,
    submitPasswordResetConfirm: noop,
    ...overrides,
  }
}

describe('staff client preview and financial UI', () => {
  let app
  let container

  beforeEach(() => {
    setLocale('ru')
  })

  function mount(overrides = {}) {
    globalThis.__mockZakolyuka = baseMock(overrides)
    container = document.createElement('div')
    document.body.append(container)
    app = createApp(App)
    app.mount(container)
  }

  afterEach(() => {
    if (app) app.unmount()
    if (container) container.remove()
    app = null
    container = null
    delete globalThis.__mockZakolyuka
  })

  it('shows a clear preview banner with a return action instead of the staff board', async () => {
    const exitClientPreview = vi.fn()
    mount({ clientPreview: ref(true), exitClientPreview })

    expect(container.querySelector('.staff-board')).toBeNull()
    const clientBoard = container.querySelector('.client-board')
    expect(clientBoard).not.toBeNull()
    const banner = clientBoard.querySelector('.preview-banner')
    expect(banner).not.toBeNull()
    expect(banner.textContent).toContain('Просмотр глазами клиента')
    const returnButton = banner.querySelector('button')
    expect(returnButton.textContent).toContain('Вернуться в кабинет')

    returnButton.click()
    await nextTick()
    expect(exitClientPreview).toHaveBeenCalledOnce()
  })

  it('shows the client preview switch only for a cosmetologist', () => {
    const enterClientPreview = vi.fn()
    mount({ staffActive: ref('Расписание'), enterClientPreview })
    const previewButton = container.querySelector('.preview-switch')
    expect(previewButton).not.toBeNull()
    expect(previewButton.textContent).toContain('Перейти в клиента')
    previewButton.click()
    expect(enterClientPreview).toHaveBeenCalledOnce()
    app.unmount()
    container.remove()

    mount({
      staffActive: ref('Расписание'),
      user: ref({ role: 'client', username: 'client' }),
    })
    expect(container.querySelector('.preview-switch')).toBeNull()
  })

  it('renders service price range, unit, and price dependence note', () => {
    mount({
      staffActive: ref('Услуги'),
      services: ref([{
        id: 1,
        title: 'Пилинг',
        description: 'Обновление кожи',
        contraindications: '',
        duration: '45 мин',
        durationMinutes: 45,
        price: 1200,
        priceMin: 1200,
        priceMax: 1800,
        priceUnit: 'за процедуру',
        priceNote: PRICE_NOTE,
        materialCost: 250,
        isActive: true,
        hasImage: false,
        image: 'data:image/jpeg;base64,AA==',
      }]),
    })

    const text = container.textContent.replace(/\u00a0/g, ' ')
    expect(text).toContain('1 200–1 800 ₴ · за процедуру')
    expect(text).toContain(PRICE_NOTE)
  })

  it('renders completed visit financial inputs, profit, and price range', async () => {
    const saveBookingFinancials = vi.fn()
    mount({
      staffActive: ref('Расписание'),
      bookingDetail: ref({
        id: 5,
        clientName: 'Мария Коваленко',
        serviceName: 'Чистка лица',
        dateLabel: '18 декабря',
        timeLabel: '12:00',
        status: 'completed',
        statusLabel: 'Завершена',
        client_email: 'maria@example.com',
        contact_method: 'telegram',
        contact_value: '@maria',
        total_price: 1000,
        price_max: 1500,
        price_unit: 'за 1 мл',
        material_cost: 300,
        certificate_amount: 0,
        amount_due: 1000,
        reschedule_requested: false,
        serviceDescription: '',
        serviceContraindications: '',
        client_care_notes: '',
        aftercare_instructions: '',
      }),
      financialForm: ref({ amount_received: 1200, amount_spent: 300 }),
      bookingProfitPreview: computed(() => 900),
      saveBookingFinancials,
    })

    const text = container.textContent.replace(/\u00a0/g, ' ')
    expect(text).toContain('1 000–1 500 ₴ · за 1 мл')
    expect(text).toContain('Условия цены')
    expect(text).toContain(PRICE_NOTE)
    const box = container.querySelector('.financial-entry-box')
    expect(box).not.toBeNull()
    expect(box.textContent).toContain('Прибыль по визиту')
    expect(box.textContent).toContain('900 ₴')
    const inputs = box.querySelectorAll('.financial-grid input')
    expect(inputs[0].value).toBe('1200')
    expect(inputs[1].value).toBe('300')

    box.querySelector('.primary-button').click()
    await nextTick()
    expect(saveBookingFinancials).toHaveBeenCalledOnce()
  })
})
