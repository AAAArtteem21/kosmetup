import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { apiRequest, clearTokens, hasSession, signIn, signUp } from './api'
import { aftercareTemplates, studioPhotos } from './data'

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
  return new Date(`${value}T12:00:00`).toLocaleDateString('ru-RU', { day: 'numeric', month: 'long' })
}

function formatNotificationDate(value) {
  return new Date(value).toLocaleString('ru-RU', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })
}

function resultList(value) {
  return Array.isArray(value) ? value : (value?.results || [])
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
  const clientSearch = ref('')
  const selectedClient = ref(null)
  const bookingBusy = ref(false)
  const waitlistJoined = ref(false)
  const visitNotesBusy = ref(false)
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
  const profileForm = ref({ email: '', first_name: '', last_name: '', care_notes: '' })
  const serviceForm = ref({ id: '', name: '', description: '', contraindications: '', cost: '', duration_minutes: 60, image: '' })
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
  const userName = computed(() => user.value?.first_name || user.value?.username || 'Гость')
  const userInitial = computed(() => (userName.value.trim()[0] || 'Z').toLocaleUpperCase('ru-RU'))
  const staffTitle = computed(() => `Добрый день, ${userName.value}`)
  const todayLabel = computed(() => new Date().toLocaleDateString('ru-RU', { weekday: 'long', day: 'numeric', month: 'long' }))
  const mappedBookings = computed(() => bookings.value.map((booking) => {
    const service = services.value.find((item) => item.id === booking.service)
    return {
      ...booking,
      serviceName: service?.title || 'Услуга',
      clientName: booking.client_name || 'Клиент',
      dateLabel: displayDate(booking.date),
      statusLabel: statusLabels[booking.status] || booking.status,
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
  const historyBookings = computed(() => mappedBookings.value
    .filter((booking) => !['pending', 'confirmed'].includes(booking.status) || booking.date < todayDate)
    .sort((a, b) => `${b.date} ${b.start_time}`.localeCompare(`${a.date} ${a.start_time}`)))
  const clients = computed(() => {
    const byClient = new Map()
    for (const booking of bookings.value) {
      const item = byClient.get(booking.client) || {
        id: booking.client,
        name: booking.client_name || 'Клиент',
        email: booking.client_email || '',
        careNotes: booking.client_care_notes || '',
        visits: 0,
        history: [],
        lastVisit: booking.date,
        contact: '',
      }
      item.visits += 1
      item.history.push({ ...booking, dateLabel: displayDate(booking.date), serviceName: services.value.find((service) => service.id === booking.service)?.title || 'Услуга' })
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
    const [statsData, revenueData, popularData, chartData, expenseData] = await Promise.all([
      apiRequest(`/bookings/bookings/statistics/?${params}`),
      apiRequest(`/bookings/bookings/revenue/?${params}`),
      apiRequest(`/bookings/bookings/popular_services/?${params}`),
      apiRequest(`/bookings/bookings/revenue_chart/?${params}`),
      apiRequest(`/bookings/expenses/?${params}`),
    ])
    monthlyStatistics.value = statsData
    revenue.value = revenueData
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
      services.value = resultList(serviceData).map((item, index) => ({
        id: item.id,
        title: item.name,
        description: item.description,
        contraindications: item.contraindications || '',
        duration: `${item.duration_minutes} мин`,
        durationMinutes: item.duration_minutes,
        price: Number(item.cost),
        materialCost: Number(item.material_cost || 0),
        isActive: item.is_active,
        hasImage: Boolean(item.image),
        image: item.image || imageSet[index % imageSet.length],
      }))
      bookings.value = resultList(bookingData)
      if (!selectedServiceId.value && services.value.length) selectedServiceId.value = services.value[0].id
      if (!profileForm.value.email && user.value) {
        profileForm.value = { email: user.value.email || '', first_name: user.value.first_name || '', last_name: user.value.last_name || '', care_notes: user.value.care_notes || '' }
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
      pageError.value = error.message || 'Не удалось загрузить данные. Попробуйте обновить страницу.'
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
      pageError.value = error.message || 'Не удалось загрузить свободное время.'
    } finally {
      if (requestId === availabilityRequestId) availabilityLoading.value = false
    }
  }

  async function submitAuth() {
    authBusy.value = true
    authError.value = ''
    try {
      if (registerMode.value) {
        user.value = await signUp({
          username: username.value,
          email: email.value,
          password: password.value,
          first_name: firstName.value,
          last_name: lastName.value,
        })
      } else {
        user.value = await signIn(username.value, password.value)
      }
      profileForm.value = { email: user.value.email || '', first_name: user.value.first_name || '', last_name: user.value.last_name || '', care_notes: user.value.care_notes || '' }
      if (routeForRole(user.value.role)) await loadDashboard()
    } catch (error) {
      authError.value = error.message || 'Не удалось войти. Проверьте логин и пароль.'
    } finally {
      authBusy.value = false
    }
  }

  async function logout() {
    clearTokens()
    user.value = null
    services.value = []
    bookings.value = []
    notifications.value = []
    certificateOrders.value = []
    profileForm.value = { email: '', first_name: '', last_name: '', care_notes: '' }
    if (isStaff) window.location.assign('/')
  }

  async function book() {
    if (bookingBusy.value) return
    if (!selectedService.value || !selectedTime.value || !bookingContactValue.value.trim()) {
      showToast("\u0412\u044b\u0431\u0435\u0440\u0438\u0442\u0435 \u0443\u0441\u043b\u0443\u0433\u0443, \u0432\u0440\u0435\u043c\u044f \u0438 \u0443\u043a\u0430\u0436\u0438\u0442\u0435 Instagram \u0438\u043b\u0438 Telegram")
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
      showToast("\u0417\u0430\u044f\u0432\u043a\u0430 \u043d\u0430 \u0437\u0430\u043f\u0438\u0441\u044c \u043e\u0442\u043f\u0440\u0430\u0432\u043b\u0435\u043d\u0430")
    } catch (error) {
      const message = error.status === 409 || /conflict|overlap|already|занят|пересека/i.test(error.message || '')
        ? 'Это время уже заняли. Выберите другой свободный слот.'
        : (error.message || "\u041d\u0435 \u0443\u0434\u0430\u043b\u043e\u0441\u044c \u0441\u043e\u0437\u0434\u0430\u0442\u044c \u0437\u0430\u043f\u0438\u0441\u044c")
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
      showToast('Запись отменена')
    } catch (error) {
      showToast(error.message || 'Не удалось отменить запись')
    }
  }

  async function confirmBooking(id) {
    try {
      await apiRequest(`/bookings/bookings/${id}/confirm/`, { method: 'POST' })
      await loadDashboard()
      showToast('Запись подтверждена')
    } catch (error) {
      showToast(error.message || 'Не удалось подтвердить запись')
    }
  }

  async function completeBooking(id) {
    try {
      await apiRequest(`/bookings/bookings/${id}/complete/`, { method: 'POST' })
      await loadDashboard()
      showToast('Визит отмечен завершённым')
    } catch (error) {
      showToast(error.message || 'Не удалось обновить статус')
    }
  }

  async function clientConfirmVisit(id) {
    try {
      await apiRequest(`/bookings/bookings/${id}/client_confirm/`, { method: 'POST' })
      await loadDashboard()
      showToast('Вы подтвердили визит')
    } catch (error) {
      showToast(error.message || 'Не удалось подтвердить визит')
    }
  }

  async function requestReschedule(id) {
    try {
      await apiRequest(`/bookings/bookings/${id}/request_reschedule/`, { method: 'POST' })
      await loadDashboard()
      showToast('Запрос на перенос отправлен косметологу')
    } catch (error) {
      showToast(error.message || 'Не удалось запросить перенос')
    }
  }

  async function resolveReschedule(id) {
    try {
      await apiRequest(`/bookings/bookings/${id}/resolve_reschedule/`, { method: 'POST' })
      await loadDashboard()
      showToast('Запрос отмечен обработанным')
    } catch (error) {
      showToast(error.message || 'Не удалось обновить запрос')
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
      showToast('Визит перенесён, клиенту отправлено уведомление')
    } catch (error) {
      showToast(error.message || 'Не удалось перенести визит')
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
      showToast('Заметки и рекомендации сохранены')
      await loadDashboard()
    } catch (error) {
      showToast(error.message || 'Не удалось сохранить заметки')
    } finally {
      visitNotesBusy.value = false
    }
  }

  function applyAftercareTemplate() {
    const template = aftercareTemplates.find((item) => item.label === selectedAftercareTemplate.value)
    if (template && bookingDetail.value) {
      bookingDetail.value.aftercare_instructions = template.text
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
      showToast('Рекомендации отправлены клиенту по электронной почте')
    } catch (error) {
      showToast(error.message || 'Не удалось отправить рекомендации')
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
      showToast('Расписание выгружено в CSV')
    } catch (error) {
      showToast(error.message || 'Не удалось выгрузить расписание')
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
      showToast('Расход добавлен, прибыль пересчитана')
    } catch (error) {
      showToast(error.message || 'Не удалось добавить расход')
    }
  }

  async function deleteExpense(id) {
    try {
      await apiRequest(`/bookings/expenses/${id}/`, { method: 'DELETE' })
      await Promise.all([loadAnalytics(), loadOverviewRevenue()])
      showToast('Расход удалён')
    } catch (error) {
      showToast(error.message || 'Не удалось удалить расход')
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
      showToast('Добавили в лист ожидания. Сообщим, если время освободится.')
    } catch (error) {
      if (/unique|already|уже/i.test(error.message || '')) waitlistJoined.value = true
      showToast(waitlistJoined.value ? 'Вы уже в листе ожидания на эту дату' : (error.message || 'Не удалось добавить в лист ожидания'))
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
      `DESCRIPTION:${escapeIcs('Визит к косметологу Анастасии. Запорожье.')}`, 'LOCATION:Запорожье', 'END:VEVENT', 'END:VCALENDAR',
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
      showToast(error.message || 'Не удалось обновить уведомление')
    }
  }

  async function markRead() {
    await Promise.all(notifications.value.filter((item) => !item.is_read).map((item) => markNotificationRead(item.id)))
    showToast('Уведомления прочитаны')
  }

  function selectPortfolioFile(event) {
    portfolioFile.value = event.target.files?.[0] || null
  }

  async function uploadPortfolioWork() {
    if (!portfolioForm.value.title.trim() || !portfolioFile.value) {
      showToast("\u0414\u043e\u0431\u0430\u0432\u044c\u0442\u0435 \u0444\u043e\u0442\u043e \u0438 \u043d\u0430\u0437\u0432\u0430\u043d\u0438\u0435 \u0440\u0430\u0431\u043e\u0442\u044b")
      return
    }
    const formData = new FormData()
    formData.append('image', portfolioFile.value)
    formData.append('title', portfolioForm.value.title.trim())
    formData.append('caption', portfolioForm.value.caption.trim())
    portfolioBusy.value = true
    try {
      await apiRequest('/portfolio/works/', { method: 'POST', body: formData })
      portfolioForm.value = { title: '', caption: '' }
      portfolioFile.value = null
      await loadDashboard()
      showToast("\u0420\u0430\u0431\u043e\u0442\u0430 \u043e\u043f\u0443\u0431\u043b\u0438\u043a\u043e\u0432\u0430\u043d\u0430")
    } catch (error) {
      showToast(error.message || "\u041d\u0435 \u0443\u0434\u0430\u043b\u043e\u0441\u044c \u0437\u0430\u0433\u0440\u0443\u0437\u0438\u0442\u044c \u0444\u043e\u0442\u043e")
    } finally { portfolioBusy.value = false }
  }

  async function deletePortfolioWork(work) {
    if (!window.confirm("\u0423\u0434\u0430\u043b\u0438\u0442\u044c \u044d\u0442\u0443 \u0440\u0430\u0431\u043e\u0442\u0443?")) return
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

  async function openPortfolioWork(work) {
    portfolioPreview.value = work
    try {
      const result = await apiRequest(`/portfolio/works/${work.id}/view/`, { method: 'POST' })
      work.views_count = result.views_count
    } catch (error) { /* Keep the gallery preview available if view tracking fails. */ }
  }

  async function saveProfile() {
    try {
      const updated = await apiRequest('/auth/me/', { method: 'PATCH', body: JSON.stringify(profileForm.value) })
      user.value = { ...user.value, ...updated }
      showToast('Профиль сохранён')
    } catch (error) {
      showToast(error.message || 'Не удалось сохранить профиль')
    }
  }

  function openBookingDetails(booking) {
    const service = services.value.find((item) => item.id === booking.service)
    bookingDetail.value = { ...booking, serviceDescription: service?.description || '', serviceContraindications: service?.contraindications || '' }
    rescheduleForm.value = { date: booking.date, start_time: booking.start_time?.slice(0, 5) || '' }
    selectedAftercareTemplate.value = ''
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
      showToast("\u0417\u0430\u044f\u0432\u043a\u0430 \u043e\u0442\u043f\u0440\u0430\u0432\u043b\u0435\u043d\u0430. \u041c\u044b \u0441\u0432\u044f\u0436\u0435\u043c\u0441\u044f \u0434\u043b\u044f \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u0438\u044f \u043e\u043f\u043b\u0430\u0442\u044b")
    } catch (error) {
      showToast(error.message || "\u041d\u0435 \u0443\u0434\u0430\u043b\u043e\u0441\u044c \u043e\u0444\u043e\u0440\u043c\u0438\u0442\u044c \u0437\u0430\u044f\u0432\u043a\u0443")
    } finally {
      giftCertificateBusy.value = false
    }
  }

  async function issueGiftCertificate(id) {
    try {
      await apiRequest(`/gift-certificates/certificates/${id}/issue/`, { method: 'POST' })
      await loadDashboard()
      showToast("\u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u0432\u044b\u0434\u0430\u043d")
    } catch (error) {
      showToast(error.message || "\u041d\u0435 \u0443\u0434\u0430\u043b\u043e\u0441\u044c \u0432\u044b\u0434\u0430\u0442\u044c \u0441\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442")
    }
  }

  async function copyCertificateCode(code) {
    try {
      await navigator.clipboard.writeText(code)
      showToast("\u041a\u043e\u0434 \u0441\u043a\u043e\u043f\u0438\u0440\u043e\u0432\u0430\u043d")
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
      ? { id: service.id, name: service.title, description: service.description || '', contraindications: service.contraindications || '', cost: service.price, material_cost: service.materialCost, duration_minutes: service.durationMinutes, image: service.hasImage ? service.image : '' }
      : { id: '', name: '', description: '', contraindications: '', cost: '', material_cost: 0, duration_minutes: 60, image: '' }
    serviceImagePreview.value = serviceForm.value.image
    serviceEditorOpen.value = true
  }

  async function saveService() {
    const payload = new FormData()
    for (const [key, value] of Object.entries({
      name: serviceForm.value.name,
      description: serviceForm.value.description,
      contraindications: serviceForm.value.contraindications,
      cost: serviceForm.value.cost,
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
      showToast('Услуга сохранена')
    } catch (error) {
      showToast(error.message || 'Не удалось сохранить услугу')
    }
  }

  async function archiveService(id) {
    try {
      await apiRequest(`/services/services/${id}/`, { method: 'DELETE' })
      await loadDashboard()
      showToast('Услуга скрыта из каталога')
    } catch (error) {
      showToast(error.message || 'Не удалось отключить услугу')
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
      showToast('Рабочее время сохранено')
    } catch (error) {
      showToast(error.message || 'Не удалось сохранить расписание')
    }
  }

  async function removeSchedule(item) {
    if (!window.confirm("\u0423\u0434\u0430\u043b\u0438\u0442\u044c \u044d\u0442\u043e \u0440\u0430\u0431\u043e\u0447\u0435\u0435 \u0432\u0440\u0435\u043c\u044f? \u0418\u043d\u0442\u0435\u0440\u0432\u0430\u043b \u043d\u0435 \u0431\u0443\u0434\u0435\u0442 \u0432\u043e\u0441\u0441\u0442\u0430\u043d\u043e\u0432\u043b\u0435\u043d.")) return
    try {
      await apiRequest(`/schedule/schedule/${item.id}/remove/`, { method: 'DELETE' })
      if (scheduleForm.value.id === item.id) editSchedule()
      await loadDashboard()
      showToast("\u0418\u043d\u0442\u0435\u0440\u0432\u0430\u043b \u0443\u0434\u0430\u043b\u0451\u043d")
    } catch (error) {
      showToast(error.message || "\u041d\u0435 \u0443\u0434\u0430\u043b\u043e\u0441\u044c \u0443\u0434\u0430\u043b\u0438\u0442\u044c \u0438\u043d\u0442\u0435\u0440\u0432\u0430\u043b")
    }
  }

  async function toggleSchedule(item) {
    try {
      await apiRequest(`/schedule/schedule/${item.id}/`, item.is_active
        ? { method: 'DELETE' }
        : { method: 'PATCH', body: JSON.stringify({ is_active: true }) })
      await loadDashboard()
      showToast(item.is_active ? 'Интервал отключён' : 'Интервал снова активен')
    } catch (error) {
      showToast(error.message || 'Не удалось изменить интервал')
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
      showToast('Исключение расписания сохранено')
    } catch (error) {
      showToast(error.message || 'Не удалось сохранить исключение')
    }
  }

  async function deleteException(id) {
    try {
      await apiRequest(`/schedule/exceptions/${id}/`, { method: 'DELETE' })
      await loadDashboard()
      showToast('Исключение удалено')
    } catch (error) {
      showToast(error.message || 'Не удалось удалить исключение')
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
  watch(statsPeriod, () => { loadAnalytics().catch((error) => showToast(error.message || 'Не удалось обновить статистику')) })

  onMounted(async () => {
    if (hasSession()) {
      try {
        user.value = await apiRequest('/auth/me/')
        if (routeForRole(user.value.role)) await loadDashboard()
      } catch {
        clearTokens()
      }
    }
    authReady.value = true
  })

  return {
    isStaff, todayDate, authReady, user, authError, authBusy, registerMode, username, email, password,
    goToStaffSection, goToClientSection,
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
  }
}
