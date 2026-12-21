import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { apiRequest, clearTokens, hasSession, logout as revokeSession, signIn, signUp } from './api'
import { aftercareTemplates, studioPhotos } from './data'
import { locale, t } from './i18n'
import { PRICE_NOTE_FALLBACK, formatBookingPrice, formatPriceRange, formatServicePrice } from './pricing'

const intlLocale = () => (locale.value === 'uk' ? 'uk-UA' : 'ru-RU')

const imageSet = [studioPhotos.facial, studioPhotos.peel, studioPhotos.care, studioPhotos.massage]
const statusLabels = {
  pending: 'Ожидает подтверждения',
  confirmed: 'Подтверждена',
  completed: 'Завершена',
  cancelled: 'Отменена',
}

function localDate(date = new Date()) {
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

function currentWeekRange() {
  const start = new Date()
  start.setDate(start.getDate() - ((start.getDay() + 6) % 7))
  const end = new Date(start)
  end.setDate(end.getDate() + 6)
  return { from: localDate(start), to: localDate(end) }
}

function displayDate(value) {
  return new Date(`${value}T12:00:00`).toLocaleDateString(intlLocale(), { day: 'numeric', month: 'long' })
}

function formatNotificationDate(value) {
  return new Date(value).toLocaleString(intlLocale(), { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })
}

function resultList(value) {
  return Array.isArray(value) ? value : (value?.results || [])
}

const LANDING_FIELDS = [
  'name', 'address', 'phone', 'email', 'instagram', 'telegram', 'working_hours', 'map_url',
  'hero_title', 'hero_subtitle', 'services_title', 'services_empty_text',
  'works_title', 'works_lead', 'payment_note',
]

function emptyLandingForm(info = {}) {
  return Object.fromEntries(LANDING_FIELDS.map((field) => [field, info[field] || '']))
}

export { PRICE_NOTE_FALLBACK, formatBookingPrice, formatPriceRange, formatServicePrice }

export function mapService(item, index) {
  const priceMin = Number(item.price_min ?? item.price ?? 0)
  const priceMax = Number(item.price_max ?? item.price_min ?? item.price ?? 0)
  return {
    id: item.id,
    title: item.name,
    description: item.description,
    contraindications: item.contraindications || '',
    duration: `${item.duration_minutes} ${t('мин')}`,
    durationMinutes: item.duration_minutes,
    price: priceMin,
    priceMin,
    priceMax,
    priceUnit: item.price_unit || 'за процедуру',
    priceNote: item.price_note || PRICE_NOTE_FALLBACK,
    materialCost: Number(item.material_cost || 0),
    isActive: item.is_active,
    hasImage: Boolean(item.image),
    image: item.image || imageSet[index % imageSet.length],
  }
}

export function filterStaffBookings(bookings, search, status) {
  const query = search.trim().toLocaleLowerCase('ru-RU')
  return bookings.filter((booking) => {
    const matchesStatus = status === 'all'
      || (status === 'reschedule'
        ? booking.reschedule_requested
        : booking.status === status)
    const matchesSearch = !query || [
      booking.clientName,
      booking.client_email,
      booking.contact_value,
      booking.serviceName,
    ].join(' ').toLocaleLowerCase('ru-RU').includes(query)
    return matchesStatus && matchesSearch
  })
}

export function useZakolyuka() {
  let availabilityRequestId = 0
  const isStaff = window.location.pathname.replace(/\/+$/, '') === '/staff'
  const todayDate = localDate()
  const authReady = ref(false)
  const user = ref(null)
  const authError = ref('')
  const authBusy = ref(false)
  const registerMode = ref(false)
  const username = ref('')
  const email = ref('')
  const password = ref('')
  const firstName = ref('')
  const lastName = ref('')
  const staffActive = ref('Обзор')
  const clientActive = ref('Главная')
  const services = ref([])
  const bookings = ref([])
  const schedules = ref([])
  const exceptions = ref([])
  const notifications = ref([])
  const certificateOrders = ref([])
  const portfolioWorks = ref([])
  const portfolioForm = ref({ title: '', caption: '' })
  const portfolioFile = ref(null)
  const portfolioPreview = ref(null)
  const portfolioBusy = ref(false)
  const statistics = ref({})
  const monthlyStatistics = ref({})
  const revenue = ref({})
  const profitSummary = ref({})
  const overviewRevenue = ref({})
  const popularServiceStats = ref([])
  const statsPeriod = ref('month')
  const revenueChart = ref({ labels: [], values: [] })
  const scheduleExportRange = ref(currentWeekRange())
  const scheduleExportBusy = ref(false)
  const expenses = ref([])
  const expenseForm = ref({ date: localDate(), amount: '', category: 'materials', description: '' })
  const staffBookingSearch = ref('')
  const staffBookingStatus = ref('all')
  const clientPreview = ref(false)
  const clientSearch = ref('')
  const selectedClient = ref(null)
  const bookingBusy = ref(false)
  const waitlistJoined = ref(false)
  const visitNotesBusy = ref(false)
  const financialsBusy = ref(false)
  const financialForm = ref({ amount_received: '', amount_spent: '' })
  const selectedAftercareTemplate = ref('')
  const availableSlots = ref([])
  const selectedDate = ref(localDate(new Date(Date.now() + 86400000)))
  const selectedTime = ref('')
  const selectedServiceId = ref('')
  const bookingOpen = ref(false)
  const bookingContactMethod = ref('telegram')
  const bookingContactValue = ref('')
  const bookingDetail = ref(null)
  const rescheduleForm = ref({ date: '', start_time: '' })
  const giftCertificateOpen = ref(false)
  const giftCertificateBusy = ref(false)
  const giftCertificateForm = ref({ amount: 1000, recipient_name: '', recipient_email: '', message: '' })
  const toast = ref('')
  const pageError = ref('')
  const loading = ref(false)
  const availabilityLoading = ref(false)
  const serviceEditorOpen = ref(false)
  const profileForm = ref({ email: '', first_name: '', last_name: '', care_notes: '', telegram_chat_id: '' })
  const consentAccepted = ref(false)
  const privacyPolicyOpen = ref(false)
  const forgotPasswordMode = ref(false)
  const resetEmail = ref('')
  const resetBusy = ref(false)
  const resetMessage = ref('')
  const resetError = ref('')
  const routeParams = new URLSearchParams(window.location.search)
  const resetConfirmMode = ref(window.location.pathname.replace(/\/+$/, '') === '/reset-password')
  const resetUid = ref(routeParams.get('uid') || '')
  const resetToken = ref(routeParams.get('token') || '')
  const newPassword = ref('')
  const newPasswordConfirm = ref('')
  const resetConfirmBusy = ref(false)
  const resetConfirmError = ref('')
  const resetConfirmDone = ref(false)
  const passwordForm = ref({ old_password: '', new_password: '', confirm_password: '' })
  const passwordBusy = ref(false)
  const passwordError = ref('')
  const passwordSuccess = ref('')
  const deleteAccountOpen = ref(false)
  const deleteAccountPassword = ref('')
  const deleteAccountBusy = ref(false)
  const deleteAccountError = ref('')
  const studioInfo = ref({
    name: 'Zakolyuka', address: '', phone: '', email: '', instagram: '', telegram: '',
    working_hours: '', map_url: '', telegram_bot_username: '',
    hero_title: '', hero_subtitle: '', services_title: '', services_empty_text: '',
    works_title: '', works_lead: '', payment_note: '',
  })
  const landingForm = ref(emptyLandingForm())
  const landingBusy = ref(false)
  const landingServices = ref([])
  const landingPortfolio = ref([])
  const redeemCode = ref('')
  const redeemBusy = ref(false)
  const serviceForm = ref({ id: '', name: '', description: '', contraindications: '', price_min: '', price_max: '', price_unit: 'за процедуру', material_cost: 0, duration_minutes: 60, image: '' })
  const serviceFile = ref(null)
  const serviceImagePreview = ref('')
  const scheduleForm = ref({ id: '', weekday: 0, start_time: '09:00', end_time: '17:00', is_active: true })
  const exceptionForm = ref({ id: '', date: todayDate, is_day_off: true, start_time: '', end_time: '', reason: '' })

  async function goToStaffSection(section) {
    staffActive.value = section
    await nextTick()
    document.querySelector('.staff-board .board-content')?.scrollTo({ top: 0, behavior: 'smooth' })
  }

  async function goToClientSection(section) {
    clientActive.value = section
    await nextTick()
    document.querySelector('.client-board .board-content')?.scrollTo({ top: 0, behavior: 'smooth' })
  }

  const canAccessDashboard = computed(() => user.value && (
    (isStaff && user.value.role === 'cosmetologist') ||
    (!isStaff && user.value.role === 'client')
  ))
  const selectedService = computed(() => services.value.find((service) => service.id === selectedServiceId.value) || null)
  const unread = computed(() => notifications.value.filter((item) => !item.is_read).length)
  const userName = computed(() => user.value?.first_name || user.value?.username || t('Гость'))
  const userInitial = computed(() => (userName.value.trim()[0] || 'Z').toLocaleUpperCase('ru-RU'))
  const staffTitle = computed(() => t('Добрый день, {name}', { name: userName.value }))
  const todayLabel = computed(() => new Date().toLocaleDateString(intlLocale(), { weekday: 'long', day: 'numeric', month: 'long' }))
  const mappedBookings = computed(() => bookings.value.map((booking) => {
    const service = services.value.find((item) => item.id === booking.service)
    return {
      ...booking,
      serviceName: service?.title || t('Услуга'),
      clientName: booking.client_name || t('Клиент'),
      dateLabel: displayDate(booking.date),
      statusLabel: statusLabels[booking.status] ? t(statusLabels[booking.status]) : booking.status,
      timeLabel: (booking.start_time || '').slice(0, 5),
    }
  }))
  const activeBookings = computed(() => mappedBookings.value
    .filter((booking) => ['pending', 'confirmed'].includes(booking.status) && booking.date >= todayDate)
    .sort((a, b) => `${a.date} ${a.start_time}`.localeCompare(`${b.date} ${b.start_time}`)))
  const appointment = computed(() => activeBookings.value[0] || null)
  const staffBookings = computed(() => activeBookings.value.slice(0, 5))
  const allStaffBookings = computed(() => activeBookings.value)
  const filteredStaffBookings = computed(() => filterStaffBookings(
    allStaffBookings.value,
    staffBookingSearch.value,
    staffBookingStatus.value,
  ))
  const bookingsRescheduleCount = computed(() => activeBookings.value.filter((booking) => booking.reschedule_requested).length)
  const clientBookings = computed(() => mappedBookings.value
    .sort((a, b) => `${b.date} ${b.start_time}`.localeCompare(`${a.date} ${a.start_time}`)))
  const completedStaffBookings = computed(() => mappedBookings.value
    .filter((booking) => booking.status === 'completed')
    .sort((a, b) => `${b.completed_on || b.date} ${b.start_time}`.localeCompare(`${a.completed_on || a.date} ${a.start_time}`)))
  const historyBookings = computed(() => mappedBookings.value
    .filter((booking) => !['pending', 'confirmed'].includes(booking.status) || booking.date < todayDate)
    .sort((a, b) => `${b.date} ${b.start_time}`.localeCompare(`${a.date} ${a.start_time}`)))
  const clients = computed(() => {
    const byClient = new Map()
    for (const booking of bookings.value) {
      const item = byClient.get(booking.client) || {
        id: booking.client,
        name: booking.client_name || t('Клиент'),
        email: booking.client_email || '',
        careNotes: booking.client_care_notes || '',
        visits: 0,
        history: [],
        lastVisit: booking.date,
        contact: '',
      }
      item.visits += 1
      item.history.push({ ...booking, dateLabel: displayDate(booking.date), serviceName: services.value.find((service) => service.id === booking.service)?.title || t('Услуга') })
      if (booking.date > item.lastVisit) item.lastVisit = booking.date
      if (!item.careNotes && booking.client_care_notes) item.careNotes = booking.client_care_notes
      if (!item.contact && booking.contact_value) item.contact = `${booking.contact_method === 'instagram' ? 'Instagram' : 'Telegram'}: ${booking.contact_value}`
      byClient.set(booking.client, item)
    }
    return [...byClient.values()].map((client) => ({
      ...client,
      lastVisitLabel: displayDate(client.lastVisit),
      history: client.history.sort((a, b) => `${b.date} ${b.start_time}`.localeCompare(`${a.date} ${a.start_time}`)),
    })).sort((a, b) => b.visits - a.visits)
  })
  const filteredClients = computed(() => {
    const query = clientSearch.value.trim().toLocaleLowerCase('ru-RU')
    if (!query) return clients.value
    return clients.value.filter((client) => [client.name, client.email, client.contact, client.careNotes].join(' ').toLocaleLowerCase('ru-RU').includes(query))
  })

  const bookingProfitPreview = computed(() => {
    const booking = bookingDetail.value
    if (!booking) return 0
    const receivedValue = financialForm.value.amount_received
    const spentValue = financialForm.value.amount_spent
    const received = receivedValue !== '' && receivedValue !== null && receivedValue !== undefined
      ? Number(receivedValue)
      : Number(booking.amount_received ?? booking.total_price ?? 0)
    const spent = spentValue !== '' && spentValue !== null && spentValue !== undefined
      ? Number(spentValue)
      : Number(booking.amount_spent ?? booking.material_cost ?? 0)
    return (Number.isFinite(received) ? received : 0) - (Number.isFinite(spent) ? spent : 0)
  })

  function analyticsRange() {
    const end = new Date()
    const start = new Date(end)
    if (statsPeriod.value === 'week') start.setDate(start.getDate() - 6)
    else if (statsPeriod.value === 'month') start.setDate(1)
    else if (statsPeriod.value === 'quarter') start.setMonth(start.getMonth() - 2, 1)
    else start.setMonth(0, 1)
    return { from: localDate(start), to: localDate(end) }
  }

  async function loadAnalytics() {
    if (!isStaff || !user.value) return
    const { from, to } = analyticsRange()
    const params = `date_from=${from}&date_to=${to}`
    const [statsData, revenueData, profitData, popularData, chartData, expenseData] = await Promise.all([
      apiRequest(`/bookings/bookings/statistics/?${params}`),
      apiRequest(`/bookings/bookings/revenue/?${params}`),
      apiRequest(`/bookings/bookings/profit/?${params}`),
      apiRequest(`/bookings/bookings/popular_services/?${params}`),
      apiRequest(`/bookings/bookings/revenue_chart/?${params}`),
      apiRequest(`/bookings/expenses/?${params}`),
    ])
    monthlyStatistics.value = statsData
    revenue.value = revenueData
    profitSummary.value = profitData
    popularServiceStats.value = resultList(popularData)
    revenueChart.value = chartData
    expenses.value = resultList(expenseData)
  }

  async function loadOverviewRevenue() {
    if (!isStaff || !user.value) return
    const today = localDate()
    const monthStart = `${today.slice(0, 7)}-01`
    overviewRevenue.value = await apiRequest(
      `/bookings/bookings/revenue/?date_from=${monthStart}&date_to=${today}`,
    )
  }
  const popularServices = computed(() => {
    if (!popularServiceStats.value.length) return services.value.slice(0, 4)
    return popularServiceStats.value.map((entry) => {
      const service = services.value.find((item) => item.title === entry.service__name)
      return service ? { ...service, bookingCount: entry.booking_count } : null
    }).filter(Boolean)
  })

  function showToast(message) {
    toast.value = message
    window.clearTimeout(showToast.timer)
    showToast.timer = window.setTimeout(() => { toast.value = '' }, 3000)
  }

  function routeForRole(role) {
    const expectedPath = role === 'cosmetologist' ? '/staff' : '/'
    if (window.location.pathname !== expectedPath && !(expectedPath === '/' && window.location.pathname === '/')) {
      window.location.assign(expectedPath)
      return false
    }
    return true
  }

  async function loadDashboard() {
    if (!user.value) return
    loading.value = true
    pageError.value = ''
    try {
    const [serviceData, bookingData] = await Promise.all([
        apiRequest('/services/services/'),
        apiRequest('/bookings/bookings/'),
      ])
      services.value = resultList(serviceData).map(mapService)
      bookings.value = resultList(bookingData)
      if (!selectedServiceId.value && services.value.length) selectedServiceId.value = services.value[0].id
      if (!profileForm.value.email && user.value) {
        profileForm.value = { email: user.value.email || '', first_name: user.value.first_name || '', last_name: user.value.last_name || '', care_notes: user.value.care_notes || '', telegram_chat_id: user.value.telegram_chat_id || '' }
      }

      if (isStaff) {
        const [statsData, scheduleData, exceptionData, certificateData, portfolioData, notificationData] = await Promise.all([
          apiRequest('/bookings/bookings/statistics/'),
          apiRequest('/schedule/schedule/'),
          apiRequest('/schedule/exceptions/'),
          apiRequest('/gift-certificates/certificates/'),
          apiRequest('/portfolio/works/'),
          apiRequest('/notifications/notification/'),
        ])
        statistics.value = statsData
        schedules.value = resultList(scheduleData)
        exceptions.value = resultList(exceptionData)
        certificateOrders.value = resultList(certificateData)
        portfolioWorks.value = resultList(portfolioData)
        notifications.value = resultList(notificationData)
        await Promise.all([loadAnalytics(), loadOverviewRevenue()])
      } else {
        const [notificationData, certificateData, portfolioData] = await Promise.all([
          apiRequest('/notifications/notification/'),
          apiRequest('/gift-certificates/certificates/'),
          apiRequest('/portfolio/works/'),
        ])
        notifications.value = resultList(notificationData)
        certificateOrders.value = resultList(certificateData)
        portfolioWorks.value = resultList(portfolioData)
      }
    } catch (error) {
      pageError.value = error.message || t('Не удалось загрузить данные. Попробуйте обновить страницу.')
      if (error.status === 401) {
        clearTokens()
        user.value = null
      }
    } finally {
      loading.value = false
    }
  }

  async function loadAvailability() {
    if (!selectedServiceId.value || !selectedDate.value || !bookingOpen.value) return
    const requestId = ++availabilityRequestId
    availabilityLoading.value = true
    pageError.value = ''
    try {
      const query = new URLSearchParams({ date: selectedDate.value, service: selectedServiceId.value })
      const result = await apiRequest(`/schedule/availability/?${query}`)
      if (requestId !== availabilityRequestId) return
      availableSlots.value = result.slots || []
      if (!availableSlots.value.includes(selectedTime.value)) selectedTime.value = availableSlots.value[0] || ''
    } catch (error) {
      if (requestId !== availabilityRequestId) return
      availableSlots.value = []
      pageError.value = error.message || t('Не удалось загрузить свободное время.')
    } finally {
      if (requestId === availabilityRequestId) availabilityLoading.value = false
    }
  }

  async function loadPublicLanding() {
    const [studioResult, serviceResult, portfolioResult] = await Promise.allSettled([
      apiRequest('/studio/'),
      apiRequest('/services/services/'),
      apiRequest('/portfolio/works/'),
    ])
    if (studioResult.status === 'fulfilled' && studioResult.value) {
      studioInfo.value = { ...studioInfo.value, ...studioResult.value }
      if (isStaff && user.value?.role === 'cosmetologist') {
        landingForm.value = emptyLandingForm(studioInfo.value)
      }
    }
    if (serviceResult.status === 'fulfilled') {
      landingServices.value = resultList(serviceResult.value).map(mapService)
    }
    if (portfolioResult.status === 'fulfilled') {
      landingPortfolio.value = resultList(portfolioResult.value)
    }
  }

  async function saveLanding() {
    if (landingBusy.value) return
    landingBusy.value = true
    try {
      const updated = await apiRequest('/studio/', {
        method: 'PATCH',
        body: JSON.stringify(landingForm.value),
      })
      studioInfo.value = { ...studioInfo.value, ...updated }
      landingForm.value = emptyLandingForm(studioInfo.value)
      showToast(t('Оформление сайта сохранено'))
    } catch (error) {
      showToast(error.message || t('Не удалось сохранить оформление сайта'))
    } finally {
      landingBusy.value = false
    }
  }

  async function submitAuth() {
    authBusy.value = true
    authError.value = ''
    if (registerMode.value && !consentAccepted.value) {
      authError.value = t('Подтвердите согласие на обработку персональных данных.')
      authBusy.value = false
      return
    }
    try {
      if (registerMode.value) {
        user.value = await signUp({
          username: username.value,
          email: email.value,
          password: password.value,
          first_name: firstName.value,
          last_name: lastName.value,
          consent_accepted: consentAccepted.value,
        })
        showToast(t('Аккаунт создан. Мы отправили письмо для подтверждения email.'))
      } else {
        user.value = await signIn(username.value, password.value)
      }
      profileForm.value = { email: user.value.email || '', first_name: user.value.first_name || '', last_name: user.value.last_name || '', care_notes: user.value.care_notes || '', telegram_chat_id: user.value.telegram_chat_id || '' }
      if (routeForRole(user.value.role)) await Promise.all([loadDashboard(), loadPublicLanding()])
    } catch (error) {
      authError.value = error.message || t('Не удалось войти. Проверьте логин и пароль.')
    } finally {
      authBusy.value = false
    }
  }

  async function submitForgotPassword() {
    if (resetBusy.value) return
    resetBusy.value = true
    resetMessage.value = ''
    resetError.value = ''
    try {
      const result = await apiRequest('/auth/password/reset/', {
        method: 'POST',
        body: JSON.stringify({ email: resetEmail.value.trim() }),
      }, false)
      resetMessage.value = result?.detail || t('Если аккаунт с таким email существует, письмо с инструкциями отправлено.')
    } catch (error) {
      resetError.value = error.message || t('Не удалось отправить письмо для восстановления пароля.')
    } finally {
      resetBusy.value = false
    }
  }

  async function submitPasswordResetConfirm() {
    if (resetConfirmBusy.value) return
    resetConfirmError.value = ''
    if (newPassword.value !== newPasswordConfirm.value) {
      resetConfirmError.value = t('Пароли не совпадают.')
      return
    }
    resetConfirmBusy.value = true
    try {
      const result = await apiRequest('/auth/password/reset/confirm/', {
        method: 'POST',
        body: JSON.stringify({
          uid: resetUid.value,
          token: resetToken.value,
          new_password: newPassword.value,
        }),
      }, false)
      resetConfirmDone.value = true
      newPassword.value = ''
      newPasswordConfirm.value = ''
      showToast(result?.detail || t('Пароль обновлён.'))
    } catch (error) {
      resetConfirmError.value = error.message || t('Ссылка восстановления недействительна или истекла.')
    } finally {
      resetConfirmBusy.value = false
    }
  }

  async function submitPasswordChange() {
    if (passwordBusy.value) return
    passwordError.value = ''
    passwordSuccess.value = ''
    if (passwordForm.value.new_password !== passwordForm.value.confirm_password) {
      passwordError.value = t('Новые пароли не совпадают.')
      return
    }
    passwordBusy.value = true
    try {
      const result = await apiRequest('/auth/password/change/', {
        method: 'POST',
        body: JSON.stringify({
          old_password: passwordForm.value.old_password,
          new_password: passwordForm.value.new_password,
        }),
      })
      passwordForm.value = { old_password: '', new_password: '', confirm_password: '' }
      passwordSuccess.value = result?.detail || t('Пароль изменён.')
      showToast(passwordSuccess.value)
    } catch (error) {
      passwordError.value = error.message || t('Не удалось изменить пароль.')
    } finally {
      passwordBusy.value = false
    }
  }

  async function resendVerificationEmail() {
    try {
      const result = await apiRequest('/auth/resend-verification/', { method: 'POST' })
      showToast(result?.detail || t('Письмо для подтверждения отправлено.'))
    } catch (error) {
      showToast(error.message || t('Не удалось отправить письмо.'))
    }
  }

  async function logout() {
    await revokeSession()
    user.value = null
    services.value = []
    bookings.value = []
    notifications.value = []
    certificateOrders.value = []
    portfolioWorks.value = []
    profileForm.value = { email: '', first_name: '', last_name: '', care_notes: '', telegram_chat_id: '' }
    landingForm.value = emptyLandingForm()
    clientPreview.value = false
    if (isStaff) window.location.assign('/')
  }

  async function book() {
    if (bookingBusy.value) return
    if (!selectedService.value || !selectedTime.value || !bookingContactValue.value.trim()) {
      showToast(t("Выберите услугу, время и укажите Instagram или Telegram"))
      return
    }
    bookingBusy.value = true
    try {
      if ((profileForm.value.care_notes || '') !== (user.value?.care_notes || '')) {
        const updated = await apiRequest('/auth/me/', { method: 'PATCH', body: JSON.stringify({ care_notes: profileForm.value.care_notes || '' }) })
        user.value = { ...user.value, ...updated }
      }
      await apiRequest('/bookings/bookings/', {
        method: 'POST',
        body: JSON.stringify({ service: selectedServiceId.value, date: selectedDate.value, start_time: selectedTime.value, contact_method: bookingContactMethod.value, contact_value: bookingContactValue.value.trim() }),
      })
      bookingOpen.value = false
      bookingContactValue.value = ''
      await loadDashboard()
      showToast(t("Заявка на запись отправлена"))
    } catch (error) {
      const message = error.status === 409 || /conflict|overlap|already|занят|пересека/i.test(error.message || '')
        ? t('Это время уже заняли. Выберите другой свободный слот.')
        : (error.message || t("Не удалось создать запись"))
      showToast(message)
      await loadAvailability()
    } finally {
      bookingBusy.value = false
    }
  }

  async function cancelBooking(id = appointment.value?.id) {
    if (!id) return
    try {
      await apiRequest(`/bookings/bookings/${id}/cancel/`, { method: 'POST' })
      await loadDashboard()
      showToast(t('Запись отменена'))
    } catch (error) {
      showToast(error.message || t('Не удалось отменить запись'))
    }
  }

  async function confirmBooking(id) {
    try {
      await apiRequest(`/bookings/bookings/${id}/confirm/`, { method: 'POST' })
      await loadDashboard()
      showToast(t('Запись подтверждена'))
    } catch (error) {
      showToast(error.message || t('Не удалось подтвердить запись'))
    }
  }

  async function completeBooking(id) {
    try {
      await apiRequest(`/bookings/bookings/${id}/complete/`, { method: 'POST' })
      await loadDashboard()
      showToast(t('Визит завершён. Внесите полученную сумму и расходы в разделе «Записи».'))
    } catch (error) {
      showToast(error.message || t('Не удалось обновить статус'))
    }
  }

  async function clientConfirmVisit(id) {
    try {
      await apiRequest(`/bookings/bookings/${id}/client_confirm/`, { method: 'POST' })
      await loadDashboard()
      showToast(t('Вы подтвердили визит'))
    } catch (error) {
      showToast(error.message || t('Не удалось подтвердить визит'))
    }
  }

  async function requestReschedule(id) {
    try {
      await apiRequest(`/bookings/bookings/${id}/request_reschedule/`, { method: 'POST' })
      await loadDashboard()
      showToast(t('Запрос на перенос отправлен косметологу'))
    } catch (error) {
      showToast(error.message || t('Не удалось запросить перенос'))
    }
  }

  async function resolveReschedule(id) {
    try {
      await apiRequest(`/bookings/bookings/${id}/resolve_reschedule/`, { method: 'POST' })
      await loadDashboard()
      showToast(t('Запрос отмечен обработанным'))
    } catch (error) {
      showToast(error.message || t('Не удалось обновить запрос'))
    }
  }

  async function saveRescheduledBooking() {
    if (!bookingDetail.value) return
    try {
      const updated = await apiRequest(`/bookings/bookings/${bookingDetail.value.id}/`, {
        method: 'PATCH',
        body: JSON.stringify(rescheduleForm.value),
      })
      bookingDetail.value = { ...bookingDetail.value, ...updated }
      await loadDashboard()
      showToast(t('Визит перенесён, клиенту отправлено уведомление'))
    } catch (error) {
      showToast(error.message || t('Не удалось перенести визит'))
    }
  }

  async function saveVisitNotes() {
    if (!bookingDetail.value || visitNotesBusy.value) return
    visitNotesBusy.value = true
    try {
      const updated = await apiRequest(`/bookings/bookings/${bookingDetail.value.id}/visit_notes/`, {
        method: 'PATCH',
        body: JSON.stringify({
          cosmetologist_notes: bookingDetail.value.cosmetologist_notes || '',
          aftercare_instructions: bookingDetail.value.aftercare_instructions || '',
          next_visit_date: bookingDetail.value.next_visit_date || null,
        }),
      })
      bookingDetail.value = { ...bookingDetail.value, ...updated }
      showToast(t('Заметки и рекомендации сохранены'))
      await loadDashboard()
    } catch (error) {
      showToast(error.message || t('Не удалось сохранить заметки'))
    } finally {
      visitNotesBusy.value = false
    }
  }

  function applyAftercareTemplate() {
    const template = aftercareTemplates.find((item) => item.label === selectedAftercareTemplate.value)
    if (template && bookingDetail.value) {
      bookingDetail.value.aftercare_instructions = t(template.text)
    }
  }

  async function sendAftercare() {
    if (!bookingDetail.value || visitNotesBusy.value) return
    visitNotesBusy.value = true
    try {
      await apiRequest(`/bookings/bookings/${bookingDetail.value.id}/visit_notes/`, {
        method: 'PATCH',
        body: JSON.stringify({
          cosmetologist_notes: bookingDetail.value.cosmetologist_notes || '',
          aftercare_instructions: bookingDetail.value.aftercare_instructions || '',
          next_visit_date: bookingDetail.value.next_visit_date || null,
        }),
      })
      await apiRequest(`/bookings/bookings/${bookingDetail.value.id}/send_aftercare/`, {
        method: 'POST',
      })
      await loadDashboard()
      showToast(t('Рекомендации отправлены клиенту по электронной почте'))
    } catch (error) {
      showToast(error.message || t('Не удалось отправить рекомендации'))
    } finally {
      visitNotesBusy.value = false
    }
  }

  async function exportSchedule() {
    if (scheduleExportBusy.value) return
    scheduleExportBusy.value = true
    try {
      const params = new URLSearchParams({
        date_from: scheduleExportRange.value.from,
        date_to: scheduleExportRange.value.to,
      })
      const blob = await apiRequest(
        `/bookings/bookings/export_schedule/?${params}`,
        { responseType: 'blob' },
      )
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = `zakolyuka-${scheduleExportRange.value.from}-${scheduleExportRange.value.to}.csv`
      link.click()
      window.setTimeout(() => URL.revokeObjectURL(url), 1000)
      showToast(t('Расписание выгружено в CSV'))
    } catch (error) {
      showToast(error.message || t('Не удалось выгрузить расписание'))
    } finally {
      scheduleExportBusy.value = false
    }
  }

  async function saveExpense() {
    const payload = { ...expenseForm.value, amount: Number(expenseForm.value.amount) }
    try {
      await apiRequest('/bookings/expenses/', { method: 'POST', body: JSON.stringify(payload) })
      expenseForm.value = { date: localDate(), amount: '', category: 'materials', description: '' }
      await Promise.all([loadAnalytics(), loadOverviewRevenue()])
      showToast(t('Расход добавлен, прибыль пересчитана'))
    } catch (error) {
      showToast(error.message || t('Не удалось добавить расход'))
    }
  }

  async function deleteExpense(id) {
    try {
      await apiRequest(`/bookings/expenses/${id}/`, { method: 'DELETE' })
      await Promise.all([loadAnalytics(), loadOverviewRevenue()])
      showToast(t('Расход удалён'))
    } catch (error) {
      showToast(error.message || t('Не удалось удалить расход'))
    }
  }

  async function joinWaitlist() {
    if (waitlistJoined.value || !selectedServiceId.value || !selectedDate.value) return
    try {
      await apiRequest('/bookings/waitlist/', {
        method: 'POST',
        body: JSON.stringify({ service: selectedServiceId.value, date: selectedDate.value }),
      })
      waitlistJoined.value = true
      showToast(t('Добавили в лист ожидания. Сообщим, если время освободится.'))
    } catch (error) {
      if (/unique|already|уже/i.test(error.message || '')) waitlistJoined.value = true
      showToast(waitlistJoined.value ? t('Вы уже в листе ожидания на эту дату') : (error.message || t('Не удалось добавить в лист ожидания')))
    }
  }

  function downloadCalendar(booking) {
    const escapeIcs = (text) => String(text || '').replace(/\\/g, '\\\\').replace(/\n/g, '\\n').replace(/,/g, '\\,').replace(/;/g, '\\;')
    const kyivOffset = (date, time) => {
      const [year, month, day] = date.split('-').map(Number)
      const [hour, minute] = time.slice(0, 5).split(':').map(Number)
      const localAsUtc = Date.UTC(year, month - 1, day, hour, minute)
      const formatted = new Intl.DateTimeFormat('en', { timeZone: 'Europe/Kyiv', timeZoneName: 'longOffset', hour: '2-digit' }).formatToParts(new Date(localAsUtc))
      const offset = formatted.find((part) => part.type === 'timeZoneName')?.value || 'GMT+02:00'
      const match = offset.match(/GMT([+-])(\d{2}):(\d{2})/)
      const minutes = match ? (Number(match[2]) * 60 + Number(match[3])) * (match[1] === '+' ? 1 : -1) : 120
      return new Date(localAsUtc - minutes * 60000).toISOString().replace(/[-:]/g, '').replace(/\.\d{3}Z$/, 'Z')
    }
    const start = kyivOffset(booking.date, booking.start_time)
    const end = kyivOffset(booking.date, booking.end_time)
    const content = [
      'BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Zakolyuka//Appointments//RU', 'CALSCALE:GREGORIAN',
      'BEGIN:VEVENT', `UID:${booking.id}@zakolyuka`, `DTSTAMP:${new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d{3}Z$/, 'Z')}`,
      `DTSTART:${start}`, `DTEND:${end}`, `SUMMARY:${escapeIcs(`Zakolyuka — ${booking.serviceName}`)}`,
      `DESCRIPTION:${escapeIcs(t('Визит к косметологу Анастасии. Запорожье.'))}`, t('LOCATION:Запорожье'), 'END:VEVENT', 'END:VCALENDAR',
    ].join('\r\n')
    const url = URL.createObjectURL(new Blob([content], { type: 'text/calendar;charset=utf-8' }))
    const link = document.createElement('a')
    link.href = url
    link.download = `zakolyuka-${booking.date}.ics`
    link.click()
    URL.revokeObjectURL(url)
  }

  async function markNotificationRead(id) {
    try {
      await apiRequest(`/notifications/notification/${id}/mark_read/`, { method: 'POST' })
      const item = notifications.value.find((notification) => notification.id === id)
      if (item) item.is_read = true
    } catch (error) {
      showToast(error.message || t('Не удалось обновить уведомление'))
    }
  }

  async function markRead() {
    try {
      await apiRequest('/notifications/notification/mark_all_read/', { method: 'POST' })
      for (const item of notifications.value) item.is_read = true
      showToast(t('Уведомления прочитаны'))
    } catch (error) {
      showToast(error.message || t('Не удалось отметить уведомления прочитанными'))
    }
  }

  function selectPortfolioFile(event) {
    portfolioFile.value = event.target.files?.[0] || null
  }

  function isPortfolioVideoFile(file) {
    return file.type.startsWith('video/') || /\.(mp4|webm|mov|m4v)$/i.test(file.name)
  }

  async function uploadPortfolioWork() {
    if (!portfolioForm.value.title.trim() || !portfolioFile.value) {
      showToast(t("Добавьте фото или видео и название работы"))
      return
    }
    const file = portfolioFile.value
    const isVideo = isPortfolioVideoFile(file)
    if (isVideo && file.size > 100 * 1024 * 1024) {
      showToast(t("Видео должно быть меньше 100 МБ"))
      return
    }
    if (!isVideo && file.size > 8 * 1024 * 1024) {
      showToast(t("Фото должно быть меньше 8 МБ"))
      return
    }
    const formData = new FormData()
    formData.append(isVideo ? 'video' : 'image', file)
    formData.append('title', portfolioForm.value.title.trim())
    formData.append('caption', portfolioForm.value.caption.trim())
    portfolioBusy.value = true
    try {
      await apiRequest('/portfolio/works/', { method: 'POST', body: formData })
      portfolioForm.value = { title: '', caption: '' }
      portfolioFile.value = null
      await loadDashboard()
      showToast(isVideo ? t('Видео опубликовано') : t('Работа опубликована'))
    } catch (error) {
      showToast(error.message || t('Не удалось загрузить работу'))
    } finally { portfolioBusy.value = false }
  }

  async function deletePortfolioWork(work) {
    if (!window.confirm(t("Удалить эту работу?"))) return
    try {
      await apiRequest(`/portfolio/works/${work.id}/`, { method: 'DELETE' })
      portfolioPreview.value = null
      await loadDashboard()
    } catch (error) { showToast(error.message) }
  }

  async function togglePortfolioLike(work) {
    try {
      const result = await apiRequest(`/portfolio/works/${work.id}/like/`, { method: 'POST' })
      work.is_liked = result.is_liked
      work.likes_count = result.likes_count
    } catch (error) { showToast(error.message) }
  }

  const portfolioViewsInFlight = new Set()

  function syncPortfolioViews(workId, viewsCount) {
    const update = (item) => {
      if (item && item.id === workId) item.views_count = viewsCount
    }
    update(portfolioPreview.value)
    portfolioWorks.value.forEach(update)
    landingPortfolio.value.forEach(update)
  }

  async function openPortfolioWork(work) {
    portfolioPreview.value = work
    if (portfolioViewsInFlight.has(work.id)) return
    portfolioViewsInFlight.add(work.id)
    try {
      const result = await apiRequest(`/portfolio/works/${work.id}/view/`, { method: 'POST' })
      syncPortfolioViews(work.id, result.views_count)
    } catch (error) {
      /* Keep the gallery preview available if view tracking fails. */
    } finally {
      portfolioViewsInFlight.delete(work.id)
    }
  }

  async function saveProfile() {
    try {
      const previousEmail = user.value?.email
      const updated = await apiRequest('/auth/me/', { method: 'PATCH', body: JSON.stringify(profileForm.value) })
      const emailChanged = previousEmail && updated.email && updated.email.toLowerCase() !== previousEmail.toLowerCase()
      user.value = {
        ...user.value,
        ...updated,
        email_verified: emailChanged ? false : user.value?.email_verified,
      }
      showToast(emailChanged
        ? t('Профиль сохранён. Подтвердите новый email по ссылке из письма.')
        : t('Профиль сохранён'))
    } catch (error) {
      showToast(error.message || t('Не удалось сохранить профиль'))
    }
  }

  async function exportAccountData() {
    try {
      const data = await apiRequest('/auth/export/')
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = `zakolyuka-data-${localDate()}.json`
      document.body.appendChild(link)
      link.click()
      link.remove()
      setTimeout(() => URL.revokeObjectURL(url), 0)
      showToast(t('Данные профиля скачаны'))
    } catch (error) {
      showToast(error.message || t('Не удалось экспортировать данные'))
    }
  }

  function openDeleteAccount() {
    deleteAccountError.value = ''
    deleteAccountPassword.value = ''
    deleteAccountOpen.value = true
  }

  function closeDeleteAccount() {
    deleteAccountOpen.value = false
    deleteAccountPassword.value = ''
    deleteAccountError.value = ''
  }

  async function confirmDeleteAccount() {
    if (deleteAccountBusy.value) return
    if (!deleteAccountPassword.value) {
      deleteAccountError.value = t('Введите пароль для подтверждения.')
      return
    }
    deleteAccountBusy.value = true
    deleteAccountError.value = ''
    try {
      await apiRequest('/auth/account/', {
        method: 'DELETE',
        body: JSON.stringify({ password: deleteAccountPassword.value }),
      })
      clearTokens()
      user.value = null
      services.value = []
      bookings.value = []
      notifications.value = []
      certificateOrders.value = []
      portfolioWorks.value = []
      profileForm.value = { email: '', first_name: '', last_name: '', care_notes: '', telegram_chat_id: '' }
      deleteAccountOpen.value = false
      deleteAccountPassword.value = ''
      showToast(t('Аккаунт удалён'))
      window.location.assign('/')
    } catch (error) {
      deleteAccountError.value = error.message || t('Не удалось удалить аккаунт')
    } finally {
      deleteAccountBusy.value = false
    }
  }

  function openBookingDetails(booking) {
    const service = services.value.find((item) => item.id === booking.service)
    bookingDetail.value = {
      ...booking,
      serviceDescription: service?.description || '',
      serviceContraindications: service?.contraindications || '',
      servicePriceUnit: booking.price_unit || service?.priceUnit || 'за процедуру',
      servicePriceNote: service?.priceNote || PRICE_NOTE_FALLBACK,
    }
    rescheduleForm.value = { date: booking.date, start_time: booking.start_time?.slice(0, 5) || '' }
    financialForm.value = {
      amount_received: booking.amount_received ?? '',
      amount_spent: booking.amount_spent ?? '',
    }
    selectedAftercareTemplate.value = ''
    redeemCode.value = ''
  }

  async function saveBookingFinancials() {
    if (!bookingDetail.value || financialsBusy.value) return
    const payload = {}
    if (financialForm.value.amount_received !== '' && financialForm.value.amount_received !== null) {
      payload.amount_received = Number(financialForm.value.amount_received)
    }
    if (financialForm.value.amount_spent !== '' && financialForm.value.amount_spent !== null) {
      payload.amount_spent = Number(financialForm.value.amount_spent)
    }
    if (!Object.keys(payload).length) {
      showToast(t('Укажите полученную сумму или расходы по визиту'))
      return
    }
    if (Object.values(payload).some((value) => !Number.isFinite(value) || value < 0)) {
      showToast(t('Суммы не могут быть отрицательными'))
      return
    }
    financialsBusy.value = true
    try {
      const updated = await apiRequest(`/bookings/bookings/${bookingDetail.value.id}/financials/`, {
        method: 'PATCH',
        body: JSON.stringify(payload),
      })
      bookingDetail.value = { ...bookingDetail.value, ...updated }
      financialForm.value = {
        amount_received: updated.amount_received ?? '',
        amount_spent: updated.amount_spent ?? '',
      }
      await loadDashboard()
      showToast(t('Финансы визита сохранены. Прибыль: {amount} ₴', { amount: Number(updated.profit || 0).toLocaleString(intlLocale()) }))
    } catch (error) {
      showToast(error.message || t('Не удалось сохранить финансы визита'))
    } finally {
      financialsBusy.value = false
    }
  }

  async function enterClientPreview() {
    if (!isStaff || user.value?.role !== 'cosmetologist') return
    clientPreview.value = true
    clientActive.value = 'Главная'
    await nextTick()
    document.querySelector('.client-board .board-content')?.scrollTo({ top: 0, behavior: 'smooth' })
  }

  async function exitClientPreview() {
    clientPreview.value = false
    await nextTick()
    document.querySelector('.staff-board .board-content')?.scrollTo({ top: 0, behavior: 'smooth' })
  }

  async function redeemCertificate() {
    if (!bookingDetail.value || redeemBusy.value) return
    if (!redeemCode.value.trim()) {
      showToast(t('Введите код сертификата'))
      return
    }
    redeemBusy.value = true
    try {
      const result = await apiRequest('/gift-certificates/certificates/redeem/', {
        method: 'POST',
        body: JSON.stringify({ code: redeemCode.value.trim().toUpperCase(), booking: bookingDetail.value.id }),
      })
      bookingDetail.value = {
        ...bookingDetail.value,
        certificate: result.certificate?.id || result.certificate,
        certificate_amount: result.booking?.certificate_amount,
        amount_due: result.booking?.amount_due,
      }
      redeemCode.value = ''
      await loadDashboard()
      showToast(t('Сертификат применён: {amount} ₴', { amount: Number(result.booking?.certificate_amount || 0).toLocaleString(intlLocale()) }))
    } catch (error) {
      showToast(error.message || t('Не удалось применить сертификат'))
    } finally {
      redeemBusy.value = false
    }
  }

  function contactUrl(booking) {
    const value = (booking.contact_value || '').trim().replace(/^@/, '')
    if (!value) return ''
    return booking.contact_method === 'instagram'
      ? `https://instagram.com/${encodeURIComponent(value)}`
      : `https://t.me/${encodeURIComponent(value)}`
  }

  function openGiftCertificate() {
    giftCertificateForm.value = { amount: 1000, recipient_name: '', recipient_email: '', message: '' }
    giftCertificateOpen.value = true
  }

  async function createGiftCertificate() {
    giftCertificateBusy.value = true
    try {
      await apiRequest('/gift-certificates/certificates/', {
        method: 'POST',
        body: JSON.stringify(giftCertificateForm.value),
      })
      giftCertificateOpen.value = false
      await loadDashboard()
      showToast(t("Заявка отправлена. Мы свяжемся для подтверждения оплаты"))
    } catch (error) {
      showToast(error.message || t("Не удалось оформить заявку"))
    } finally {
      giftCertificateBusy.value = false
    }
  }

  async function issueGiftCertificate(id) {
    try {
      await apiRequest(`/gift-certificates/certificates/${id}/issue/`, { method: 'POST' })
      await loadDashboard()
      showToast(t("Сертификат выдан"))
    } catch (error) {
      showToast(error.message || t("Не удалось выдать сертификат"))
    }
  }

  async function copyCertificateCode(code) {
    try {
      await navigator.clipboard.writeText(code)
      showToast(t("Код скопирован"))
    } catch {
      showToast(code)
    }
  }

  function resetServiceImage() {
    if (serviceImagePreview.value.startsWith('blob:')) URL.revokeObjectURL(serviceImagePreview.value)
    serviceFile.value = null
    serviceImagePreview.value = ''
  }

  function selectServiceFile(event) {
    resetServiceImage()
    serviceFile.value = event.target.files?.[0] || null
    serviceImagePreview.value = serviceFile.value
      ? URL.createObjectURL(serviceFile.value)
      : serviceForm.value.image || ''
  }

  function closeServiceEditor() {
    serviceEditorOpen.value = false
    resetServiceImage()
  }

  function editService(service = null) {
    resetServiceImage()
    serviceForm.value = service
      ? {
          id: service.id, name: service.title, description: service.description || '',
          contraindications: service.contraindications || '',
          price_min: service.priceMin, price_max: service.priceMax,
          price_unit: service.priceUnit || 'за процедуру',
          material_cost: service.materialCost, duration_minutes: service.durationMinutes,
          image: service.hasImage ? service.image : '',
        }
      : {
          id: '', name: '', description: '', contraindications: '',
          price_min: '', price_max: '', price_unit: 'за процедуру',
          material_cost: 0, duration_minutes: 60, image: '',
        }
    serviceImagePreview.value = serviceForm.value.image
    serviceEditorOpen.value = true
  }

  async function saveService() {
    const payload = new FormData()
    for (const [key, value] of Object.entries({
      name: serviceForm.value.name,
      description: serviceForm.value.description,
      contraindications: serviceForm.value.contraindications,
      price_min: serviceForm.value.price_min,
      price_max: serviceForm.value.price_max,
      price_unit: serviceForm.value.price_unit,
      material_cost: serviceForm.value.material_cost,
      duration_minutes: serviceForm.value.duration_minutes,
    })) {
      payload.append(key, value ?? '')
    }
    if (serviceFile.value) payload.append('image', serviceFile.value)
    try {
      const path = serviceForm.value.id ? `/services/services/${serviceForm.value.id}/` : '/services/services/'
      await apiRequest(path, { method: serviceForm.value.id ? 'PATCH' : 'POST', body: payload })
      closeServiceEditor()
      await loadDashboard()
      showToast(t('Услуга сохранена'))
    } catch (error) {
      showToast(error.message || t('Не удалось сохранить услугу'))
    }
  }

  async function archiveService(id) {
    try {
      await apiRequest(`/services/services/${id}/`, { method: 'DELETE' })
      await loadDashboard()
      showToast(t('Услуга скрыта из каталога'))
    } catch (error) {
      showToast(error.message || t('Не удалось отключить услугу'))
    }
  }

  function editSchedule(item = null) {
    scheduleForm.value = item
      ? { id: item.id, weekday: item.weekday, start_time: item.start_time.slice(0, 5), end_time: item.end_time.slice(0, 5), is_active: item.is_active }
      : { id: '', weekday: 0, start_time: '09:00', end_time: '17:00', is_active: true }
  }

  async function saveSchedule() {
    const { id, ...payload } = scheduleForm.value
    try {
      await apiRequest(id ? `/schedule/schedule/${id}/` : '/schedule/schedule/', { method: id ? 'PATCH' : 'POST', body: JSON.stringify(payload) })
      await loadDashboard()
      editSchedule()
      showToast(t('Рабочее время сохранено'))
    } catch (error) {
      showToast(error.message || t('Не удалось сохранить расписание'))
    }
  }

  async function removeSchedule(item) {
    if (!window.confirm(t("Удалить это рабочее время? Интервал не будет восстановлен."))) return
    try {
      await apiRequest(`/schedule/schedule/${item.id}/remove/`, { method: 'DELETE' })
      if (scheduleForm.value.id === item.id) editSchedule()
      await loadDashboard()
      showToast(t("Интервал удалён"))
    } catch (error) {
      showToast(error.message || t("Не удалось удалить интервал"))
    }
  }

  async function toggleSchedule(item) {
    try {
      await apiRequest(`/schedule/schedule/${item.id}/`, item.is_active
        ? { method: 'DELETE' }
        : { method: 'PATCH', body: JSON.stringify({ is_active: true }) })
      await loadDashboard()
      showToast(item.is_active ? t('Интервал отключён') : t('Интервал снова активен'))
    } catch (error) {
      showToast(error.message || t('Не удалось изменить интервал'))
    }
  }

  async function saveException() {
    const payload = { ...exceptionForm.value }
    delete payload.id
    if (payload.is_day_off) { payload.start_time = null; payload.end_time = null }
    const existing = exceptions.value.find((item) => item.date === payload.date)
    try {
      await apiRequest(existing ? `/schedule/exceptions/${existing.id}/` : '/schedule/exceptions/', {
        method: existing ? 'PATCH' : 'POST', body: JSON.stringify(payload),
      })
      await loadDashboard()
      exceptionForm.value = { id: '', date: todayDate, is_day_off: true, start_time: '', end_time: '', reason: '' }
      showToast(t('Исключение расписания сохранено'))
    } catch (error) {
      showToast(error.message || t('Не удалось сохранить исключение'))
    }
  }

  async function deleteException(id) {
    try {
      await apiRequest(`/schedule/exceptions/${id}/`, { method: 'DELETE' })
      await loadDashboard()
      showToast(t('Исключение удалено'))
    } catch (error) {
      showToast(error.message || t('Не удалось удалить исключение'))
    }
  }

  function openBooking(service = null) {
    if (service) selectedServiceId.value = service.id
    bookingOpen.value = true
  }

  function goToRole() {
    window.location.assign(user.value?.role === 'cosmetologist' ? '/staff' : '/')
  }

  watch([selectedServiceId, selectedDate], () => {
    selectedTime.value = ''
    waitlistJoined.value = false
    if (bookingOpen.value) loadAvailability()
  })
  watch(bookingOpen, (open) => { if (open) loadAvailability() })
  watch(statsPeriod, () => { loadAnalytics().catch((error) => showToast(error.message || t('Не удалось обновить статистику'))) })

  onMounted(async () => {
    const verifyToken = new URLSearchParams(window.location.search).get('verify_email')
    if (verifyToken) {
      try {
        const result = await apiRequest('/auth/verify-email/', {
          method: 'POST',
          body: JSON.stringify({ token: verifyToken }),
        }, false)
        showToast(result?.detail || t('Электронная почта подтверждена.'))
      } catch (error) {
        showToast(error.message || t('Ссылка подтверждения недействительна или истекла.'))
      }
      const url = new URL(window.location.href)
      url.searchParams.delete('verify_email')
      window.history.replaceState({}, '', `${url.pathname}${url.search}${url.hash}`)
    }
    if (resetConfirmMode.value) {
      clearTokens()
    } else if (hasSession()) {
      try {
        user.value = await apiRequest('/auth/me/')
        if (routeForRole(user.value.role)) await loadDashboard()
      } catch {
        clearTokens()
      }
    }
    authReady.value = true
    loadPublicLanding()
  })

  return {
    isStaff, todayDate, authReady, user, authError, authBusy, registerMode, username, email, password,
    goToStaffSection, goToClientSection,
    clientPreview, enterClientPreview, exitClientPreview,
    profitSummary, financialForm, financialsBusy, saveBookingFinancials, bookingProfitPreview, completedStaffBookings,
    firstName, lastName, staffActive, clientActive, services, notifications, statistics, monthlyStatistics, revenue, overviewRevenue,
    statsPeriod, revenueChart, loadAnalytics, clientSearch, filteredClients, selectedClient, bookingBusy,
    staffBookingSearch, staffBookingStatus, filteredStaffBookings,
    expenses, expenseForm, saveExpense, deleteExpense, waitlistJoined, joinWaitlist,
    clientConfirmVisit, requestReschedule, resolveReschedule, saveRescheduledBooking, rescheduleForm, saveVisitNotes, sendAftercare, applyAftercareTemplate, visitNotesBusy, selectedAftercareTemplate, aftercareTemplates, downloadCalendar,
    scheduleExportRange, scheduleExportBusy, exportSchedule,
    availableSlots, selectedDate, selectedTime, selectedServiceId, selectedService, bookingOpen,
    bookingContactMethod, bookingContactValue, bookingDetail, certificateOrders,
    giftCertificateOpen, giftCertificateBusy, giftCertificateForm,
    toast, pageError, loading, availabilityLoading, serviceEditorOpen, profileForm, serviceForm, serviceFile, serviceImagePreview,
    scheduleForm, exceptionForm, schedules, exceptions, clients, allStaffBookings, historyBookings,
    clientBookings, popularServiceStats, canAccessDashboard, unread, bookingsRescheduleCount, userName, userInitial, staffTitle, todayLabel, appointment, staffBookings,
    popularServices, submitAuth, logout, book, cancelBooking,
    confirmBooking, completeBooking, markRead, markNotificationRead, formatNotificationDate, loadDashboard,
    openBookingDetails, contactUrl, openGiftCertificate, createGiftCertificate, issueGiftCertificate, copyCertificateCode,
    portfolioWorks, portfolioForm, portfolioFile, portfolioPreview, portfolioBusy, selectPortfolioFile, uploadPortfolioWork, deletePortfolioWork, togglePortfolioLike, openPortfolioWork,
    saveProfile, editService, saveService, closeServiceEditor, selectServiceFile, archiveService, editSchedule, saveSchedule, toggleSchedule, removeSchedule,
    saveException, deleteException, showToast, openBooking, goToRole,
    consentAccepted, privacyPolicyOpen, forgotPasswordMode, resetEmail, resetBusy, resetMessage, resetError,
    resetConfirmMode, resetUid, resetToken, newPassword, newPasswordConfirm, resetConfirmBusy,
    resetConfirmError, resetConfirmDone, submitForgotPassword, submitPasswordResetConfirm,
    passwordForm, passwordBusy, passwordError, passwordSuccess, submitPasswordChange, resendVerificationEmail,
    deleteAccountOpen, deleteAccountPassword, deleteAccountBusy, deleteAccountError,
    exportAccountData, openDeleteAccount, closeDeleteAccount, confirmDeleteAccount,
    studioInfo, landingForm, landingBusy, saveLanding, landingServices, landingPortfolio, loadPublicLanding, redeemCode, redeemBusy, redeemCertificate,
  }
}
