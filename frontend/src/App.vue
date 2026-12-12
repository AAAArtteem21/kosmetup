<script setup>
import {
  ArrowDownRight, ArrowRight, Bell, CalendarDays, Check, ChevronDown, CircleUserRound, Search,
  Clock3, Coins, House, LogOut, Plus, Scissors, Settings2, Sparkles, UsersRound, Gift, X, Images, Heart, Eye, Trash2,
} from '@lucide/vue'
import { studioPhotos } from './data'
import { useZakolyuka } from './useZakolyuka'

const staffNav = [
  { label: 'Обзор', icon: House }, { label: 'Записи', icon: CalendarDays },
  { label: 'Клиенты', icon: UsersRound }, { label: 'Услуги', icon: Scissors },
  { label: 'Расписание', icon: Clock3 }, { label: 'Статистика', icon: Coins },
  { label: 'Сертификаты', icon: Gift },
  { label: 'Профиль', icon: CircleUserRound },
  { label: '\u0420\u0430\u0431\u043e\u0442\u044b', icon: Images },
]
const clientNav = [
  { label: 'Главная', icon: House }, { label: 'Услуги', icon: Sparkles },
  { label: 'Мои записи', icon: CalendarDays }, { label: '\u0423\u0432\u0435\u0434\u043e\u043c\u043b\u0435\u043d\u0438\u044f', icon: Bell }, { label: '\u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442\u044b', icon: Gift },
  { label: 'Профиль', icon: CircleUserRound },
  { label: '\u041c\u043e\u0438 \u0440\u0430\u0431\u043e\u0442\u044b', icon: Images },
]
const {
  isStaff, todayDate, authReady, user, authError, authBusy, registerMode, username, email, password,
  firstName, lastName, staffActive, clientActive, services, notifications, statistics, monthlyStatistics, revenue, overviewRevenue,
  schedules, exceptions, clients, allStaffBookings, clientBookings, popularServiceStats, certificateOrders,
  serviceEditorOpen, profileForm, serviceForm, serviceFile, serviceImagePreview, selectServiceFile, closeServiceEditor, scheduleForm, exceptionForm,
  availableSlots, selectedDate, selectedTime, selectedServiceId, selectedService, bookingOpen,
  bookingContactMethod, bookingContactValue, bookingDetail,
  statsPeriod, revenueChart, clientSearch, filteredClients, selectedClient, bookingBusy,
  staffBookingSearch, staffBookingStatus, filteredStaffBookings,
  expenses, expenseForm, saveExpense, deleteExpense, waitlistJoined, joinWaitlist,
  clientConfirmVisit, requestReschedule, resolveReschedule, saveRescheduledBooking, rescheduleForm, saveVisitNotes, sendAftercare, applyAftercareTemplate, visitNotesBusy, selectedAftercareTemplate, aftercareTemplates, downloadCalendar,
  scheduleExportRange, scheduleExportBusy, exportSchedule,
  giftCertificateOpen, giftCertificateBusy, giftCertificateForm,
  toast, pageError, loading, availabilityLoading, canAccessDashboard, unread, bookingsRescheduleCount, userName,
  userInitial, staffTitle, todayLabel, appointment, staffBookings, popularServices, submitAuth, logout,
  book, cancelBooking, confirmBooking, completeBooking, markRead, markNotificationRead,
  formatNotificationDate, loadDashboard, showToast, openBooking, goToRole, goToStaffSection, goToClientSection,
  saveProfile, editService, saveService, archiveService, editSchedule, saveSchedule,
  toggleSchedule, removeSchedule, saveException, deleteException, openBookingDetails, contactUrl,
  openGiftCertificate, createGiftCertificate, issueGiftCertificate, copyCertificateCode,
  portfolioWorks, portfolioForm, portfolioFile, portfolioPreview, portfolioBusy, selectPortfolioFile, uploadPortfolioWork, deletePortfolioWork, togglePortfolioLike, openPortfolioWork,
} = useZakolyuka()
const weekdays = ['Понедельник', 'Вторник', 'Среда', 'Четверг', 'Пятница', 'Суббота', 'Воскресенье']
</script>

<template>
  <main v-if="!authReady" class="auth-shell">
    <div class="auth-card"><span class="brand-lockup"><span class="lotus-mark">❋</span><span>zakolyuka</span><small>КОСМЕТОЛОГИЯ</small></span><p>Подключаем ваш кабинет…</p></div>
  </main>
  <main v-else-if="!canAccessDashboard" class="auth-shell">
    <section class="auth-card">
      <a class="auth-brand" href="/"><span class="lotus-mark">❋</span><span>zakolyuka</span></a>
      <div class="eyebrow">{{ isStaff ? 'КАБИНЕТ КОСМЕТОЛОГА' : 'ЛИЧНЫЙ КАБИНЕТ' }}</div>
      <h1>{{ user ? 'Этот кабинет предназначен для другого типа аккаунта' : (registerMode ? 'Создать аккаунт' : 'С возвращением') }}</h1>
      <p class="auth-intro" v-if="user">Вы вошли как {{ user.role === 'cosmetologist' ? 'косметолог' : 'клиент' }}.</p>
      <template v-if="user">
        <button class="primary-button auth-submit" @click="goToRole">Открыть мой кабинет <ArrowRight :size="16" /></button>
        <button class="auth-toggle" @click="logout">Выйти из аккаунта</button>
      </template>
      <form v-else class="auth-form" @submit.prevent="submitAuth">
        <label class="field-label" for="auth-username">Логин</label>
        <input id="auth-username" v-model="username" autocomplete="username" required />
        <template v-if="registerMode">
          <label class="field-label" for="auth-email">Электронная почта</label>
          <input id="auth-email" v-model="email" type="email" autocomplete="email" required />
          <div class="name-fields"><div><label class="field-label" for="auth-first-name">Имя</label><input id="auth-first-name" v-model="firstName" autocomplete="given-name" /></div><div><label class="field-label" for="auth-last-name">Фамилия</label><input id="auth-last-name" v-model="lastName" autocomplete="family-name" /></div></div>
        </template>
        <label class="field-label" for="auth-password">Пароль</label>
        <input id="auth-password" v-model="password" type="password" autocomplete="current-password" required minlength="8" />
        <p v-if="authError" class="form-error">{{ authError }}</p>
        <button class="primary-button auth-submit" :disabled="authBusy">{{ authBusy ? 'Подождите…' : (registerMode ? 'Создать аккаунт' : 'Войти') }} <ArrowRight :size="16" /></button>
        <button v-if="!isStaff" type="button" class="auth-toggle" @click="registerMode = !registerMode; authError = ''">{{ registerMode ? 'Уже зарегистрированы? Войти' : 'Создать аккаунт клиента' }}</button>
        <p v-if="isStaff" class="auth-hint">Аккаунт косметолога создаёт администратор студии.</p>
      </form>
    </section>
  </main>
  <main v-else class="canvas">
    <header class="page-heading">
      <a class="wordmark" href="#top" aria-label="Zakolyuka — на главную">
        <span class="lotus" aria-hidden="true">❋</span>
        <span>zakolyuka</span>
      </a>
      <div class="heading-note"><span class="live-dot"></span> Студия косметологии <span class="note-divider">·</span> Запорожье</div>
      <a class="contact-link" href="mailto:hello@zakolyuka.com">Связаться <ArrowRight :size="15" /></a>
    </header>

    <section class="boards" id="top" :aria-label="isStaff ? 'Кабинет косметолога Zakolyuka' : 'Кабинет клиента Zakolyuka'">
      <article v-if="isStaff" class="board staff-board">
        <aside class="sidebar">
          <a class="brand-lockup" href="#top" @click.prevent="goToStaffSection(staffNav[0].label)"><span class="lotus-mark">❋</span><span>zakolyuka</span><small>КОСМЕТОЛОГИЯ</small></a>
          <div class="side-label">РАБОЧЕЕ ПРОСТРАНСТВО</div>
          <nav aria-label="Панель косметолога">
            <button v-for="item in staffNav" :key="item.label" class="nav-item" :class="{ active: staffActive === item.label }" @click="goToStaffSection(item.label)">
              <component :is="item.icon" :size="17" :stroke-width="1.7" /><span>{{ item.label }}</span><span v-if="item.label === staffNav[1].label && (unread || bookingsRescheduleCount)" class="nav-count">{{ unread + bookingsRescheduleCount }}</span>
              <span v-if="item.label === 'Записи'" class="nav-count">{{ staffBookings.length }}</span>
            </button>
            <button class="nav-item staff-logout" @click="logout"><LogOut :size="17" /><span>&#1042;&#1099;&#1081;&#1090;&#1080;</span></button>
          </nav>
          <div class="sidebar-bottom">
            <button class="nav-item" @click="goToStaffSection(staffNav[7].label)"><Settings2 :size="17" /><span>Профиль</span></button>
            <button class="profile-mini profile-button" @click="goToStaffSection(staffNav[7].label)"><div class="avatar avatar-staff">{{ userInitial }}</div><div><strong>{{ userName }}</strong><small>Косметолог</small></div><ChevronDown :size="15" /></button>
          </div>
        </aside>

        <div class="board-main">
          <div class="board-content">
            <div v-if="pageError" class="api-error">{{ pageError }} <button @click="loadDashboard">Retry</button></div>
            <template v-if="staffActive === staffNav[0].label">
            <section class="staff-hero" :style="{ backgroundImage: `linear-gradient(90deg, rgba(65,35,48,.63), rgba(65,35,48,.04)), url('${studioPhotos.portrait}')` }">
              <span class="mock-tag">МАКЕТ · ФОТО</span>
              <div class="hero-copy"><div class="eyebrow light-eyebrow">{{ todayLabel }}</div><h1>{{ staffTitle }}<br /><em>в Zakolyuka</em></h1><p>&#1057;&#1077;&#1075;&#1086;&#1076;&#1085;&#1103; &#1074; &#1088;&#1072;&#1089;&#1087;&#1080;&#1089;&#1072;&#1085;&#1080;&#1080; {{ allStaffBookings.length }} &#1079;&#1072;&#1087;&#1080;&#1089;&#1077;&#1081;.<br />&#1055;&#1083;&#1072;&#1085;&#1080;&#1088;&#1091;&#1081;&#1090;&#1077; &#1089;&#1074;&#1086;&#1081; &#1076;&#1077;&#1085;&#1100; &#1074; &#1086;&#1076;&#1085;&#1086;&#1084; &#1084;&#1077;&#1089;&#1090;&#1077;.</p><button class="hero-link" @click="goToStaffSection(staffNav[4].label)">Открыть расписание <ArrowRight :size="15" /></button></div>
              <div class="hero-caption">{{ userName }} <span>?</span> &#1082;&#1086;&#1089;&#1084;&#1077;&#1090;&#1086;&#1083;&#1086;&#1075;</div>
            </section>

            <section class="metric-row" aria-label="Показатели за сегодня">
              <div class="metric"><span class="metric-label">Всего записей</span><strong>{{ statistics.total_bookings ?? '—' }}</strong><small>{{ statistics.pending_bookings ?? 0 }} ожидают ответа</small></div>
              <div class="metric"><span class="metric-label">Клиенты</span><strong>{{ statistics.total_clients ?? '—' }}</strong><small>с записями в студии</small></div>
              <div class="metric profit-metric"><span class="metric-label">Чистая прибыль за месяц</span><strong>{{ Number(overviewRevenue.net_profit || 0).toLocaleString('ru-RU') }} <i>₴</i></strong><small>после расходов и себестоимости</small></div>
            </section>

            <div class="staff-grid">
              <section class="surface agenda-card">
                <div class="section-head"><div><div class="eyebrow">ВАШ ДЕНЬ</div><h2>Ближайшие записи</h2></div><button class="text-link" @click="goToStaffSection(staffNav[1].label)">Все записи <ArrowRight :size="15" /></button></div>
                <div class="agenda-date"><CalendarDays :size="16" /> Ближайшие визиты <span>{{ staffBookings.length }} записей</span></div>
                <div v-for="booking in staffBookings" :key="booking.id" class="agenda-row">
                  <time>{{ booking.timeLabel }}</time><div class="agenda-person"><strong>{{ booking.clientName }}</strong><small>{{ booking.serviceName }} · {{ booking.dateLabel }}</small></div><span class="status-pill" :class="{ waiting: booking.status === 'pending', arrived: booking.status === 'completed' }">{{ booking.statusLabel }}</span><button v-if="booking.status === 'pending'" class="mini-action" @click="confirmBooking(booking.id)">Подтвердить</button><button v-else-if="booking.status === 'confirmed'" class="mini-action" @click="completeBooking(booking.id)">Завершить</button>
                </div>
              </section>

              <section class="surface revenue-card">
                <div class="section-head"><div><div class="eyebrow">ФИНАНСЫ</div><h2>Выручка</h2></div><span class="select-button">Этот месяц</span></div>
                <div class="revenue-total">{{ Number(overviewRevenue.total_revenue || 0).toLocaleString('ru-RU') }} ₴</div>
                <div class="revenue-detail"><span>Средний чек</span><strong>{{ Number(overviewRevenue.average_check || 0).toLocaleString('ru-RU') }} ₴</strong></div>
                <div class="revenue-detail"><span>Завершённых визитов</span><strong>{{ overviewRevenue.completed_bookings ?? 0 }}</strong></div>
              </section>
            </div>

            <section class="surface popular-section">
              <div class="section-head"><div><div class="eyebrow">ВЫБИРАЮТ ЧАЩЕ</div><h2>Популярные услуги</h2></div><button class="text-link" @click="goToStaffSection(staffNav[3].label)">Все услуги <ArrowRight :size="15" /></button></div>
              <div class="service-grid compact-services">
                <button v-for="service in popularServices" :key="service.id" class="service-card" @click="editService(service)">
                  <img :src="service.image" :alt="service.title" /><span v-if="!service.hasImage" class="mock-tag">МАКЕТ</span><span class="service-arrow"><ArrowDownRight :size="15" /></span><strong>{{ service.title }}</strong><small>{{ service.price.toLocaleString('ru-RU') }} ₴ <span>· {{ service.duration }}</span></small>
                </button>
              </div>
            </section>
            </template>

            <section v-if="staffActive === staffNav[1].label" class="surface management-panel">
              <div class="section-head"><div><div class="eyebrow">РАСПИСАНИЕ СТУДИИ</div><h2>Записи клиентов</h2></div><button class="text-link" @click="loadDashboard">Обновить <ArrowRight :size="15" /></button></div>
              <div class="booking-tools"><label class="booking-search"><Search :size="16" /><input v-model="staffBookingSearch" type="search" placeholder="Поиск: клиент, услуга, контакт" /></label><label class="booking-filter"><span>Статус</span><select v-model="staffBookingStatus"><option value="all">Все активные</option><option value="pending">Ожидают подтверждения</option><option value="confirmed">Подтверждены</option><option value="reschedule">Нужен перенос</option></select></label></div>
              <div v-if="!allStaffBookings.length" class="empty-appointment">Активных записей пока нет</div>
              <div v-else-if="!filteredStaffBookings.length" class="empty-appointment">По выбранным условиям записей не найдено</div>
              <div v-for="booking in filteredStaffBookings" :key="booking.id" class="management-row"><div><strong>{{ booking.clientName }}</strong><small>{{ booking.serviceName }} · {{ booking.dateLabel }}, {{ booking.timeLabel }}</small><small v-if="booking.reschedule_requested" class="attention-note">Клиент просит перенос</small><small v-else-if="booking.client_confirmed">Клиент подтвердил визит</small></div><span class="status-pill" :class="{ waiting: booking.status === 'pending' }">{{ booking.statusLabel }}</span><button v-if="booking.reschedule_requested" class="quiet-action" @click="resolveReschedule(booking.id)">Запрос обработан</button><button v-if="booking.status === 'pending'" class="mini-action" @click="confirmBooking(booking.id)">Подтвердить</button><button v-else class="mini-action" @click="completeBooking(booking.id)">Завершить</button><button class="quiet-action" @click="cancelBooking(booking.id)">Отменить</button><button class="quiet-action" @click="openBookingDetails(booking)">Подробнее</button></div>
            </section>

            <section v-if="staffActive === staffNav[2].label" class="surface management-panel">
              <div class="section-head"><div><div class="eyebrow">КЛИЕНТЫ СТУДИИ</div><h2>Клиенты</h2></div><span class="summary-count">{{ clients.length }}</span></div>
              <label class="client-search"><Search :size="16" /><input v-model="clientSearch" placeholder="Поиск по имени, контакту или особенностям" /></label>
              <div v-if="!filteredClients.length" class="empty-appointment">{{ clients.length ? 'Ничего не найдено по этому запросу' : 'Список появится после первых записей' }}</div>
              <button v-for="client in filteredClients" :key="client.id" class="management-row client-row" @click="selectedClient = client"><div><strong>{{ client.name }}</strong><small>{{ client.email || client.contact || 'Контакт пока не указан' }}</small><small v-if="client.careNotes" class="client-care-preview">Особенности: {{ client.careNotes }}</small></div><span class="client-visits">{{ client.visits }} визитов · последний {{ client.lastVisitLabel }}</span><ArrowRight :size="16" /></button>
            </section>

            <section v-if="staffActive === staffNav[3].label" class="surface management-panel">
              <div class="section-head"><div><div class="eyebrow">КАТАЛОГ</div><h2>Услуги</h2></div><button class="primary-button compact-button" @click="editService()"><Plus :size="15" /> Добавить услугу</button></div>
              <div class="staff-service-list"><article v-for="service in services" :key="service.id" class="staff-service"><img :src="service.image" :alt="service.title" /><span v-if="!service.hasImage" class="mock-tag">МАКЕТ</span><div class="staff-service-copy"><strong>{{ service.title }}</strong><small>{{ service.description }}</small><small v-if="service.contraindications" class="contraindication-note"><strong>Противопоказания:</strong> {{ service.contraindications }}</small><span>{{ service.duration }} · {{ service.price.toLocaleString('ru-RU') }} ₴ · материалы {{ service.materialCost.toLocaleString('ru-RU') }} ₴ <i v-if="!service.isActive">· скрыта</i></span></div><button class="quiet-action" @click="editService(service)">Изменить</button><button class="quiet-action danger-action" :disabled="!service.isActive" @click="archiveService(service.id)">Скрыть</button></article></div>
            </section>

            <section v-if="staffActive === staffNav[4].label" class="management-panel schedule-layout">
              <section class="surface schedule-card schedule-export-card"><div class="section-head"><div><div class="eyebrow">ТАБЛИЦА ДЛЯ ПЛАНИРОВАНИЯ</div><h2>Экспорт расписания</h2></div></div><div class="schedule-export-controls"><label class="field-label">С даты<input v-model="scheduleExportRange.from" type="date" required /></label><label class="field-label">По дату<input v-model="scheduleExportRange.to" type="date" :min="scheduleExportRange.from" required /></label><button class="primary-button compact-button" :disabled="scheduleExportBusy || !scheduleExportRange.from || !scheduleExportRange.to" @click="exportSchedule">{{ scheduleExportBusy ? 'Готовим файл…' : 'Скачать CSV' }}</button></div><p class="panel-hint">Выгружаются все записи за период, кроме отменённых. Файл откроется в Excel и других таблицах.</p></section>
              <section class="surface schedule-card"><div class="section-head"><div><div class="eyebrow">ПОВТОРЯЕТСЯ ЕЖЕНЕДЕЛЬНО</div><h2>Рабочие часы</h2></div></div>
                <form class="schedule-form" @submit.prevent="saveSchedule"><label class="field-label">День недели<select v-model.number="scheduleForm.weekday"><option v-for="(day, index) in weekdays" :key="day" :value="index">{{ day }}</option></select></label><label class="field-label">Начало<input v-model="scheduleForm.start_time" type="time" required /></label><label class="field-label">Окончание<input v-model="scheduleForm.end_time" type="time" required /></label><button class="primary-button compact-button"><Plus :size="15" /> {{ scheduleForm.id ? 'Сохранить' : 'Добавить интервал' }}</button></form>
                <div v-for="item in schedules" :key="item.id" class="management-row schedule-row" :class="{ 'is-inactive': !item.is_active }"><div><strong>{{ weekdays[item.weekday] }}</strong><small>{{ item.start_time.slice(0,5) }}&#8211;{{ item.end_time.slice(0,5) }} &#183; {{ item.is_active ? 'Активно' : 'Отключено' }}</small></div><button class="quiet-action" @click="editSchedule(item)">Изменить</button><button class="quiet-action" :class="{ 'danger-action': item.is_active }" @click="toggleSchedule(item)">{{ item.is_active ? 'Отключить' : 'Включить' }}</button><button class="quiet-action danger-action schedule-delete" @click="removeSchedule(item)">&#1059;&#1076;&#1072;&#1083;&#1080;&#1090;&#1100;</button></div>
              </section>
              <section class="surface schedule-card"><div class="section-head"><div><div class="eyebrow">РАЗОВЫЕ ИЗМЕНЕНИЯ</div><h2>Выходные и исключения</h2></div></div>
                <form class="exception-form" @submit.prevent="saveException"><label class="field-label">Дата<input v-model="exceptionForm.date" type="date" :min="todayDate" required /></label><label class="check-field"><input v-model="exceptionForm.is_day_off" type="checkbox" /> Выходной день</label><template v-if="!exceptionForm.is_day_off"><label class="field-label">Начало<input v-model="exceptionForm.start_time" type="time" required /></label><label class="field-label">Окончание<input v-model="exceptionForm.end_time" type="time" required /></label></template><label class="field-label full-field">Причина<input v-model="exceptionForm.reason" maxlength="255" /></label><button class="primary-button compact-button">Сохранить исключение</button></form>
                <div v-for="item in exceptions" :key="item.id" class="management-row"><div><strong>{{ item.date }} · {{ item.is_day_off ? 'Выходной' : `${item.start_time.slice(0,5)}–${item.end_time.slice(0,5)}` }}</strong><small>{{ item.reason || 'Без комментария' }}</small></div><button class="quiet-action danger-action" @click="deleteException(item.id)">Удалить</button></div>
              </section>
            </section>

            <section v-if="staffActive === staffNav[5].label" class="surface management-panel">
              <div class="section-head"><div><div class="eyebrow">{{ statsPeriod === 'week' ? 'ЗА ПОСЛЕДНИЕ 7 ДНЕЙ' : statsPeriod === 'month' ? 'С НАЧАЛА МЕСЯЦА' : statsPeriod === 'quarter' ? 'ЗА 3 МЕСЯЦА' : 'С НАЧАЛА ГОДА' }}</div><h2>Статистика</h2></div><label class="period-select">Период<select v-model="statsPeriod"><option value="week">7 дней</option><option value="month">Этот месяц</option><option value="quarter">3 месяца</option><option value="year">Этот год</option></select></label></div>
              <p class="analytics-caption">Записи и клиенты считаются по дате визита. Выручка — по дате завершения процедуры. Чистая прибыль = выручка − себестоимость завершённых услуг − расходы за период. Себестоимость считается по карточке услуги; не дублируйте те же материалы в журнале расходов. Выручка на обзорном экране всегда показывает текущий месяц.</p>
              <div class="analytics-grid"><div class="metric"><span class="metric-label">Записи</span><strong>{{ monthlyStatistics.total_bookings ?? 0 }}</strong></div><div class="metric"><span class="metric-label">Клиенты</span><strong>{{ monthlyStatistics.total_clients ?? 0 }}</strong></div><div class="metric"><span class="metric-label">Завершено</span><strong>{{ monthlyStatistics.completed_bookings ?? 0 }}</strong></div><div class="metric"><span class="metric-label">Средний чек</span><strong>{{ Number(revenue.average_check || 0).toLocaleString('ru-RU') }} ₴</strong></div><div class="metric"><span class="metric-label">Выручка</span><strong>{{ Number(revenue.total_revenue || 0).toLocaleString('ru-RU') }} ₴</strong></div><div class="metric"><span class="metric-label">Расходы</span><strong>{{ Number(revenue.total_expenses || 0).toLocaleString('ru-RU') }} ₴</strong></div><div class="metric"><span class="metric-label">Себестоимость процедур</span><strong>{{ Number(revenue.procedure_costs || 0).toLocaleString('ru-RU') }} ₴</strong></div><div class="metric profit-metric"><span class="metric-label">Чистая прибыль</span><strong>{{ Number(revenue.net_profit || 0).toLocaleString('ru-RU') }} ₴</strong></div></div>
              <section class="revenue-chart-card"><div class="section-head"><div><div class="eyebrow">ТОЛЬКО ЗАВЕРШЁННЫЕ ВИЗИТЫ</div><h3>Выручка по дням и месяцам</h3></div><strong>{{ Number(revenue.total_revenue || 0).toLocaleString('ru-RU') }} ₴</strong></div><div v-if="revenueChart.values?.some(value => Number(value) > 0)" class="analytics-bars"><div v-for="(value, index) in revenueChart.values" :key="revenueChart.labels[index]" class="analytics-bar-column"><span v-if="Number(value) > 0">{{ Number(value).toLocaleString('ru-RU') }} ₴</span><i v-if="Number(value) > 0" :style="{ height: `${Number(value) / Math.max(...revenueChart.values.map(Number)) * 100}%` }"></i><small v-if="Number(value) > 0 || index === 0 || index === revenueChart.values.length - 1 || index % 7 === 0">{{ revenueChart.labels[index] }}</small></div></div><p v-else class="availability-message">За выбранный период завершённых записей с выручкой пока нет.</p></section>
              <h3 class="subheading">Популярные услуги</h3><div v-for="item in popularServiceStats" :key="item.service__name" class="management-row"><strong>{{ item.service__name }}</strong><span>{{ item.booking_count }} завершённых записей</span></div>
              <section class="expense-manager"><div class="section-head"><div><div class="eyebrow">УЧЁТ ФИНАНСОВ</div><h3>Расходы</h3></div><strong>{{ expenses.length }} записей</strong></div><form class="expense-form" @submit.prevent="saveExpense"><label class="field-label">Дата<input v-model="expenseForm.date" type="date" required /></label><label class="field-label">Сумма, ₴<input v-model.number="expenseForm.amount" type="number" min="0.01" step="0.01" required /></label><label class="field-label">Категория<select v-model="expenseForm.category"><option value="materials">Материалы</option><option value="rent">Аренда</option><option value="equipment">Оборудование</option><option value="other">Другое</option></select></label><label class="field-label">Описание<input v-model="expenseForm.description" maxlength="255" placeholder="Например, сыворотка и маски" /></label><button class="primary-button compact-button">Добавить расход</button></form><div v-if="!expenses.length" class="empty-appointment">Расходов за выбранный период пока нет</div><div v-for="expense in expenses" :key="expense.id" class="management-row expense-row"><div><strong>{{ expense.category === 'materials' ? 'Материалы' : expense.category === 'rent' ? 'Аренда' : expense.category === 'equipment' ? 'Оборудование' : 'Другое' }}</strong><small>{{ expense.date }} · {{ expense.description || 'Без описания' }}</small></div><strong>−{{ Number(expense.amount).toLocaleString('ru-RU') }} ₴</strong><button class="quiet-action danger-action" aria-label="Удалить расход" @click="deleteExpense(expense.id)"><Trash2 :size="15" /></button></div></section>
            </section>

            <section v-if="staffActive === staffNav[6].label" class="surface management-panel">
              <div class="section-head"><div><div class="eyebrow">Подарочные карты</div><h2>Заявки на сертификаты</h2></div><span class="summary-count">{{ certificateOrders.filter(order => order.status === 'requested').length }} ожидают</span></div>
              <p class="panel-hint">Подтвердите оплату вне сайта, затем выдайте код сертификата.</p>
              <div v-if="!certificateOrders.length" class="empty-appointment">Заявок пока нет.</div>
              <article v-for="order in certificateOrders" :key="order.id" class="certificate-row"><div class="certificate-row-main"><strong>{{ Number(order.amount).toLocaleString('uk-UA') }} ₴ &#183; {{ order.recipient_name }}</strong><small>{{ order.buyer_name }} &#183; {{ order.buyer_email }} &#183; {{ order.recipient_email }} &#183; {{ new Date(order.created_at).toLocaleDateString('ru-RU') }}</small><p v-if="order.message">{{ order.message }}</p></div><span class="status-pill" :class="{ waiting: order.status === 'requested' }">{{ order.status === 'issued' ? 'Выдан' : 'Ожидает оплаты' }}</span><button v-if="order.status === 'requested'" class="quiet-action" @click="issueGiftCertificate(order.id)">Выдать после оплаты</button><button v-else class="quiet-action" @click="copyCertificateCode(order.code)">{{ order.code }} &#183; Копировать</button></article>
            </section>

            <section v-if="staffActive === staffNav[8].label" class="surface management-panel portfolio-panel">
              <div class="section-head"><div><div class="eyebrow">PORTFOLIO</div><h2>&#1056;&#1072;&#1073;&#1086;&#1090;&#1099; &#1082;&#1086;&#1089;&#1084;&#1077;&#1090;&#1086;&#1083;&#1086;&#1075;&#1072;</h2></div><span class="summary-count">{{ portfolioWorks.length }} &#1092;&#1086;&#1090;&#1086;</span></div>
              <form class="portfolio-upload" @submit.prevent="uploadPortfolioWork"><label class="portfolio-file"><Images :size="20" /><span>{{ portfolioFile?.name || '\u0412\u044b\u0431\u0435\u0440\u0438\u0442\u0435 \u0444\u043e\u0442\u043e \u0440\u0430\u0431\u043e\u0442\u044b' }}</span><input type="file" accept="image/jpeg,image/png,image/webp" required @change="selectPortfolioFile" /></label><label class="field-label">&#1053;&#1072;&#1079;&#1074;&#1072;&#1085;&#1080;&#1077;<input v-model="portfolioForm.title" maxlength="120" required placeholder="&#1053;&#1072;&#1087;&#1088;&#1080;&#1084;&#1077;&#1088;, &#1088;&#1077;&#1079;&#1091;&#1083;&#1100;&#1090;&#1072;&#1090; &#1095;&#1080;&#1089;&#1090;&#1082;&#1080; &#1083;&#1080;&#1094;&#1072;" /></label><label class="field-label">&#1054;&#1087;&#1080;&#1089;&#1072;&#1085;&#1080;&#1077;<textarea v-model="portfolioForm.caption" maxlength="1200" rows="2" placeholder="&#1050;&#1086;&#1088;&#1086;&#1090;&#1082;&#1086; &#1086; &#1087;&#1088;&#1086;&#1094;&#1077;&#1076;&#1091;&#1088;&#1077; &#1080; &#1088;&#1077;&#1079;&#1091;&#1083;&#1100;&#1090;&#1072;&#1090;&#1077;"></textarea></label><button class="primary-button compact-button" :disabled="portfolioBusy"><Plus :size="15" />{{ portfolioBusy ? '\u0417\u0430\u0433\u0440\u0443\u0436\u0430\u044e...' : '\u041e\u043f\u0443\u0431\u043b\u0438\u043a\u043e\u0432\u0430\u0442\u044c \u0440\u0430\u0431\u043e\u0442\u0443' }}</button><small class="portfolio-hint">JPG, PNG &#1080; WebP, &#1076;&#1086; 8 &#1052;&#1041;. &#1060;&#1086;&#1090;&#1086; &#1091;&#1074;&#1080;&#1076;&#1103;&#1090; &#1082;&#1083;&#1080;&#1077;&#1085;&#1090;&#1099;.</small></form>
              <div v-if="!portfolioWorks.length" class="empty-appointment">&#1055;&#1086;&#1082;&#1072; &#1088;&#1072;&#1073;&#1086;&#1090; &#1085;&#1077;&#1090;. &#1044;&#1086;&#1073;&#1072;&#1074;&#1100;&#1090;&#1077; &#1087;&#1077;&#1088;&#1074;&#1086;&#1077; &#1092;&#1086;&#1090;&#1086; &#1087;&#1086;&#1089;&#1083;&#1077; &#1087;&#1088;&#1086;&#1094;&#1077;&#1076;&#1091;&#1088;&#1099;.</div>
              <div class="portfolio-grid"><article v-for="work in portfolioWorks" :key="work.id" class="portfolio-card"><button class="portfolio-photo" @click="openPortfolioWork(work)"><img :src="work.image" :alt="work.title" /><span v-if="work.title.startsWith('\u041c\u0410\u041a\u0415\u0422')" class="portfolio-mock-tag">&#1052;&#1040;&#1050;&#1045;&#1058;</span></button><div class="portfolio-card-copy"><strong>{{ work.title }}</strong><p v-if="work.caption">{{ work.caption }}</p><div class="portfolio-card-stats"><span><Eye :size="14" /> {{ work.views_count }}</span><span><Heart :size="14" /> {{ work.likes_count }}</span><button class="icon-button portfolio-delete" aria-label="&#1059;&#1076;&#1072;&#1083;&#1080;&#1090;&#1100; &#1088;&#1072;&#1073;&#1086;&#1090;&#1091;" @click="deletePortfolioWork(work)"><Trash2 :size="15" /></button></div></div></article></div>
            </section>

            <section v-if="staffActive === staffNav[7].label" class="surface management-panel profile-panel">
              <div class="section-head"><div><div class="eyebrow">ВАШ АККАУНТ</div><h2>Профиль косметолога</h2></div></div>
              <form class="profile-form" @submit.prevent="saveProfile"><label class="field-label">Имя<input v-model="profileForm.first_name" autocomplete="given-name" /></label><label class="field-label">Фамилия<input v-model="profileForm.last_name" autocomplete="family-name" /></label><label class="field-label full-field">Электронная почта<input v-model="profileForm.email" type="email" required autocomplete="email" /></label><button class="primary-button compact-button">Сохранить профиль</button></form>
            </section>
          </div>
        </div>
      </article>

      <article v-else class="board client-board">
        <aside class="sidebar client-sidebar">
          <a class="brand-lockup" href="#top" @click.prevent="goToClientSection(clientNav[0].label)"><span class="lotus-mark">❋</span><span>zakolyuka</span><small>КОСМЕТОЛОГИЯ</small></a>
          <div class="side-label">ЛИЧНЫЙ КАБИНЕТ</div>
          <nav aria-label="Кабинет клиента">
            <button v-for="item in clientNav" :key="item.label" class="nav-item" :class="{ active: clientActive === item.label }" @click="goToClientSection(item.label)">
              <component :is="item.icon" :size="17" :stroke-width="1.7" /><span>{{ item.label }}</span><span v-if="item.label === 'Мои записи' && appointment" class="nav-count">1</span>
            </button>
          </nav>
          <div class="sidebar-note"><div class="note-mark">✳</div><strong>Время для себя</strong><p>Маленький ритуал заботы — большое чувство спокойствия.</p><button @click="openBooking()">Выбрать процедуру <ArrowRight :size="14" /></button></div>
          <div class="sidebar-bottom"><button class="nav-item" @click="logout"><LogOut :size="17" /><span>Выйти</span></button></div>
        </aside>

        <div class="board-main client-main">
                    <div class="board-content client-content">
            <div v-if="pageError" class="api-error">{{ pageError }} <button @click="loadDashboard">Retry</button></div>
            <section v-if="clientActive === clientNav[0].label" class="client-hero" :style="{ backgroundImage: `linear-gradient(90deg, rgba(65,35,48,.58), rgba(65,35,48,0) 76%), url('${studioPhotos.hero}')` }">
              <span class="mock-tag">МАКЕТ · ФОТО</span>
              <div class="client-hero-copy"><div class="eyebrow light-eyebrow">СТУДИЯ ЗАБОТЫ О СЕБЕ</div><h1>Красота —<br />в вашем ритме</h1><p>Мягкий уход, внимание к деталям<br />и время только для вас.</p><button class="primary-button" @click="openBooking()">Записаться онлайн <ArrowRight :size="16" /></button></div>
              <div class="hero-dots"><i class="selected"></i><i></i><i></i></div>
            </section>

            <section v-if="clientActive === clientNav[0].label" class="client-section next-visit">
              <div class="section-head"><div><div class="eyebrow">ВАШЕ СЛЕДУЮЩЕЕ ПОСЕЩЕНИЕ</div><h2>Ближайшая запись</h2></div><button class="text-link" @click="goToClientSection(clientNav[2].label)">Все записи <ArrowRight :size="15" /></button></div>
              <div v-if="appointment" class="appointment-card"><img :src="services.find(s => s.id === appointment.service)?.image || studioPhotos.facial" :alt="appointment.serviceName" /><span v-if="!services.find(s => s.id === appointment.service)?.hasImage" class="mock-tag appointment-mock">&#1052;&#1040;&#1050;&#1045;&#1058;</span><div class="appointment-info"><div class="appointment-date"><CalendarDays :size="15" /> {{ appointment.dateLabel }} <span>&#183;</span> {{ appointment.timeLabel }}</div><strong>{{ appointment.serviceName }}</strong><small>Zakolyuka <span>&#183;</span> {{ services.find(s => s.id === appointment.service)?.duration || "" }}</small></div><span class="status-pill" :class="{ waiting: appointment.status === 'pending' }">{{ appointment.statusLabel }}</span><button class="more-button" aria-label="Cancel appointment" @click="cancelBooking(appointment.id)"><X :size="15" /></button></div>
              <div v-else class="empty-appointment"><span>Пока нет запланированных визитов</span><button class="text-link" @click="bookingOpen = true">Выбрать время <ArrowRight :size="15" /></button></div>
            </section>

            <section v-if="clientActive === clientNav[0].label || clientActive === clientNav[1].label" class="client-section services-section">
              <div class="section-head"><div><div class="eyebrow">ПРОФЕССИОНАЛЬНЫЙ УХОД</div><h2>Наши услуги</h2></div><button v-if="clientActive === clientNav[0].label" class="text-link" @click="goToClientSection(clientNav[1].label)">Все услуги <ArrowRight :size="15" /></button></div>
              <div class="service-grid">
                <button v-for="service in services" :key="service.id" class="service-card" @click="openBooking(service)">
                  <img :src="service.image" :alt="service.title" /><span v-if="!service.hasImage" class="mock-tag">МАКЕТ</span><span class="service-arrow"><ArrowRight :size="15" /></span><strong>{{ service.title }}</strong><small>{{ service.price.toLocaleString('ru-RU') }} ₴ <span>· {{ service.duration }}</span></small>
                </button>
              </div>
            </section>

            <section v-if="clientActive === clientNav[2].label" class="surface management-panel">
              <div class="section-head"><div><div class="eyebrow">ВАШИ ВИЗИТЫ</div><h2>Мои записи</h2></div><button class="text-link" @click="loadDashboard">Обновить <ArrowRight :size="15" /></button></div>
              <div v-if="!clientBookings.length" class="empty-appointment">Записей пока нет <button class="text-link" @click="openBooking()">Выбрать процедуру <ArrowRight :size="15" /></button></div>
              <div v-for="booking in clientBookings" :key="booking.id" class="management-row"><div><strong>{{ booking.serviceName }}</strong><small>{{ booking.dateLabel }}, {{ booking.timeLabel }} · {{ Number(booking.total_price).toLocaleString('uk-UA') }} ₴</small><small v-if="booking.reschedule_requested" class="attention-note">Запрос на перенос отправлен</small></div><span class="status-pill" :class="{ waiting: booking.status === 'pending' }">{{ booking.statusLabel }}</span><button class="quiet-action" @click="openBookingDetails(booking)">&#1055;&#1086;&#1076;&#1088;&#1086;&#1073;&#1085;&#1077;&#1077;</button><button v-if="booking.status === 'confirmed' && !booking.client_confirmed" class="quiet-action" @click="clientConfirmVisit(booking.id)">Подтвердить визит</button><span v-else-if="booking.client_confirmed" class="client-visits">Вы подтвердили</span><button v-if="['pending','confirmed'].includes(booking.status) && !booking.reschedule_requested" class="quiet-action" @click="requestReschedule(booking.id)">Нужен перенос</button><button v-if="['pending','confirmed'].includes(booking.status)" class="quiet-action" @click="downloadCalendar(booking)">В календарь</button><button v-if="['pending','confirmed'].includes(booking.status)" class="quiet-action danger-action" @click="cancelBooking(booking.id)">Отменить</button></div>
            </section>

            <section v-if="clientActive === clientNav[4].label" class="surface management-panel">
              <div class="section-head"><div><div class="eyebrow">Подарки</div><h2>Мои сертификаты</h2></div><button class="primary-button compact-button" @click="openGiftCertificate">Заказать</button></div>
              <p class="panel-hint">Покупка оформляется заявкой. Код появится после подтверждения оплаты косметологом.</p>
              <div v-if="!certificateOrders.length" class="empty-appointment">Заявок пока нет. Нажмите «Заказать», чтобы создать заявку.</div>
              <article v-for="order in certificateOrders" :key="order.id" class="certificate-row"><div class="certificate-row-main"><strong>{{ Number(order.amount).toLocaleString('uk-UA') }} ₴ &#183; {{ order.recipient_name }}</strong><small>{{ order.recipient_email }} &#183; {{ new Date(order.created_at).toLocaleDateString('ru-RU') }}</small><p v-if="order.message">{{ order.message }}</p></div><span class="status-pill" :class="{ waiting: order.status === 'requested' }">{{ order.status === 'issued' ? 'Сертификат готов' : 'Ожидает оплаты' }}</span><button v-if="order.code" class="quiet-action" @click="copyCertificateCode(order.code)">{{ order.code }} &#183; Копировать</button></article>
            </section>

            <section v-if="clientActive === clientNav[6].label" class="surface management-panel portfolio-panel">
              <div class="section-head"><div><div class="eyebrow">&#1044;&#1054; &#1048; &#1055;&#1054;&#1057;&#1051;&#1045;</div><h2>&#1056;&#1072;&#1073;&#1086;&#1090;&#1099; &#1040;&#1085;&#1072;&#1089;&#1090;&#1072;&#1089;&#1080;&#1080;</h2></div><span class="summary-count">{{ portfolioWorks.length }} &#1092;&#1086;&#1090;&#1086;</span></div>
              <p class="portfolio-intro">&#1056;&#1077;&#1072;&#1083;&#1100;&#1085;&#1099;&#1077; &#1088;&#1072;&#1073;&#1086;&#1090;&#1099; &#1080; &#1088;&#1077;&#1079;&#1091;&#1083;&#1100;&#1090;&#1072;&#1090;&#1099; &#1091;&#1093;&#1086;&#1076;&#1072;. &#1054;&#1090;&#1082;&#1088;&#1086;&#1081;&#1090;&#1077; &#1092;&#1086;&#1090;&#1086;, &#1095;&#1090;&#1086;&#1073;&#1099; &#1091;&#1074;&#1080;&#1076;&#1077;&#1090;&#1100; &#1086;&#1087;&#1080;&#1089;&#1072;&#1085;&#1080;&#1077;.</p>
              <div v-if="!portfolioWorks.length" class="empty-appointment">&#1050;&#1086;&#1089;&#1084;&#1077;&#1090;&#1086;&#1083;&#1086;&#1075; &#1087;&#1086;&#1082;&#1072; &#1085;&#1077; &#1076;&#1086;&#1073;&#1072;&#1074;&#1080;&#1083; &#1088;&#1072;&#1073;&#1086;&#1090;&#1099;.</div>
              <div class="portfolio-grid"><article v-for="work in portfolioWorks" :key="work.id" class="portfolio-card"><button class="portfolio-photo" @click="openPortfolioWork(work)"><img :src="work.image" :alt="work.title" /><span v-if="work.title.startsWith('\u041c\u0410\u041a\u0415\u0422')" class="portfolio-mock-tag">&#1052;&#1040;&#1050;&#1045;&#1058;</span></button><div class="portfolio-card-copy"><strong>{{ work.title }}</strong><p v-if="work.caption">{{ work.caption }}</p><div class="portfolio-card-stats"><span><Eye :size="14" /> {{ work.views_count }}</span><button class="portfolio-like" :class="{ liked: work.is_liked }" @click="togglePortfolioLike(work)"><Heart :size="15" :fill="work.is_liked ? 'currentColor' : 'none'" /> {{ work.likes_count }}</button><button class="quiet-action" @click="openPortfolioWork(work)">&#1055;&#1086;&#1076;&#1088;&#1086;&#1073;&#1085;&#1077;&#1077;</button></div></div></article></div>
            </section>

            <section v-if="clientActive === clientNav[5].label" class="surface management-panel profile-panel">
              <div class="section-head"><div><div class="eyebrow">ВАШ АККАУНТ</div><h2>Профиль</h2></div></div>
              <form class="profile-form" @submit.prevent="saveProfile"><label class="field-label">Имя<input v-model="profileForm.first_name" autocomplete="given-name" /></label><label class="field-label">Фамилия<input v-model="profileForm.last_name" autocomplete="family-name" /></label><label class="field-label full-field">Электронная почта<input v-model="profileForm.email" type="email" required autocomplete="email" /></label><label class="field-label">Логин<input :value="user.username" disabled /></label><label class="field-label full-field">Важные особенности и пожелания<textarea v-model="profileForm.care_notes" rows="4" maxlength="2000" placeholder="Аллергии, беременность, чувствительная кожа, страх игл или вида крови"></textarea><small>Поле необязательно. Это увидит только косметолог.</small></label><button class="primary-button compact-button">Сохранить профиль</button></form>
            </section>

            <div v-if="clientActive === clientNav[0].label || clientActive === clientNav[3].label" class="client-bottom-grid" :class="{ 'notifications-only': clientActive === clientNav[3].label }">
              <section class="surface notifications-card">
                <div class="section-head"><div><div class="eyebrow">ВАЖНОЕ ДЛЯ ВАС</div><h2>Уведомления <span v-if="unread" class="unread-count">{{ unread }}</span></h2></div><button class="text-link" @click="markRead">Прочитать <Check :size="14" /></button></div>
                <div v-for="notification in notifications" :key="notification.id" class="notice-row" role="button" tabindex="0" @click="markNotificationRead(notification.id)"><span class="notice-icon" :class="notification.is_read ? 'tan' : 'green'"><Check v-if="notification.is_read" :size="16" /><Bell v-else :size="16" /></span><div><strong>{{ notification.message }}</strong><small>{{ formatNotificationDate(notification.created_at) }}</small></div><i v-if="!notification.is_read" class="unread-dot"></i></div>
                <div v-if="!notifications.length" class="notice-empty">&#1053;&#1077;&#1090; &#1091;&#1074;&#1077;&#1076;&#1086;&#1084;&#1083;&#1077;&#1085;&#1080;&#1081;</div>
              </section>
              <section v-if="clientActive === clientNav[0].label" class="gift-card" :style="{ backgroundImage: `linear-gradient(90deg, rgba(65,35,48,.58), rgba(65,35,48,.08)), url('${studioPhotos.care}')` }"><span class="mock-tag">МАКЕТ · ФОТО</span><span class="eyebrow light-eyebrow">ПОДАРОЧНЫЙ СЕРТИФИКАТ</span><h2>Подарите<br />заботу близким</h2><p>Небольшой повод<br />почувствовать себя лучше.</p><button type="button" class="gift-button" @click="openGiftCertificate">Узнать подробнее <ArrowRight :size="14" /></button></section>
            </div>
          </div>
        </div>
      </article>
    </section>

    <footer class="page-footer"><span>© 2025 Zakolyuka</span><span>Забота о коже начинается с внимания</span><a href="mailto:hello@zakolyuka.com">hello@zakolyuka.com</a><button class="logout-link" @click="logout">Выйти</button></footer>

    <Transition name="modal">
      <div v-if="portfolioPreview" class="modal-backdrop" @click.self="portfolioPreview = null"><section class="portfolio-preview" role="dialog" aria-modal="true"><button class="modal-close" aria-label="Close" @click="portfolioPreview = null"><X :size="19" /></button><img :src="portfolioPreview.image" :alt="portfolioPreview.title" /><div class="portfolio-preview-copy"><div class="eyebrow">ZAKOLYUKA &#183; &#1055;&#1054;&#1056;&#1058;&#1060;&#1054;&#1051;&#1048;&#1054;</div><h2>{{ portfolioPreview.title }}</h2><p v-if="portfolioPreview.caption">{{ portfolioPreview.caption }}</p><div class="portfolio-card-stats"><span><Eye :size="15" /> {{ portfolioPreview.views_count }}</span><button class="portfolio-like" :class="{ liked: portfolioPreview.is_liked }" @click="togglePortfolioLike(portfolioPreview)"><Heart :size="16" :fill="portfolioPreview.is_liked ? 'currentColor' : 'none'" /> {{ portfolioPreview.likes_count }}</button></div></div></section></div>
    </Transition>
    <Transition name="toast"><div v-if="toast" class="toast-message"><Check :size="17" /> {{ toast }}</div></Transition>
    <Transition name="modal">
      <div v-if="bookingOpen" class="modal-backdrop" @click.self="bookingOpen = false">
        <section class="booking-modal" role="dialog" aria-modal="true" aria-labelledby="booking-title">
          <button class="modal-close" aria-label="Закрыть" @click="bookingOpen = false"><X :size="19" /></button>
          <div class="eyebrow">ЗАПИСЬ В ZAKOLYUKA</div><h2 id="booking-title">Время для себя</h2><p class="modal-intro">Выберите процедуру и удобное время визита.</p>
          <label class="field-label" for="service-choice">Процедура</label>
          <select id="service-choice" v-model="selectedServiceId"><option v-for="service in services" :key="service.id" :value="service.id">{{ service.title }} &#183; {{ service.price.toLocaleString("ru-RU") }} &#8372;</option></select>
          <div class="contact-fields"><label class="field-label">Куда написать?<select v-model="bookingContactMethod"><option value="telegram">Telegram</option><option value="instagram">Instagram</option></select></label><label class="field-label">Ваш username<input v-model="bookingContactValue" required maxlength="100" autocomplete="off" placeholder="@username" /></label></div><small class="modal-footnote">Косметолог использует его только для уточнения записи.</small>
          <label class="field-label care-input-label">&#1042;&#1072;&#1078;&#1085;&#1099;&#1077; &#1086;&#1089;&#1086;&#1073;&#1077;&#1085;&#1085;&#1086;&#1089;&#1090;&#1080; &#1080; &#1087;&#1086;&#1078;&#1077;&#1083;&#1072;&#1085;&#1080;&#1103;<textarea v-model="profileForm.care_notes" rows="3" maxlength="2000" placeholder="&#1053;&#1072;&#1087;&#1088;&#1080;&#1084;&#1077;&#1088;: &#1073;&#1086;&#1102;&#1089;&#1100; &#1074;&#1080;&#1076;&#1072; &#1082;&#1088;&#1086;&#1074;&#1080;, &#1073;&#1077;&#1088;&#1077;&#1084;&#1077;&#1085;&#1085;&#1086;&#1089;&#1090;&#1100;, &#1072;&#1083;&#1083;&#1077;&#1088;&#1075;&#1080;&#1103; &#1085;&#1072; &#1082;&#1086;&#1084;&#1087;&#1086;&#1085;&#1077;&#1085;&#1090;&#1099;, &#1095;&#1091;&#1074;&#1089;&#1090;&#1074;&#1080;&#1090;&#1077;&#1083;&#1100;&#1085;&#1072;&#1103; &#1082;&#1086;&#1078;&#1072"></textarea><small>&#1050;&#1086;&#1089;&#1084;&#1077;&#1090;&#1086;&#1083;&#1086;&#1075; &#1091;&#1074;&#1080;&#1076;&#1080;&#1090; &#1101;&#1090;&#1091; &#1080;&#1085;&#1092;&#1086;&#1088;&#1084;&#1072;&#1094;&#1080;&#1102; &#1074;&#1084;&#1077;&#1089;&#1090;&#1077; &#1089; &#1079;&#1072;&#1087;&#1080;&#1089;&#1100;&#1102;. &#1052;&#1086;&#1078;&#1085;&#1086; &#1086;&#1089;&#1090;&#1072;&#1074;&#1080;&#1090;&#1100; &#1087;&#1091;&#1089;&#1090;&#1099;&#1084;.</small></label>
          <div class="modal-appointment-meta"><label><CalendarDays :size="16" /><input v-model="selectedDate" type="date" :min="todayDate" /></label><span><Clock3 :size="16" /> {{ selectedService?.duration || "?" }}</span></div>
          <p v-if="selectedService?.contraindications" class="contraindication-alert"><strong>Перед записью:</strong> {{ selectedService.contraindications }}</p>
          <span class="field-label">Свободное время</span><div v-if="availabilityLoading" class="availability-message">&#1047;&#1072;&#1075;&#1088;&#1091;&#1078;&#1072;&#1077;&#1084;&#8230;</div><div v-else-if="availableSlots.length" class="time-slots"><button v-for="slot in availableSlots" :key="slot" :class="{ chosen: selectedTime === slot }" @click="selectedTime = slot">{{ slot }}</button></div><div v-else class="availability-message">&#1053;&#1072; &#1101;&#1090;&#1091; &#1076;&#1072;&#1090;&#1091; &#1085;&#1077;&#1090; &#1089;&#1074;&#1086;&#1073;&#1086;&#1076;&#1085;&#1086;&#1075;&#1086; &#1074;&#1088;&#1077;&#1084;&#1077;&#1085;&#1080;.</div><button v-if="!availabilityLoading && !availableSlots.length" class="quiet-action waitlist-button" :disabled="waitlistJoined" @click="joinWaitlist">{{ waitlistJoined ? 'Вы в листе ожидания' : 'Сообщить, если время освободится' }}</button>
          <div class="booking-total"><span>Итого за процедуру</span><strong>{{ Number(selectedService?.price || 0).toLocaleString('ru-RU') }} ₴</strong></div>
          <button class="primary-button modal-submit" :disabled="bookingBusy || availabilityLoading || !selectedTime || !bookingContactValue.trim()" @click="book">{{ bookingBusy ? 'Отправляем…' : 'Подтвердить запись' }} <ArrowRight :size="16" /></button>
          <small class="modal-footnote">Запись демо-интерфейса сохраняется в этой сессии.</small>
        </section>
      </div>
    </Transition>
    <Transition name="modal">
      <div v-if="selectedClient" class="modal-backdrop" @click.self="selectedClient = null">
        <section class="booking-modal details-modal" role="dialog" aria-modal="true" aria-labelledby="client-detail-title">
          <button class="modal-close" aria-label="Закрыть" @click="selectedClient = null"><X :size="19" /></button>
          <div class="eyebrow">КАРТОЧКА КЛИЕНТА · {{ selectedClient.visits }} ВИЗИТОВ</div><h2 id="client-detail-title">{{ selectedClient.name }}</h2>
          <div class="detail-grid"><span>Эл. почта</span><strong>{{ selectedClient.email || '—' }}</strong><span>Контакт</span><strong>{{ selectedClient.contact || '—' }}</strong><span>Последний визит</span><strong>{{ selectedClient.lastVisitLabel }}</strong></div>
          <section class="care-notes-box"><strong>Особенности и пожелания</strong><p>{{ selectedClient.careNotes || 'Клиент пока ничего не указал.' }}</p></section>
          <h3 class="subheading">История визитов</h3><div class="client-history"><div v-for="visit in selectedClient.history" :key="visit.id" class="client-history-row"><div><strong>{{ visit.serviceName }}</strong><small>{{ visit.dateLabel }} · {{ visit.start_time?.slice(0,5) }} · {{ Number(visit.total_price).toLocaleString('ru-RU') }} ₴</small></div><span class="status-pill" :class="{ waiting: visit.status === 'pending' }">{{ visit.status === 'completed' ? 'Завершена' : visit.status === 'cancelled' ? 'Отменена' : visit.status === 'confirmed' ? 'Подтверждена' : 'Ожидает' }}</span></div></div>
        </section>
      </div>
    </Transition>
    <Transition name="modal">
      <div v-if="serviceEditorOpen" class="modal-backdrop" @click.self="closeServiceEditor">
        <section class="booking-modal" role="dialog" aria-modal="true" aria-labelledby="service-editor-title">
          <button class="modal-close" aria-label="Закрыть" @click="closeServiceEditor"><X :size="19" /></button>
          <div class="eyebrow">КАТАЛОГ УСЛУГ</div><h2 id="service-editor-title">{{ serviceForm.id ? 'Изменить услугу' : 'Новая услуга' }}</h2>
          <form class="service-editor-form" @submit.prevent="saveService">
            <label class="field-label">Название<input v-model="serviceForm.name" maxlength="100" required /></label>
            <label class="field-label">Описание<textarea v-model="serviceForm.description" rows="3" required /></label>
            <label class="field-label">Противопоказания<textarea v-model="serviceForm.contraindications" rows="3" maxlength="3000" placeholder="Например: активное воспаление, индивидуальная непереносимость"></textarea><small>Укажите важные ограничения для клиента.</small></label>
            <label class="field-label">Фото услуги
              <span class="portfolio-file service-image-file"><Images :size="18" /><span>{{ serviceFile?.name || 'Выберите фото услуги' }}</span><input type="file" accept="image/jpeg,image/png,image/webp" @change="selectServiceFile" /></span>
              <small>JPG, PNG или WebP, до 8 МБ. Если фото не выбрано, останется стандартная картинка.</small>
            </label>
            <img v-if="serviceImagePreview" class="service-image-preview" :src="serviceImagePreview" :alt="serviceForm.name || 'Фото услуги'" />
            <div class="editor-grid"><label class="field-label">Стоимость, ₴<input v-model.number="serviceForm.cost" type="number" min="0" step="0.01" required /></label><label class="field-label">Материалы на процедуру, ₴<input v-model.number="serviceForm.material_cost" type="number" min="0" step="0.01" required /><small>Себестоимость материалов для одного визита.</small></label><label class="field-label">Длительность, минут<input v-model.number="serviceForm.duration_minutes" type="number" min="1" step="1" required /></label></div>
            <button class="primary-button modal-submit"><Check :size="16" /> Сохранить услугу</button>
          </form>
        </section>
      </div>
    </Transition>
    <Transition name="modal">
      <div v-if="bookingDetail" class="modal-backdrop" @click.self="bookingDetail = null">
        <section class="booking-modal details-modal" role="dialog" aria-modal="true" aria-labelledby="booking-detail-title">
          <button class="modal-close" aria-label="Close" @click="bookingDetail = null"><X :size="19" /></button>
          <div class="eyebrow">КЛИЕНТИСКИЙ ВИЗИТ</div><h2 id="booking-detail-title">{{ bookingDetail.clientName }}</h2>
          <div class="detail-grid"><span>Услуга</span><strong>{{ bookingDetail.serviceName }}</strong><span>Дата и время</span><strong>{{ bookingDetail.dateLabel }}, {{ bookingDetail.timeLabel }}</strong><span>Статус</span><strong>{{ bookingDetail.statusLabel }}</strong><span>Эл. почта</span><strong>{{ bookingDetail.client_email || '—' }}</strong><span>Контакт</span><strong>{{ bookingDetail.contact_method === 'instagram' ? 'Instagram' : 'Telegram' }} &#183; {{ bookingDetail.contact_value || '—' }}</strong></div>
          <section v-if="bookingDetail.serviceDescription" class="booking-info-box"><strong>&#1054;&#1087;&#1080;&#1089;&#1072;&#1085;&#1080;&#1077; &#1087;&#1088;&#1086;&#1094;&#1077;&#1076;&#1091;&#1088;&#1099;</strong><p>{{ bookingDetail.serviceDescription }}</p></section>
          <section v-if="bookingDetail.serviceContraindications" class="care-notes-box booking-info-box"><strong>&#1055;&#1088;&#1086;&#1090;&#1080;&#1074;&#1086;&#1087;&#1086;&#1082;&#1072;&#1079;&#1072;&#1085;&#1080;&#1103;</strong><p>{{ bookingDetail.serviceContraindications }}</p></section>
          <a v-if="contactUrl(bookingDetail)" class="primary-button contact-open" :href="contactUrl(bookingDetail)" target="_blank" rel="noopener noreferrer">Открыть {{ bookingDetail.contact_method === 'instagram' ? 'Instagram' : 'Telegram' }} <ArrowRight :size="15" /></a>
          <section v-if="bookingDetail.client_care_notes" class="care-notes-box"><strong>Важные особенности и пожелания</strong><p>{{ bookingDetail.client_care_notes }}</p></section>
          <section v-if="bookingDetail.reschedule_requested && isStaff" class="care-notes-box"><strong>Запрос на перенос</strong><p>Клиент просит согласовать другое время. Свяжитесь с ним и отметьте запрос обработанным.</p><button class="quiet-action" @click="resolveReschedule(bookingDetail.id)">Запрос обработан</button></section>
          <section v-if="bookingDetail.reschedule_requested && isStaff" class="reschedule-editor"><strong>Согласовать новое время</strong><label class="field-label">Дата<input v-model="rescheduleForm.date" type="date" :min="todayDate" required /></label><label class="field-label">Начало<input v-model="rescheduleForm.start_time" type="time" required /></label><button class="primary-button compact-button" :disabled="!rescheduleForm.date || !rescheduleForm.start_time" @click="saveRescheduledBooking">Перенести и уведомить клиента</button></section>
          <section v-if="isStaff && bookingDetail.status === 'completed'" class="visit-followup-form"><label class="field-label">Внутренняя заметка косметолога<textarea v-model="bookingDetail.cosmetologist_notes" rows="3" maxlength="4000" placeholder="Что делали, реакция кожи и наблюдения"></textarea></label><label class="field-label">Рекомендации после процедуры<select v-model="selectedAftercareTemplate" @change="applyAftercareTemplate"><option value="">Выберите готовый текст или введите свой</option><option v-for="template in aftercareTemplates" :key="template.label" :value="template.label">{{ template.label }}</option></select><textarea v-model="bookingDetail.aftercare_instructions" rows="3" maxlength="4000" placeholder="Рекомендации будут видны клиенту после отправки"></textarea></label><label class="field-label">Рекомендуемая дата следующего визита<input v-model="bookingDetail.next_visit_date" type="date" :min="todayDate" /></label><div class="followup-actions"><button class="quiet-action" :disabled="visitNotesBusy" @click="saveVisitNotes">{{ visitNotesBusy ? 'Сохраняем…' : 'Сохранить заметки' }}</button><button class="primary-button compact-button" :disabled="visitNotesBusy || !bookingDetail.aftercare_instructions?.trim()" @click="sendAftercare">{{ visitNotesBusy ? 'Отправляем…' : 'Отправить рекомендации клиенту' }}</button></div></section>
          <section v-if="!isStaff && bookingDetail.status === 'completed' && bookingDetail.aftercare_instructions" class="booking-info-box"><strong>Рекомендации после процедуры</strong><p>{{ bookingDetail.aftercare_instructions }}</p></section>
          <p v-if="!isStaff && bookingDetail.status === 'completed' && bookingDetail.next_visit_date" class="panel-hint">Косметолог рекомендует повторный визит: {{ bookingDetail.next_visit_date }}</p>
          <p v-if="!isStaff && bookingDetail.status === 'completed' && !bookingDetail.aftercare_instructions && !bookingDetail.next_visit_date" class="panel-hint">Косметолог пока не добавил рекомендации.</p>
        </section>
      </div>
    </Transition>
    <Transition name="modal">
      <div v-if="giftCertificateOpen" class="modal-backdrop" @click.self="giftCertificateOpen = false">
        <section class="booking-modal" role="dialog" aria-modal="true" aria-labelledby="gift-certificate-title">
          <button class="modal-close" aria-label="Close" @click="giftCertificateOpen = false"><X :size="19" /></button>
          <div class="eyebrow">ПОДАРОК ДЛЯ БЛИЗКИХ</div><h2 id="gift-certificate-title">Подарочный сертификат</h2><p class="modal-intro">Выберите сумму и укажите, кому отправить подарок.</p>
          <form class="gift-form" @submit.prevent="createGiftCertificate"><label class="field-label">Сумма, грн<input v-model.number="giftCertificateForm.amount" type="number" min="500" max="30000" step="100" required /></label><div class="amount-presets"><button v-for="amount in [1000, 1500, 2000, 3000, 5000]" :key="amount" type="button" :class="{ chosen: giftCertificateForm.amount === amount }" @click="giftCertificateForm.amount = amount">{{ amount.toLocaleString('uk-UA') }} ₴</button></div><label class="field-label">Имя получателя<input v-model.trim="giftCertificateForm.recipient_name" maxlength="120" required /></label><label class="field-label">Email получателя<input v-model.trim="giftCertificateForm.recipient_email" type="email" maxlength="254" required /></label><label class="field-label">Пожелание<textarea v-model="giftCertificateForm.message" rows="3" maxlength="500" placeholder="Небольшое поздравление"></textarea></label><p class="panel-hint">Это заявка, не оплата. Мы свяжемся для подтверждения оплаты, а код появится в личном кабинете после выдачи.</p><button class="primary-button modal-submit" :disabled="giftCertificateBusy">{{ giftCertificateBusy ? 'Отправляем...' : 'Оформить заявку' }} <ArrowRight :size="16" /></button></form>
        </section>
      </div>
    </Transition>
  </main>
</template>
