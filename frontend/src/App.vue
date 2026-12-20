<script setup>
import { computed } from 'vue'
import {
  ArrowDownRight, ArrowLeft, ArrowRight, Bell, CalendarDays, Check, ChevronDown, CircleUserRound, Search,
  Clock3, Coins, House, LogOut, Plus, Scissors, Settings2, Sparkles, UsersRound, Gift, X, Images, Heart, Eye, Trash2,
} from '@lucide/vue'
import { studioPhotos } from './data'
import { PRICE_NOTE_FALLBACK, formatBookingPrice, formatServicePrice } from './pricing'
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
  clientPreview, enterClientPreview, exitClientPreview, profitSummary, financialForm, financialsBusy,
  saveBookingFinancials, bookingProfitPreview, completedStaffBookings,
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
  consentAccepted, privacyPolicyOpen, forgotPasswordMode, resetEmail, resetBusy, resetMessage, resetError,
  resetConfirmMode, resetUid, resetToken, newPassword, newPasswordConfirm, resetConfirmBusy,
  resetConfirmError, resetConfirmDone, submitForgotPassword, submitPasswordResetConfirm,
  passwordForm, passwordBusy, passwordError, passwordSuccess, submitPasswordChange, resendVerificationEmail,
  deleteAccountOpen, deleteAccountPassword, deleteAccountBusy, deleteAccountError,
  exportAccountData, openDeleteAccount, closeDeleteAccount, confirmDeleteAccount,
  studioInfo, landingServices, landingPortfolio, redeemCode, redeemBusy, redeemCertificate,
} = useZakolyuka()
const previewingClient = computed(() => Boolean(clientPreview?.value))
const showStaffBoard = computed(() => isStaff && !previewingClient.value)
const showStaffControls = computed(() => isStaff && !previewingClient.value)
const weekdays = ['Понедельник', 'Вторник', 'Среда', 'Четверг', 'Пятница', 'Суббота', 'Воскресенье']
</script>

<template>
  <main v-if="!authReady" class="auth-shell">
    <div class="auth-card"><span class="brand-lockup"><span class="lotus-mark">❋</span><span>zakolyuka</span><small>косметология</small></span><p>Подключаем ваш кабинет…</p></div>
  </main>
  <main v-else-if="resetConfirmMode" class="auth-shell">
    <section class="auth-card">
      <a class="auth-brand" href="/"><span class="lotus-mark">❋</span><span>zakolyuka</span></a>
      
      <h1>{{ resetConfirmDone ? 'Пароль обновлён' : 'Новый пароль' }}</h1>
      <template v-if="resetConfirmDone">
        <p class="auth-intro">Теперь войдите в личный кабинет с новым паролем.</p>
        <a class="primary-button auth-submit" href="/">Войти <ArrowRight :size="16" /></a>
      </template>
      <template v-else>
        <p class="auth-intro">Придумайте новый пароль для входа в кабинет.</p>
        <form class="auth-form" @submit.prevent="submitPasswordResetConfirm">
          <label class="field-label" for="reset-new-password">Новый пароль</label>
          <input id="reset-new-password" v-model="newPassword" type="password" autocomplete="new-password" required minlength="8" />
          <label class="field-label" for="reset-new-password-confirm">Повторите пароль</label>
          <input id="reset-new-password-confirm" v-model="newPasswordConfirm" type="password" autocomplete="new-password" required minlength="8" />
          <p v-if="resetConfirmError" class="form-error">{{ resetConfirmError }}</p>
          <button class="primary-button auth-submit" :disabled="resetConfirmBusy">{{ resetConfirmBusy ? 'Сохраняем…' : 'Сохранить пароль' }} <ArrowRight :size="16" /></button>
        </form>
      </template>
    </section>
  </main>
  <main v-else-if="!canAccessDashboard" class="auth-shell public-auth-shell">
    <div class="public-auth-layout">
      <section class="auth-card">
        <a class="auth-brand" href="/"><span class="lotus-mark">❋</span><span>zakolyuka</span></a>
        
        <h1>{{ user ? 'Этот кабинет предназначен для другого типа аккаунта' : (forgotPasswordMode ? 'Восстановление пароля' : (registerMode ? 'Создать аккаунт' : 'С возвращением')) }}</h1>
        <p class="auth-intro" v-if="user">Вы вошли как {{ user.role === 'cosmetologist' ? 'косметолог' : 'клиент' }}.</p>
        <template v-if="user">
          <button class="primary-button auth-submit" @click="goToRole">Открыть мой кабинет <ArrowRight :size="16" /></button>
          <button class="auth-toggle" @click="logout">Выйти из аккаунта</button>
        </template>
        <form v-else-if="forgotPasswordMode" class="auth-form" @submit.prevent="submitForgotPassword">
          <p class="auth-intro">Укажите email аккаунта — мы отправим ссылку для смены пароля.</p>
          <label class="field-label" for="reset-email">Электронная почта</label>
          <input id="reset-email" v-model="resetEmail" type="email" autocomplete="email" required />
          <p v-if="resetMessage" class="form-success">{{ resetMessage }}</p>
          <p v-if="resetError" class="form-error">{{ resetError }}</p>
          <button class="primary-button auth-submit" :disabled="resetBusy">{{ resetBusy ? 'Отправляем…' : 'Отправить ссылку' }} <ArrowRight :size="16" /></button>
          <button type="button" class="auth-toggle" @click="forgotPasswordMode = false; resetError = ''; resetMessage = ''">Вернуться к входу</button>
        </form>
        <form v-else class="auth-form" @submit.prevent="submitAuth">
          <label class="field-label" for="auth-username">Логин</label>
          <input id="auth-username" v-model="username" autocomplete="username" required />
          <template v-if="registerMode">
            <label class="field-label" for="auth-email">Электронная почта</label>
            <input id="auth-email" v-model="email" type="email" autocomplete="email" required />
            <div class="name-fields"><div><label class="field-label" for="auth-first-name">Имя</label><input id="auth-first-name" v-model="firstName" autocomplete="given-name" /></div><div><label class="field-label" for="auth-last-name">Фамилия</label><input id="auth-last-name" v-model="lastName" autocomplete="family-name" /></div></div>
          </template>
          <label class="field-label" for="auth-password">Пароль</label>
          <input id="auth-password" v-model="password" type="password" :autocomplete="registerMode ? 'new-password' : 'current-password'" required minlength="8" />
          <label v-if="registerMode" class="consent-field"><input v-model="consentAccepted" type="checkbox" required /><span>Я согласен(на) на обработку персональных данных и принимаю <button type="button" class="inline-link" @click="privacyPolicyOpen = true">политику конфиденциальности</button>.</span></label>
          <p v-if="authError" class="form-error">{{ authError }}</p>
          <button class="primary-button auth-submit" :disabled="authBusy || (registerMode && !consentAccepted)">{{ authBusy ? 'Подождите…' : (registerMode ? 'Создать аккаунт' : 'Войти') }} <ArrowRight :size="16" /></button>
          <button v-if="!isStaff && !registerMode" type="button" class="auth-toggle" @click="forgotPasswordMode = true; authError = ''; resetError = ''; resetMessage = ''">Забыли пароль?</button>
          <button v-if="!isStaff" type="button" class="auth-toggle" @click="registerMode = !registerMode; authError = ''">{{ registerMode ? 'Уже зарегистрированы? Войти' : 'Создать аккаунт клиента' }}</button>
          <p v-if="isStaff" class="auth-hint">Аккаунт косметолога создаёт администратор студии.</p>
        </form>
      </section>

      <section class="public-landing" aria-label="О студии Zakolyuka">
        <div class="public-landing-head">
          
          <h2>{{ studioInfo.name || 'Zakolyuka' }}</h2>
          <p>Мягкий уход, внимание к деталям и время только для вас. Запишитесь онлайн — оплата производится после процедуры.</p>
        </div>
        <div class="public-info-grid">
          <div><span>Адрес</span><strong>{{ studioInfo.address || '—' }}</strong></div>
          <div><span>Телефон</span><strong><a v-if="studioInfo.phone" :href="`tel:${studioInfo.phone}`">{{ studioInfo.phone }}</a><template v-else>—</template></strong></div>
          <div><span>Электронная почта</span><strong><a v-if="studioInfo.email" :href="`mailto:${studioInfo.email}`">{{ studioInfo.email }}</a><template v-else>—</template></strong></div>
          <div><span>Часы работы</span><strong>{{ studioInfo.working_hours || '—' }}</strong></div>
        </div>
        <div v-if="studioInfo.instagram || studioInfo.telegram || studioInfo.map_url" class="public-socials">
          <a v-if="studioInfo.instagram" :href="studioInfo.instagram" target="_blank" rel="noopener noreferrer">Instagram <ArrowRight :size="13" /></a>
          <a v-if="studioInfo.telegram" :href="studioInfo.telegram" target="_blank" rel="noopener noreferrer">Telegram <ArrowRight :size="13" /></a>
          <a v-if="studioInfo.map_url" :href="studioInfo.map_url" target="_blank" rel="noopener noreferrer">Карта проезда <ArrowRight :size="13" /></a>
        </div>
        <div class="public-block">
          <div class="section-head"><h3>Наши услуги</h3><span class="summary-count">{{ landingServices.length }}</span></div>
          <div v-if="landingServices.length" class="public-service-grid">
            <article v-for="service in landingServices" :key="service.id" class="public-service-card">
              <img :src="service.image" :alt="service.title" />
              <div><strong>{{ service.title }}</strong><small>{{ service.duration }} · {{ formatServicePrice(service) }}</small><p v-if="service.priceNote" class="price-note">{{ service.priceNote }}</p><p v-if="service.description">{{ service.description }}</p><p v-if="service.contraindications" class="public-contra"><strong>Противопоказания:</strong> {{ service.contraindications }}</p></div>
            </article>
          </div>
          <p v-else class="panel-hint">Каталог услуг скоро появится.</p>
        </div>
        <div v-if="landingPortfolio.length" class="public-block public-works-block">
          <div class="section-head works-section-head">
            <div><h3>Работы косметолога</h3><p class="works-lead">Реальные результаты процедур в студии Zakolyuka.</p></div>
            <span class="summary-count">{{ landingPortfolio.length }} работ</span>
          </div>
          <div class="public-portfolio-grid">
            <figure v-for="work in landingPortfolio" :key="work.id" class="public-work-card" :class="{ 'is-video': work.media_type === 'video' }">
              <div class="public-work-media">
                <video v-if="work.media_type === 'video'" :src="work.video" muted playsinline controls preload="metadata"></video>
                <img v-else :src="work.image" :alt="work.title" />
                <span v-if="work.media_type === 'video'" class="portfolio-video-badge">Видео</span>
              </div>
              <figcaption>
                <strong>{{ work.title }}</strong>
                <small v-if="work.caption">{{ work.caption }}</small>
                <span class="public-work-meta"><Eye :size="14" /> {{ work.views_count }}</span>
              </figcaption>
            </figure>
          </div>
        </div>
        <p class="panel-hint public-payment-note">Онлайн-оплата не требуется. Оплата визита и подарочных сертификатов производится после процедуры или при подтверждении у косметолога.</p>
      </section>
    </div>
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
      <article v-if="showStaffBoard" class="board staff-board">
        <aside class="sidebar">
          <a class="brand-lockup" href="#top" @click.prevent="goToStaffSection(staffNav[0].label)"><span class="lotus-mark">❋</span><span>zakolyuka</span><small>косметология</small></a>
          <div class="side-label">Рабочее пространство</div>
          <nav aria-label="Панель косметолога">
            <button v-for="item in staffNav" :key="item.label" class="nav-item" :class="{ active: staffActive === item.label }" @click="goToStaffSection(item.label)">
              <component :is="item.icon" :size="17" :stroke-width="1.7" /><span>{{ item.label }}</span><span v-if="item.label === staffNav[1].label && (unread || bookingsRescheduleCount)" class="nav-count">{{ unread + bookingsRescheduleCount }}</span>
              <span v-if="item.label === 'Записи'" class="nav-count">{{ staffBookings.length }}</span>
            </button>
            <button class="nav-item staff-logout" @click="logout"><LogOut :size="17" /><span>&#1042;&#1099;&#1081;&#1090;&#1080;</span></button>
          </nav>
          <div class="sidebar-bottom">
            <button v-if="user?.role === 'cosmetologist'" class="nav-item preview-switch" @click="enterClientPreview"><Eye :size="17" /><span>Перейти в клиента</span></button>
            <button class="nav-item" @click="goToStaffSection(staffNav[7].label)"><Settings2 :size="17" /><span>Профиль</span></button>
            <button class="profile-mini profile-button" @click="goToStaffSection(staffNav[7].label)"><div class="avatar avatar-staff">{{ userInitial }}</div><div><strong>{{ userName }}</strong><small>Косметолог</small></div><ChevronDown :size="15" /></button>
          </div>
        </aside>

        <div class="board-main">
          <div class="board-content">
            <div v-if="pageError" class="api-error">{{ pageError }} <button @click="loadDashboard">Retry</button></div>
            <template v-if="staffActive === staffNav[0].label">
            <section class="staff-hero">
              <div class="hero-copy">
                <p class="hero-date">{{ todayLabel }}</p>
                <h1>{{ staffTitle }}<br /><em>в Zakolyuka</em></h1>
                <p>Сегодня в расписании {{ allStaffBookings.length }} записей.<br />Планируйте свой день в одном месте.</p>
                <button class="hero-link" @click="goToStaffSection(staffNav[4].label)">Открыть расписание <ArrowRight :size="15" /></button>
                <small class="hero-meta">{{ userName }} · косметолог</small>
              </div>
              <img class="hero-image" :src="studioPhotos.portrait" alt="Косметолог за работой" />
            </section>

            <section class="metric-row" aria-label="Показатели за сегодня">
              <div class="metric"><span class="metric-label">Всего записей</span><strong>{{ statistics.total_bookings ?? '—' }}</strong><small>{{ statistics.pending_bookings ?? 0 }} ожидают ответа</small></div>
              <div class="metric"><span class="metric-label">Клиенты</span><strong>{{ statistics.total_clients ?? '—' }}</strong><small>с записями в студии</small></div>
              <div class="metric profit-metric"><span class="metric-label">Чистая прибыль за месяц</span><strong>{{ Number(overviewRevenue.net_profit || 0).toLocaleString('ru-RU') }} <i>₴</i></strong><small>после расходов и себестоимости</small></div>
            </section>

            <div class="staff-grid">
              <section class="surface agenda-card">
                <div class="section-head"><div><h2>Ближайшие записи</h2></div><button class="text-link" @click="goToStaffSection(staffNav[1].label)">Все записи <ArrowRight :size="15" /></button></div>
                <div class="agenda-date"><CalendarDays :size="16" /> Ближайшие визиты <span>{{ staffBookings.length }} записей</span></div>
                <div v-for="booking in staffBookings" :key="booking.id" class="agenda-row">
                  <time>{{ booking.timeLabel }}</time><div class="agenda-person"><strong>{{ booking.clientName }}</strong><small>{{ booking.serviceName }} · {{ booking.dateLabel }}</small></div><span class="status-pill" :class="{ waiting: booking.status === 'pending', arrived: booking.status === 'completed' }">{{ booking.statusLabel }}</span><button v-if="booking.status === 'pending'" class="mini-action" @click="confirmBooking(booking.id)">Подтвердить</button><button v-else-if="booking.status === 'confirmed'" class="mini-action" @click="completeBooking(booking.id)">Завершить</button>
                </div>
              </section>

              <section class="surface revenue-card">
                <div class="section-head"><div><h2>Выручка</h2></div><span class="select-button">Этот месяц</span></div>
                <div class="revenue-total">{{ Number(overviewRevenue.total_revenue || 0).toLocaleString('ru-RU') }} ₴</div>
                <div class="revenue-detail"><span>Средний чек</span><strong>{{ Number(overviewRevenue.average_check || 0).toLocaleString('ru-RU') }} ₴</strong></div>
                <div class="revenue-detail"><span>Завершённых визитов</span><strong>{{ overviewRevenue.completed_bookings ?? 0 }}</strong></div>
              </section>
            </div>

            <section class="surface popular-section">
              <div class="section-head"><div><h2>Популярные услуги</h2></div><button class="text-link" @click="goToStaffSection(staffNav[3].label)">Все услуги <ArrowRight :size="15" /></button></div>
              <div class="service-grid compact-services">
                <button v-for="service in popularServices" :key="service.id" class="service-card" @click="editService(service)">
                  <img :src="service.image" :alt="service.title" /><span class="service-arrow"><ArrowDownRight :size="15" /></span><strong>{{ service.title }}</strong><small>{{ formatServicePrice(service) }} <span>· {{ service.duration }}</span></small><small class="price-note">{{ service.priceNote }}</small>
                </button>
              </div>
            </section>
            </template>

            <section v-if="staffActive === staffNav[1].label" class="surface management-panel">
              <div class="section-head"><div><h2>Записи клиентов</h2></div><button class="text-link" @click="loadDashboard">Обновить <ArrowRight :size="15" /></button></div>
              <div class="booking-tools"><label class="booking-search"><Search :size="16" /><input v-model="staffBookingSearch" type="search" placeholder="Поиск: клиент, услуга, контакт" /></label><label class="booking-filter"><span>Статус</span><select v-model="staffBookingStatus"><option value="all">Все активные</option><option value="pending">Ожидают подтверждения</option><option value="confirmed">Подтверждены</option><option value="reschedule">Нужен перенос</option></select></label></div>
              <div v-if="!allStaffBookings.length" class="empty-appointment">Активных записей пока нет</div>
              <div v-else-if="!filteredStaffBookings.length" class="empty-appointment">По выбранным условиям записей не найдено</div>
              <div v-for="booking in filteredStaffBookings" :key="booking.id" class="management-row"><div><strong>{{ booking.clientName }}</strong><small>{{ booking.serviceName }} · {{ booking.dateLabel }}, {{ booking.timeLabel }}</small><small v-if="booking.reschedule_requested" class="attention-note">Клиент просит перенос</small><small v-else-if="booking.client_confirmed">Клиент подтвердил визит</small></div><span class="status-pill" :class="{ waiting: booking.status === 'pending' }">{{ booking.statusLabel }}</span><button v-if="booking.reschedule_requested" class="quiet-action" @click="resolveReschedule(booking.id)">Запрос обработан</button><button v-if="booking.status === 'pending'" class="mini-action" @click="confirmBooking(booking.id)">Подтвердить</button><button v-else class="mini-action" @click="completeBooking(booking.id)">Завершить</button><button class="quiet-action" @click="cancelBooking(booking.id)">Отменить</button><button class="quiet-action" @click="openBookingDetails(booking)">Подробнее</button></div>
              <div class="completed-heading"><div><h3 class="subheading">Завершённые визиты</h3><small class="panel-hint">После процедуры внесите, сколько получили и сколько потратили — прибыль посчитается автоматически.</small></div></div>
              <div v-if="!completedStaffBookings.length" class="empty-appointment">Завершённых визитов пока нет</div>
              <div v-for="booking in completedStaffBookings" :key="`done-${booking.id}`" class="management-row completed-row">
                <div><strong>{{ booking.clientName }}</strong><small>{{ booking.serviceName }} · {{ booking.dateLabel }}, {{ booking.timeLabel }}</small><small>Прибыль: {{ Number(booking.profit || 0).toLocaleString('ru-RU') }} ₴ · {{ booking.amount_received !== null && booking.amount_received !== undefined ? 'получено ' + Number(booking.amount_received).toLocaleString('ru-RU') + ' ₴' : 'финансы не внесены' }}</small></div>
                <button class="primary-button compact-button" @click="openBookingDetails(booking)">{{ booking.amount_received !== null && booking.amount_received !== undefined ? 'Изменить финансы' : 'Внести финансы' }}</button>
              </div>
            </section>

            <section v-if="staffActive === staffNav[2].label" class="surface management-panel">
              <div class="section-head"><div><h2>Клиенты</h2></div><span class="summary-count">{{ clients.length }}</span></div>
              <label class="client-search"><Search :size="16" /><input v-model="clientSearch" placeholder="Поиск по имени, контакту или особенностям" /></label>
              <div v-if="!filteredClients.length" class="empty-appointment">{{ clients.length ? 'Ничего не найдено по этому запросу' : 'Список появится после первых записей' }}</div>
              <button v-for="client in filteredClients" :key="client.id" class="management-row client-row" @click="selectedClient = client"><div><strong>{{ client.name }}</strong><small>{{ client.email || client.contact || 'Контакт пока не указан' }}</small><small v-if="client.careNotes" class="client-care-preview">Особенности: {{ client.careNotes }}</small></div><span class="client-visits">{{ client.visits }} визитов · последний {{ client.lastVisitLabel }}</span><ArrowRight :size="16" /></button>
            </section>

            <section v-if="staffActive === staffNav[3].label" class="surface management-panel">
              <div class="section-head"><div><h2>Услуги</h2></div><button class="primary-button compact-button" @click="editService()"><Plus :size="15" /> Добавить услугу</button></div>
              <div class="staff-service-list"><article v-for="service in services" :key="service.id" class="staff-service"><img :src="service.image" :alt="service.title" /><div class="staff-service-copy"><strong>{{ service.title }}</strong><small>{{ service.description }}</small><small v-if="service.contraindications" class="contraindication-note"><strong>Противопоказания:</strong> {{ service.contraindications }}</small><span>{{ formatServicePrice(service) }} · {{ service.duration }} · материалы {{ service.materialCost.toLocaleString('ru-RU') }} ₴ <i v-if="!service.isActive">· скрыта</i></span><small class="price-note">{{ service.priceNote }}</small></div><button class="quiet-action" @click="editService(service)">Изменить</button><button class="quiet-action danger-action" :disabled="!service.isActive" @click="archiveService(service.id)">Скрыть</button></article></div>
            </section>

            <section v-if="staffActive === staffNav[4].label" class="management-panel schedule-layout">
              <section class="surface schedule-card schedule-export-card"><div class="section-head"><div><h2>Экспорт расписания</h2></div></div><div class="schedule-export-controls"><label class="field-label">С даты<input v-model="scheduleExportRange.from" type="date" required /></label><label class="field-label">По дату<input v-model="scheduleExportRange.to" type="date" :min="scheduleExportRange.from" required /></label><button class="primary-button compact-button" :disabled="scheduleExportBusy || !scheduleExportRange.from || !scheduleExportRange.to" @click="exportSchedule">{{ scheduleExportBusy ? 'Готовим файл…' : 'Скачать CSV' }}</button></div><p class="panel-hint">Выгружаются все записи за период, кроме отменённых. Файл откроется в Excel и других таблицах.</p></section>
              <section class="surface schedule-card"><div class="section-head"><div><h2>Рабочие часы</h2></div></div>
                <form class="schedule-form" @submit.prevent="saveSchedule"><label class="field-label">День недели<select v-model.number="scheduleForm.weekday"><option v-for="(day, index) in weekdays" :key="day" :value="index">{{ day }}</option></select></label><label class="field-label">Начало<input v-model="scheduleForm.start_time" type="time" required /></label><label class="field-label">Окончание<input v-model="scheduleForm.end_time" type="time" required /></label><button class="primary-button compact-button"><Plus :size="15" /> {{ scheduleForm.id ? 'Сохранить' : 'Добавить интервал' }}</button></form>
                <div v-for="item in schedules" :key="item.id" class="management-row schedule-row" :class="{ 'is-inactive': !item.is_active }"><div><strong>{{ weekdays[item.weekday] }}</strong><small>{{ item.start_time.slice(0,5) }}&#8211;{{ item.end_time.slice(0,5) }} &#183; {{ item.is_active ? 'Активно' : 'Отключено' }}</small></div><button class="quiet-action" @click="editSchedule(item)">Изменить</button><button class="quiet-action" :class="{ 'danger-action': item.is_active }" @click="toggleSchedule(item)">{{ item.is_active ? 'Отключить' : 'Включить' }}</button><button class="quiet-action danger-action schedule-delete" @click="removeSchedule(item)">&#1059;&#1076;&#1072;&#1083;&#1080;&#1090;&#1100;</button></div>
              </section>
              <section class="surface schedule-card"><div class="section-head"><div><h2>Выходные и исключения</h2></div></div>
                <form class="exception-form" @submit.prevent="saveException"><label class="field-label">Дата<input v-model="exceptionForm.date" type="date" :min="todayDate" required /></label><label class="check-field"><input v-model="exceptionForm.is_day_off" type="checkbox" /> Выходной день</label><template v-if="!exceptionForm.is_day_off"><label class="field-label">Начало<input v-model="exceptionForm.start_time" type="time" required /></label><label class="field-label">Окончание<input v-model="exceptionForm.end_time" type="time" required /></label></template><label class="field-label full-field">Причина<input v-model="exceptionForm.reason" maxlength="255" /></label><button class="primary-button compact-button">Сохранить исключение</button></form>
                <div v-for="item in exceptions" :key="item.id" class="management-row"><div><strong>{{ item.date }} · {{ item.is_day_off ? 'Выходной' : `${item.start_time.slice(0,5)}–${item.end_time.slice(0,5)}` }}</strong><small>{{ item.reason || 'Без комментария' }}</small></div><button class="quiet-action danger-action" @click="deleteException(item.id)">Удалить</button></div>
              </section>
            </section>

            <section v-if="staffActive === staffNav[5].label" class="surface management-panel">
              <div class="section-head"><div><h2>Статистика</h2></div><label class="period-select">Период<select v-model="statsPeriod"><option value="week">7 дней</option><option value="month">Этот месяц</option><option value="quarter">3 месяца</option><option value="year">Этот год</option></select></label></div>
              <p class="analytics-caption">Записи и клиенты считаются по дате визита. Выручка — фактически полученные суммы по завершённым визитам. Расходы процедур — суммы, которые вы внесли после визита. Чистая прибыль = выручка − расходы процедур − расходы за период. Выручка на обзорном экране всегда показывает текущий месяц.</p>
              <div class="period-profit-card"><div><span>Прибыль за выбранный период</span><small>{{ statsPeriod === 'week' ? 'Последние 7 дней' : statsPeriod === 'month' ? 'С текущего месяца' : statsPeriod === 'quarter' ? 'Последние 3 месяца' : 'С начала года' }}</small></div><strong>{{ Number(profitSummary.net_profit ?? revenue.net_profit ?? 0).toLocaleString('ru-RU') }} ₴</strong></div>
              <div class="analytics-grid"><div class="metric"><span class="metric-label">Записи</span><strong>{{ monthlyStatistics.total_bookings ?? 0 }}</strong></div><div class="metric"><span class="metric-label">Клиенты</span><strong>{{ monthlyStatistics.total_clients ?? 0 }}</strong></div><div class="metric"><span class="metric-label">Завершено</span><strong>{{ monthlyStatistics.completed_bookings ?? 0 }}</strong></div><div class="metric"><span class="metric-label">Средний чек</span><strong>{{ Number(revenue.average_check || 0).toLocaleString('ru-RU') }} ₴</strong></div><div class="metric"><span class="metric-label">Выручка</span><strong>{{ Number(revenue.total_revenue || 0).toLocaleString('ru-RU') }} ₴</strong></div><div class="metric"><span class="metric-label">Расходы</span><strong>{{ Number(revenue.total_expenses || 0).toLocaleString('ru-RU') }} ₴</strong></div><div class="metric"><span class="metric-label">Себестоимость процедур</span><strong>{{ Number(revenue.procedure_costs || 0).toLocaleString('ru-RU') }} ₴</strong></div><div class="metric profit-metric"><span class="metric-label">Чистая прибыль</span><strong>{{ Number(revenue.net_profit || 0).toLocaleString('ru-RU') }} ₴</strong></div></div>
              <section class="revenue-chart-card"><div class="section-head"><div><h3>Выручка по дням и месяцам</h3></div><strong>{{ Number(revenue.total_revenue || 0).toLocaleString('ru-RU') }} ₴</strong></div><div v-if="revenueChart.values?.some(value => Number(value) > 0)" class="analytics-bars"><div v-for="(value, index) in revenueChart.values" :key="revenueChart.labels[index]" class="analytics-bar-column"><span v-if="Number(value) > 0">{{ Number(value).toLocaleString('ru-RU') }} ₴</span><i v-if="Number(value) > 0" :style="{ height: `${Number(value) / Math.max(...revenueChart.values.map(Number)) * 100}%` }"></i><small v-if="Number(value) > 0 || index === 0 || index === revenueChart.values.length - 1 || index % 7 === 0">{{ revenueChart.labels[index] }}</small></div></div><p v-else class="availability-message">За выбранный период завершённых записей с выручкой пока нет.</p></section>
              <h3 class="subheading">Популярные услуги</h3><div v-for="item in popularServiceStats" :key="item.service__name" class="management-row"><strong>{{ item.service__name }}</strong><span>{{ item.booking_count }} завершённых записей</span></div>
              <section class="expense-manager"><div class="section-head"><div><h3>Расходы</h3></div><strong>{{ expenses.length }} записей</strong></div><form class="expense-form" @submit.prevent="saveExpense"><label class="field-label">Дата<input v-model="expenseForm.date" type="date" required /></label><label class="field-label">Сумма, ₴<input v-model.number="expenseForm.amount" type="number" min="0.01" step="0.01" required /></label><label class="field-label">Категория<select v-model="expenseForm.category"><option value="materials">Материалы</option><option value="rent">Аренда</option><option value="equipment">Оборудование</option><option value="other">Другое</option></select></label><label class="field-label">Описание<input v-model="expenseForm.description" maxlength="255" placeholder="Например, сыворотка и маски" /></label><button class="primary-button compact-button">Добавить расход</button></form><div v-if="!expenses.length" class="empty-appointment">Расходов за выбранный период пока нет</div><div v-for="expense in expenses" :key="expense.id" class="management-row expense-row"><div><strong>{{ expense.category === 'materials' ? 'Материалы' : expense.category === 'rent' ? 'Аренда' : expense.category === 'equipment' ? 'Оборудование' : 'Другое' }}</strong><small>{{ expense.date }} · {{ expense.description || 'Без описания' }}</small></div><strong>−{{ Number(expense.amount).toLocaleString('ru-RU') }} ₴</strong><button class="quiet-action danger-action" aria-label="Удалить расход" @click="deleteExpense(expense.id)"><Trash2 :size="15" /></button></div></section>
            </section>

            <section v-if="staffActive === staffNav[6].label" class="surface management-panel">
              <div class="section-head"><div><h2>Заявки на сертификаты</h2></div><span class="summary-count">{{ certificateOrders.filter(order => order.status === 'requested').length }} ожидают</span></div>
              <p class="panel-hint">Подтвердите оплату вне сайта, затем выдайте код сертификата.</p>
              <div v-if="!certificateOrders.length" class="empty-appointment">Заявок пока нет.</div>
              <article v-for="order in certificateOrders" :key="order.id" class="certificate-row"><div class="certificate-row-main"><strong>{{ Number(order.amount).toLocaleString('uk-UA') }} ₴ &#183; {{ order.recipient_name }}</strong><small>{{ order.buyer_name }} &#183; {{ order.buyer_email }} &#183; {{ order.recipient_email }} &#183; {{ new Date(order.created_at).toLocaleDateString('ru-RU') }}</small><small v-if="order.expires_at">Действует до {{ new Date(order.expires_at).toLocaleDateString('ru-RU') }}</small><small v-if="order.redeemed_at">Использован {{ new Date(order.redeemed_at).toLocaleDateString('ru-RU') }}</small><p v-if="order.message">{{ order.message }}</p></div><span class="status-pill" :class="{ waiting: order.status === 'requested' }">{{ order.status === 'redeemed' ? 'Использован' : order.status === 'issued' ? (order.is_expired ? 'Срок истёк' : 'Выдан') : 'Ожидает оплаты' }}</span><button v-if="order.status === 'requested'" class="quiet-action" @click="issueGiftCertificate(order.id)">Выдать после оплаты</button><button v-else-if="order.code" class="quiet-action" @click="copyCertificateCode(order.code)">{{ order.code }} &#183; Копировать</button></article>
            </section>

            <section v-if="staffActive === staffNav[8].label" class="surface management-panel works-panel">
              <header class="works-head">
                <div class="works-head-copy">
                  <h2>Работы косметолога</h2>
                  <p class="works-lead">Реальные результаты процедур: фото и видео, которые клиенты видят на сайте и в личном кабинете.</p>
                </div>
                <div class="works-count"><strong>{{ portfolioWorks.length }}</strong><span>работ опубликовано</span></div>
              </header>
              <form class="portfolio-upload" @submit.prevent="uploadPortfolioWork">
                <div class="portfolio-upload-head">
                  <div><h3>Добавить работу</h3><p>Загрузите одно фото или короткое видео и коротко опишите результат.</p></div>
                  <span class="portfolio-hint">JPG, PNG, WebP до 8 МБ · MP4, WebM, MOV до 100 МБ</span>
                </div>
                <label class="portfolio-file">
                  <span class="portfolio-file-icon"><Images :size="22" /></span>
                  <span class="portfolio-file-copy"><strong>{{ portfolioFile?.name || 'Выберите фото или видео работы' }}</strong><small>Нажмите, чтобы выбрать файл на устройстве</small></span>
                  <input type="file" accept="image/jpeg,image/png,image/webp,video/mp4,video/webm,video/quicktime,video/x-m4v" required @change="selectPortfolioFile" />
                </label>
                <div class="portfolio-upload-fields">
                  <label class="field-label">Название<input v-model="portfolioForm.title" maxlength="120" required placeholder="Например, результат чистки лица" /></label>
                  <label class="field-label">Описание<textarea v-model="portfolioForm.caption" maxlength="1200" rows="3" placeholder="Коротко о процедуре и результате"></textarea></label>
                </div>
                <div class="portfolio-upload-actions">
                  <button class="primary-button" :disabled="portfolioBusy"><Plus :size="16" />{{ portfolioBusy ? 'Загружаю…' : 'Опубликовать работу' }}</button>
                  <small class="portfolio-hint">Работа сразу появится в галерее для клиентов.</small>
                </div>
              </form>
              <div v-if="!portfolioWorks.length" class="works-empty">
                <span class="works-empty-icon"><Images :size="24" /></span>
                <strong>Работ пока нет</strong>
                <p>Добавьте первое фото или видео после процедуры — они появятся здесь и в галерее для клиентов.</p>
              </div>
              <div v-else class="portfolio-grid">
                <article v-for="work in portfolioWorks" :key="work.id" class="portfolio-card">
                  <button type="button" class="portfolio-photo" :class="{ 'is-video': work.media_type === 'video' }" :aria-label="`Открыть работу: ${work.title}`" @click="openPortfolioWork(work)">
                    <video v-if="work.media_type === 'video'" :src="`${work.video}#t=0.1`" muted playsinline preload="metadata"></video>
                    <img v-else :src="work.image" :alt="work.title" />
                    <span v-if="work.media_type === 'video'" class="portfolio-video-badge">Видео</span>
                  </button>
                  <div class="portfolio-card-copy">
                    <h3>{{ work.title }}</h3>
                    <p v-if="work.caption">{{ work.caption }}</p>
                    <div class="portfolio-card-stats">
                      <span><Eye :size="14" /> {{ work.views_count }} просмотров</span>
                      <span><Heart :size="14" /> {{ work.likes_count }}</span>
                    </div>
                    <div class="portfolio-card-actions">
                      <button type="button" class="quiet-action" @click="openPortfolioWork(work)">Открыть</button>
                      <button type="button" class="quiet-action danger-action" aria-label="Удалить работу" @click="deletePortfolioWork(work)"><Trash2 :size="15" /> Удалить</button>
                    </div>
                  </div>
                </article>
              </div>
            </section>

            <section v-if="staffActive === staffNav[7].label" class="surface management-panel profile-panel">
              <div class="section-head"><div><h2>Профиль косметолога</h2></div></div>
              <div v-if="user && !user.email_verified" class="verify-notice"><div><strong>Подтвердите электронную почту</strong><p>Мы отправили ссылку на {{ user.email }}. Подтверждение нужно для надёжной доставки уведомлений.</p></div><button type="button" class="quiet-action" @click="resendVerificationEmail">Отправить ещё раз</button></div>
              <form class="profile-form" @submit.prevent="saveProfile"><label class="field-label">Имя<input v-model="profileForm.first_name" autocomplete="given-name" /></label><label class="field-label">Фамилия<input v-model="profileForm.last_name" autocomplete="family-name" /></label><label class="field-label full-field">Электронная почта<input v-model="profileForm.email" type="email" required autocomplete="email" /></label><label class="field-label full-field">Telegram chat ID<input v-model.trim="profileForm.telegram_chat_id" maxlength="64" autocomplete="off" placeholder="Например, 123456789" /><small>Необязательно. На этот чат будут дублироваться уведомления о новых записях, если настроен Telegram-бот студии.</small></label><button class="primary-button compact-button">Сохранить профиль</button></form>
              <section class="password-section"><div class="section-head"><div><h3>Смена пароля</h3></div></div><form class="password-form" @submit.prevent="submitPasswordChange"><label class="field-label">Текущий пароль<input v-model="passwordForm.old_password" type="password" autocomplete="current-password" required /></label><label class="field-label">Новый пароль<input v-model="passwordForm.new_password" type="password" autocomplete="new-password" required minlength="8" /></label><label class="field-label">Повторите новый пароль<input v-model="passwordForm.confirm_password" type="password" autocomplete="new-password" required minlength="8" /></label><button class="primary-button compact-button" :disabled="passwordBusy">{{ passwordBusy ? 'Сохраняем…' : 'Изменить пароль' }}</button></form><p v-if="passwordError" class="form-error">{{ passwordError }}</p><p v-if="passwordSuccess" class="form-success">{{ passwordSuccess }}</p></section>
            </section>
          </div>
        </div>
      </article>

      <article v-else class="board client-board">
        <aside class="sidebar client-sidebar">
          <a class="brand-lockup" href="#top" @click.prevent="goToClientSection(clientNav[0].label)"><span class="lotus-mark">❋</span><span>zakolyuka</span><small>косметология</small></a>
          <div class="side-label">Личный кабинет</div>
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
            <div v-if="previewingClient" class="preview-banner" role="status">
              <div><strong>Просмотр глазами клиента</strong><span>Так выглядит личный кабинет клиента. Вы по-прежнему в аккаунте косметолога.</span></div>
              <button class="primary-button compact-button" @click="exitClientPreview"><ArrowLeft :size="15" /> Вернуться в кабинет</button>
            </div>
            <div v-if="pageError" class="api-error">{{ pageError }} <button @click="loadDashboard">Retry</button></div>
            <section v-if="clientActive === clientNav[0].label" class="client-hero">
              <div class="client-hero-copy">
                <h1>Красота —<br />в вашем ритме</h1>
                <p>Мягкий уход, внимание к деталям<br />и время только для вас.</p>
                <button class="primary-button" @click="openBooking()">Записаться онлайн <ArrowRight :size="16" /></button>
              </div>
              <img class="hero-image" :src="studioPhotos.hero" alt="Студия косметологии Zakolyuka" />
            </section>

            <section v-if="clientActive === clientNav[0].label" class="client-section next-visit">
              <div class="section-head"><div><h2>Ближайшая запись</h2></div><button class="text-link" @click="goToClientSection(clientNav[2].label)">Все записи <ArrowRight :size="15" /></button></div>
              <div v-if="appointment" class="appointment-card"><img :src="services.find(s => s.id === appointment.service)?.image || studioPhotos.facial" :alt="appointment.serviceName" /><div class="appointment-info"><div class="appointment-date"><CalendarDays :size="15" /> {{ appointment.dateLabel }} <span>&#183;</span> {{ appointment.timeLabel }}</div><strong>{{ appointment.serviceName }}</strong><small>Zakolyuka <span>&#183;</span> {{ services.find(s => s.id === appointment.service)?.duration || "" }}</small></div><span class="status-pill" :class="{ waiting: appointment.status === 'pending' }">{{ appointment.statusLabel }}</span><button class="more-button" aria-label="Cancel appointment" @click="cancelBooking(appointment.id)"><X :size="15" /></button></div>
              <div v-else class="empty-appointment"><span>Пока нет запланированных визитов</span><button class="text-link" @click="bookingOpen = true">Выбрать время <ArrowRight :size="15" /></button></div>
            </section>

            <section v-if="clientActive === clientNav[0].label || clientActive === clientNav[1].label" class="client-section services-section">
              <div class="section-head"><div><h2>Наши услуги</h2></div><button v-if="clientActive === clientNav[0].label" class="text-link" @click="goToClientSection(clientNav[1].label)">Все услуги <ArrowRight :size="15" /></button></div>
              <div class="service-grid">
                <button v-for="service in services" :key="service.id" class="service-card" @click="openBooking(service)">
                  <img :src="service.image" :alt="service.title" /><span class="service-arrow"><ArrowRight :size="15" /></span><strong>{{ service.title }}</strong><small>{{ formatServicePrice(service) }} <span>· {{ service.duration }}</span></small><small class="price-note">{{ service.priceNote }}</small>
                </button>
              </div>
            </section>

            <section v-if="clientActive === clientNav[2].label" class="surface management-panel">
              <div class="section-head"><div><h2>Мои записи</h2></div><button class="text-link" @click="loadDashboard">Обновить <ArrowRight :size="15" /></button></div>
              <div v-if="!clientBookings.length" class="empty-appointment">Записей пока нет <button class="text-link" @click="openBooking()">Выбрать процедуру <ArrowRight :size="15" /></button></div>
              <div v-for="booking in clientBookings" :key="booking.id" class="management-row"><div><strong>{{ booking.serviceName }}</strong><small>{{ booking.dateLabel }}, {{ booking.timeLabel }} · {{ formatBookingPrice(booking) }}<template v-if="Number(booking.certificate_amount || 0) > 0"> · сертификат −{{ Number(booking.certificate_amount).toLocaleString('ru-RU') }} ₴, к оплате {{ Number(booking.amount_due ?? booking.total_price).toLocaleString('ru-RU') }} ₴</template></small><small v-if="booking.reschedule_requested" class="attention-note">Запрос на перенос отправлен</small></div><span class="status-pill" :class="{ waiting: booking.status === 'pending' }">{{ booking.statusLabel }}</span><button class="quiet-action" @click="openBookingDetails(booking)">&#1055;&#1086;&#1076;&#1088;&#1086;&#1073;&#1085;&#1077;&#1077;</button><button v-if="booking.status === 'confirmed' && !booking.client_confirmed" class="quiet-action" @click="clientConfirmVisit(booking.id)">Подтвердить визит</button><span v-else-if="booking.client_confirmed" class="client-visits">Вы подтвердили</span><button v-if="['pending','confirmed'].includes(booking.status) && !booking.reschedule_requested" class="quiet-action" @click="requestReschedule(booking.id)">Нужен перенос</button><button v-if="['pending','confirmed'].includes(booking.status)" class="quiet-action" @click="downloadCalendar(booking)">В календарь</button><button v-if="['pending','confirmed'].includes(booking.status)" class="quiet-action danger-action" @click="cancelBooking(booking.id)">Отменить</button></div>
            </section>

            <section v-if="clientActive === clientNav[4].label" class="surface management-panel">
              <div class="section-head"><div><h2>Мои сертификаты</h2></div><button class="primary-button compact-button" @click="openGiftCertificate">Заказать</button></div>
              <p class="panel-hint">Покупка оформляется заявкой. После подтверждения оплаты косметолог выдаст код, он также придёт на email получателя. Применить сертификат можно к завершённому визиту.</p>
              <div v-if="!certificateOrders.length" class="empty-appointment">Заявок пока нет. Нажмите «Заказать», чтобы создать заявку.</div>
              <article v-for="order in certificateOrders" :key="order.id" class="certificate-row"><div class="certificate-row-main"><strong>{{ Number(order.amount).toLocaleString('uk-UA') }} ₴ &#183; {{ order.recipient_name }}</strong><small>{{ order.recipient_email }} &#183; {{ new Date(order.created_at).toLocaleDateString('ru-RU') }}</small><small v-if="order.expires_at">Действует до {{ new Date(order.expires_at).toLocaleDateString('ru-RU') }}</small><small v-if="order.redeemed_at">Использован {{ new Date(order.redeemed_at).toLocaleDateString('ru-RU') }}</small><p v-if="order.message">{{ order.message }}</p></div><span class="status-pill" :class="{ waiting: order.status === 'requested' }">{{ order.status === 'redeemed' ? 'Использован' : order.status === 'issued' ? (order.is_expired ? 'Срок истёк' : 'Сертификат готов') : 'Ожидает оплаты' }}</span><button v-if="order.code" class="quiet-action" @click="copyCertificateCode(order.code)">{{ order.code }} &#183; Копировать</button></article>
            </section>

            <section v-if="clientActive === clientNav[6].label" class="surface management-panel works-panel">
              <header class="works-head">
                <div class="works-head-copy">
                  <h2>Работы Анастасии</h2>
                  <p class="works-lead">Реальные результаты ухода. Откройте работу, чтобы рассмотреть фото или видео и прочитать описание.</p>
                </div>
                <div class="works-count"><strong>{{ portfolioWorks.length }}</strong><span>работ в галерее</span></div>
              </header>
              <div v-if="!portfolioWorks.length" class="works-empty">
                <span class="works-empty-icon"><Images :size="24" /></span>
                <strong>Работы скоро появятся</strong>
                <p>Косметолог ещё не добавил работы в галерею. Загляните сюда позже.</p>
              </div>
              <div v-else class="portfolio-grid">
                <article v-for="work in portfolioWorks" :key="work.id" class="portfolio-card">
                  <button type="button" class="portfolio-photo" :class="{ 'is-video': work.media_type === 'video' }" :aria-label="`Открыть работу: ${work.title}`" @click="openPortfolioWork(work)">
                    <video v-if="work.media_type === 'video'" :src="`${work.video}#t=0.1`" muted playsinline preload="metadata"></video>
                    <img v-else :src="work.image" :alt="work.title" />
                    <span v-if="work.media_type === 'video'" class="portfolio-video-badge">Видео</span>
                  </button>
                  <div class="portfolio-card-copy">
                    <h3>{{ work.title }}</h3>
                    <p v-if="work.caption">{{ work.caption }}</p>
                    <div class="portfolio-card-stats">
                      <span><Eye :size="14" /> {{ work.views_count }}</span>
                      <button type="button" class="portfolio-like" :class="{ liked: work.is_liked }" :aria-label="work.is_liked ? 'Убрать отметку нравится' : 'Отметить работу'" @click="togglePortfolioLike(work)">
                        <Heart :size="15" :fill="work.is_liked ? 'currentColor' : 'none'" /> {{ work.likes_count }}
                      </button>
                    </div>
                    <div class="portfolio-card-actions">
                      <button type="button" class="primary-button compact-button" @click="openPortfolioWork(work)">Смотреть работу</button>
                    </div>
                  </div>
                </article>
              </div>
            </section>

            <section v-if="clientActive === clientNav[5].label" class="surface management-panel profile-panel">
              <div class="section-head"><div><h2>Профиль</h2></div></div>
              <div v-if="user && !user.email_verified" class="verify-notice"><div><strong>Подтвердите электронную почту</strong><p>Мы отправили ссылку на {{ user.email }}. Подтверждение нужно для надёжной доставки уведомлений и рекомендаций.</p></div><button type="button" class="quiet-action" @click="resendVerificationEmail">Отправить ещё раз</button></div>
              <form class="profile-form" @submit.prevent="saveProfile"><label class="field-label">Имя<input v-model="profileForm.first_name" autocomplete="given-name" /></label><label class="field-label">Фамилия<input v-model="profileForm.last_name" autocomplete="family-name" /></label><label class="field-label full-field">Электронная почта<input v-model="profileForm.email" type="email" required autocomplete="email" /></label><label class="field-label">Логин<input :value="user.username" disabled /></label><label class="field-label full-field">Telegram chat ID<input v-model.trim="profileForm.telegram_chat_id" maxlength="64" autocomplete="off" placeholder="Например, 123456789" /><small>Необязательно. На этот чат будут дублироваться уведомления о записях, если настроен Telegram-бот студии.</small></label><label class="field-label full-field">Важные особенности и пожелания<textarea v-model="profileForm.care_notes" rows="4" maxlength="2000" placeholder="Аллергии, беременность, чувствительная кожа, страх игл или вида крови"></textarea><small>Поле необязательно. Это увидит только косметолог.</small></label><button class="primary-button compact-button">Сохранить профиль</button></form>
              <section class="password-section"><div class="section-head"><div><h3>Смена пароля</h3></div></div><form class="password-form" @submit.prevent="submitPasswordChange"><label class="field-label">Текущий пароль<input v-model="passwordForm.old_password" type="password" autocomplete="current-password" required /></label><label class="field-label">Новый пароль<input v-model="passwordForm.new_password" type="password" autocomplete="new-password" required minlength="8" /></label><label class="field-label">Повторите новый пароль<input v-model="passwordForm.confirm_password" type="password" autocomplete="new-password" required minlength="8" /></label><button class="primary-button compact-button" :disabled="passwordBusy">{{ passwordBusy ? 'Сохраняем…' : 'Изменить пароль' }}</button></form><p v-if="passwordError" class="form-error">{{ passwordError }}</p><p v-if="passwordSuccess" class="form-success">{{ passwordSuccess }}</p></section>
              <section class="password-section account-privacy-section">
                <div class="section-head"><div><h3>Мои данные</h3></div></div>
                <p class="account-privacy-copy">Можно скачать копию данных профиля и записей в JSON или удалить аккаунт. При удалении активные записи отменяются, а личные данные обезличиваются.</p>
                <div class="account-actions">
                  <button type="button" class="quiet-action" @click="exportAccountData">Скачать мои данные</button>
                  <button type="button" class="quiet-action danger-action" @click="openDeleteAccount">Удалить аккаунт</button>
                </div>
                <form v-if="deleteAccountOpen" class="password-form" @submit.prevent="confirmDeleteAccount">
                  <label class="field-label">Подтвердите пароль, чтобы удалить аккаунт<input v-model="deleteAccountPassword" type="password" autocomplete="current-password" required /></label>
                  <p v-if="deleteAccountError" class="form-error">{{ deleteAccountError }}</p>
                  <div class="account-actions">
                    <button type="submit" class="primary-button compact-button" :disabled="deleteAccountBusy">{{ deleteAccountBusy ? 'Удаляем…' : 'Удалить аккаунт' }}</button>
                    <button type="button" class="quiet-action" :disabled="deleteAccountBusy" @click="closeDeleteAccount">Отмена</button>
                  </div>
                </form>
              </section>
            </section>

            <div v-if="clientActive === clientNav[0].label || clientActive === clientNav[3].label" class="client-bottom-grid" :class="{ 'notifications-only': clientActive === clientNav[3].label }">
              <section class="surface notifications-card">
                <div class="section-head"><div><h2>Уведомления <span v-if="unread" class="unread-count">{{ unread }}</span></h2></div><button class="text-link" @click="markRead">Прочитать <Check :size="14" /></button></div>
                <div v-for="notification in notifications" :key="notification.id" class="notice-row" role="button" tabindex="0" @click="markNotificationRead(notification.id)"><span class="notice-icon" :class="notification.is_read ? 'tan' : 'green'"><Check v-if="notification.is_read" :size="16" /><Bell v-else :size="16" /></span><div><strong>{{ notification.message }}</strong><small>{{ formatNotificationDate(notification.created_at) }}</small></div><i v-if="!notification.is_read" class="unread-dot"></i></div>
                <div v-if="!notifications.length" class="notice-empty">&#1053;&#1077;&#1090; &#1091;&#1074;&#1077;&#1076;&#1086;&#1084;&#1083;&#1077;&#1085;&#1080;&#1081;</div>
              </section>
              <section v-if="clientActive === clientNav[0].label" class="gift-card">
                <div class="gift-card-copy">
                  <h2>Подарите<br />заботу близким</h2>
                  <p>Небольшой повод<br />почувствовать себя лучше.</p>
                  <button type="button" class="gift-button" @click="openGiftCertificate">Узнать подробнее <ArrowRight :size="14" /></button>
                </div>
                <img class="gift-image" :src="studioPhotos.care" alt="Уход в студии Zakolyuka" />
              </section>
            </div>
          </div>
        </div>
      </article>
    </section>

    <footer class="page-footer"><span>© 2025 Zakolyuka</span><span>Забота о коже начинается с внимания</span><a href="mailto:hello@zakolyuka.com">hello@zakolyuka.com</a><button class="logout-link" @click="logout">Выйти</button></footer>

    <Transition name="modal">
      <div v-if="portfolioPreview" class="modal-backdrop" @click.self="portfolioPreview = null">
        <section class="portfolio-preview" role="dialog" aria-modal="true" aria-label="Просмотр работы">
          <button type="button" class="modal-close" aria-label="Закрыть просмотр" @click="portfolioPreview = null"><X :size="19" /></button>
          <div class="portfolio-preview-media" :class="{ 'is-video': portfolioPreview.media_type === 'video' }">
            <video v-if="portfolioPreview.media_type === 'video'" :src="portfolioPreview.video" controls autoplay playsinline></video>
            <img v-else :src="portfolioPreview.image" :alt="portfolioPreview.title" />
          </div>
          <div class="portfolio-preview-copy">
            <p class="portfolio-preview-type">{{ portfolioPreview.media_type === 'video' ? 'Видео работы' : 'Фото работы' }}</p>
            <h2>{{ portfolioPreview.title }}</h2>
            <p v-if="portfolioPreview.caption" class="portfolio-preview-caption">{{ portfolioPreview.caption }}</p>
            <div class="portfolio-preview-footer">
              <div class="portfolio-card-stats">
                <span><Eye :size="15" /> {{ portfolioPreview.views_count }} просмотров</span>
                <button type="button" class="portfolio-like" :class="{ liked: portfolioPreview.is_liked }" @click="togglePortfolioLike(portfolioPreview)">
                  <Heart :size="16" :fill="portfolioPreview.is_liked ? 'currentColor' : 'none'" /> {{ portfolioPreview.likes_count }}
                </button>
              </div>
              <button type="button" class="primary-button compact-button" @click="portfolioPreview = null">Закрыть</button>
            </div>
          </div>
        </section>
      </div>
    </Transition>
    <Transition name="toast"><div v-if="toast" class="toast-message"><Check :size="17" /> {{ toast }}</div></Transition>
    <Transition name="modal">
      <div v-if="bookingOpen" class="modal-backdrop" @click.self="bookingOpen = false">
        <section class="booking-modal" role="dialog" aria-modal="true" aria-labelledby="booking-title">
          <button class="modal-close" aria-label="Закрыть" @click="bookingOpen = false"><X :size="19" /></button>
          <h2 id="booking-title">Время для себя</h2><p class="modal-intro">Выберите процедуру и удобное время визита.</p>
          <label class="field-label" for="service-choice">Процедура</label>
          <select id="service-choice" v-model="selectedServiceId"><option v-for="service in services" :key="service.id" :value="service.id">{{ service.title }} &#183; {{ formatServicePrice(service) }}</option></select>
          <div class="contact-fields"><label class="field-label">Куда написать?<select v-model="bookingContactMethod"><option value="telegram">Telegram</option><option value="instagram">Instagram</option></select></label><label class="field-label">Ваш username<input v-model="bookingContactValue" required maxlength="100" autocomplete="off" placeholder="@username" /></label></div><small class="modal-footnote">Косметолог использует его только для уточнения записи.</small>
          <label class="field-label care-input-label">&#1042;&#1072;&#1078;&#1085;&#1099;&#1077; &#1086;&#1089;&#1086;&#1073;&#1077;&#1085;&#1085;&#1086;&#1089;&#1090;&#1080; &#1080; &#1087;&#1086;&#1078;&#1077;&#1083;&#1072;&#1085;&#1080;&#1103;<textarea v-model="profileForm.care_notes" rows="3" maxlength="2000" placeholder="&#1053;&#1072;&#1087;&#1088;&#1080;&#1084;&#1077;&#1088;: &#1073;&#1086;&#1102;&#1089;&#1100; &#1074;&#1080;&#1076;&#1072; &#1082;&#1088;&#1086;&#1074;&#1080;, &#1073;&#1077;&#1088;&#1077;&#1084;&#1077;&#1085;&#1085;&#1086;&#1089;&#1090;&#1100;, &#1072;&#1083;&#1083;&#1077;&#1088;&#1075;&#1080;&#1103; &#1085;&#1072; &#1082;&#1086;&#1084;&#1087;&#1086;&#1085;&#1077;&#1085;&#1090;&#1099;, &#1095;&#1091;&#1074;&#1089;&#1090;&#1074;&#1080;&#1090;&#1077;&#1083;&#1100;&#1085;&#1072;&#1103; &#1082;&#1086;&#1078;&#1072"></textarea><small>&#1050;&#1086;&#1089;&#1084;&#1077;&#1090;&#1086;&#1083;&#1086;&#1075; &#1091;&#1074;&#1080;&#1076;&#1080;&#1090; &#1101;&#1090;&#1091; &#1080;&#1085;&#1092;&#1086;&#1088;&#1084;&#1072;&#1094;&#1080;&#1102; &#1074;&#1084;&#1077;&#1089;&#1090;&#1077; &#1089; &#1079;&#1072;&#1087;&#1080;&#1089;&#1100;&#1102;. &#1052;&#1086;&#1078;&#1085;&#1086; &#1086;&#1089;&#1090;&#1072;&#1074;&#1080;&#1090;&#1100; &#1087;&#1091;&#1089;&#1090;&#1099;&#1084;.</small></label>
          <div class="modal-appointment-meta"><label><CalendarDays :size="16" /><input v-model="selectedDate" type="date" :min="todayDate" /></label><span><Clock3 :size="16" /> {{ selectedService?.duration || "?" }}</span></div>
          <p v-if="selectedService?.contraindications" class="contraindication-alert"><strong>Перед записью:</strong> {{ selectedService.contraindications }}</p>
          <span class="field-label">Свободное время</span><div v-if="availabilityLoading" class="availability-message">&#1047;&#1072;&#1075;&#1088;&#1091;&#1078;&#1072;&#1077;&#1084;&#8230;</div><div v-else-if="availableSlots.length" class="time-slots"><button v-for="slot in availableSlots" :key="slot" :class="{ chosen: selectedTime === slot }" @click="selectedTime = slot">{{ slot }}</button></div><div v-else class="availability-message">&#1053;&#1072; &#1101;&#1090;&#1091; &#1076;&#1072;&#1090;&#1091; &#1085;&#1077;&#1090; &#1089;&#1074;&#1086;&#1073;&#1086;&#1076;&#1085;&#1086;&#1075;&#1086; &#1074;&#1088;&#1077;&#1084;&#1077;&#1085;&#1080;.</div><button v-if="!availabilityLoading && !availableSlots.length" class="quiet-action waitlist-button" :disabled="waitlistJoined" @click="joinWaitlist">{{ waitlistJoined ? 'Вы в листе ожидания' : 'Сообщить, если время освободится' }}</button>
          <div class="booking-total"><span>Стоимость процедуры</span><strong>{{ selectedService ? formatServicePrice(selectedService) : '—' }}</strong></div>
          <p v-if="selectedService?.priceNote" class="price-note modal-price-note">{{ selectedService.priceNote }}</p>
          <button class="primary-button modal-submit" :disabled="bookingBusy || availabilityLoading || !selectedTime || !bookingContactValue.trim()" @click="book">{{ bookingBusy ? 'Отправляем…' : 'Подтвердить запись' }} <ArrowRight :size="16" /></button>
          <small class="modal-footnote">Оплата производится после процедуры в студии. Онлайн-оплата не требуется.</small>
        </section>
      </div>
    </Transition>
    <Transition name="modal">
      <div v-if="selectedClient" class="modal-backdrop" @click.self="selectedClient = null">
        <section class="booking-modal details-modal" role="dialog" aria-modal="true" aria-labelledby="client-detail-title">
          <button class="modal-close" aria-label="Закрыть" @click="selectedClient = null"><X :size="19" /></button>
          <p class="modal-meta">Визитов: {{ selectedClient.visits }}</p><h2 id="client-detail-title">{{ selectedClient.name }}</h2>
          <div class="detail-grid"><span>Эл. почта</span><strong>{{ selectedClient.email || '—' }}</strong><span>Контакт</span><strong>{{ selectedClient.contact || '—' }}</strong><span>Последний визит</span><strong>{{ selectedClient.lastVisitLabel }}</strong></div>
          <section class="care-notes-box"><strong>Особенности и пожелания</strong><p>{{ selectedClient.careNotes || 'Клиент пока ничего не указал.' }}</p></section>
          <h3 class="subheading">История визитов</h3><div class="client-history"><div v-for="visit in selectedClient.history" :key="visit.id" class="client-history-row"><div><strong>{{ visit.serviceName }}</strong><small>{{ visit.dateLabel }} · {{ visit.start_time?.slice(0,5) }} · {{ formatBookingPrice(visit) }}</small></div><span class="status-pill" :class="{ waiting: visit.status === 'pending' }">{{ visit.status === 'completed' ? 'Завершена' : visit.status === 'cancelled' ? 'Отменена' : visit.status === 'confirmed' ? 'Подтверждена' : 'Ожидает' }}</span></div></div>
        </section>
      </div>
    </Transition>
    <Transition name="modal">
      <div v-if="serviceEditorOpen" class="modal-backdrop" @click.self="closeServiceEditor">
        <section class="booking-modal" role="dialog" aria-modal="true" aria-labelledby="service-editor-title">
          <button class="modal-close" aria-label="Закрыть" @click="closeServiceEditor"><X :size="19" /></button>
          <h2 id="service-editor-title">{{ serviceForm.id ? 'Изменить услугу' : 'Новая услуга' }}</h2>
          <form class="service-editor-form" @submit.prevent="saveService">
            <label class="field-label">Название<input v-model="serviceForm.name" maxlength="100" required /></label>
            <label class="field-label">Описание<textarea v-model="serviceForm.description" rows="3" required /></label>
            <label class="field-label">Противопоказания<textarea v-model="serviceForm.contraindications" rows="3" maxlength="3000" placeholder="Например: активное воспаление, индивидуальная непереносимость"></textarea><small>Укажите важные ограничения для клиента.</small></label>
            <label class="field-label">Фото услуги
              <span class="portfolio-file service-image-file"><Images :size="18" /><span>{{ serviceFile?.name || 'Выберите фото услуги' }}</span><input type="file" accept="image/jpeg,image/png,image/webp" @change="selectServiceFile" /></span>
              <small>JPG, PNG или WebP, до 8 МБ. Если фото не выбрано, останется стандартная картинка.</small>
            </label>
            <img v-if="serviceImagePreview" class="service-image-preview" :src="serviceImagePreview" :alt="serviceForm.name || 'Фото услуги'" />
            <div class="editor-grid">
              <label class="field-label">Цена от, ₴<input v-model.number="serviceForm.price_min" type="number" min="0" step="0.01" required /></label>
              <label class="field-label">Цена до, ₴<input v-model.number="serviceForm.price_max" type="number" min="0" step="0.01" required /></label>
              <label class="field-label">Единица цены<input v-model.trim="serviceForm.price_unit" maxlength="50" required placeholder="за процедуру или за 1 мл" /></label>
              <label class="field-label">Материалы на процедуру, ₴<input v-model.number="serviceForm.material_cost" type="number" min="0" step="0.01" required /><small>Себестоимость материалов для одного визита.</small></label>
              <label class="field-label">Длительность, минут<input v-model.number="serviceForm.duration_minutes" type="number" min="1" step="1" required /></label>
            </div>
            <p class="price-note modal-price-note">{{ PRICE_NOTE_FALLBACK }}</p>
            <button class="primary-button modal-submit"><Check :size="16" /> Сохранить услугу</button>
          </form>
        </section>
      </div>
    </Transition>
    <Transition name="modal">
      <div v-if="bookingDetail" class="modal-backdrop" @click.self="bookingDetail = null">
        <section class="booking-modal details-modal" role="dialog" aria-modal="true" aria-labelledby="booking-detail-title">
          <button class="modal-close" aria-label="Close" @click="bookingDetail = null"><X :size="19" /></button>
          <h2 id="booking-detail-title">{{ bookingDetail.clientName }}</h2>
          <div class="detail-grid"><span>Услуга</span><strong>{{ bookingDetail.serviceName }}</strong><span>Дата и время</span><strong>{{ bookingDetail.dateLabel }}, {{ bookingDetail.timeLabel }}</strong><span>Статус</span><strong>{{ bookingDetail.statusLabel }}</strong><span>Эл. почта</span><strong>{{ bookingDetail.client_email || '—' }}</strong><span>Контакт</span><strong>{{ bookingDetail.contact_method === 'instagram' ? 'Instagram' : 'Telegram' }} &#183; {{ bookingDetail.contact_value || '—' }}</strong><span>Стоимость</span><strong><template v-if="Number(bookingDetail.price_max || 0) > Number(bookingDetail.total_price || 0)">{{ Number(bookingDetail.total_price || 0).toLocaleString('ru-RU') }}–{{ Number(bookingDetail.price_max).toLocaleString('ru-RU') }} ₴</template><template v-else>{{ Number(bookingDetail.total_price || 0).toLocaleString('ru-RU') }} ₴</template> · {{ bookingDetail.price_unit || bookingDetail.servicePriceUnit }}</strong><span>Условия цены</span><strong>{{ bookingDetail.servicePriceNote || PRICE_NOTE_FALLBACK }}</strong><template v-if="Number(bookingDetail.certificate_amount || 0) > 0"><span>Сертификат</span><strong>−{{ Number(bookingDetail.certificate_amount).toLocaleString('ru-RU') }} ₴</strong></template><span>К оплате после процедуры</span><strong>{{ Number(bookingDetail.amount_due ?? bookingDetail.total_price ?? 0).toLocaleString('ru-RU') }} ₴</strong></div>
          <section v-if="bookingDetail.serviceDescription" class="booking-info-box"><strong>&#1054;&#1087;&#1080;&#1089;&#1072;&#1085;&#1080;&#1077; &#1087;&#1088;&#1086;&#1094;&#1077;&#1076;&#1091;&#1088;&#1099;</strong><p>{{ bookingDetail.serviceDescription }}</p></section>
          <section v-if="bookingDetail.serviceContraindications" class="care-notes-box booking-info-box"><strong>&#1055;&#1088;&#1086;&#1090;&#1080;&#1074;&#1086;&#1087;&#1086;&#1082;&#1072;&#1079;&#1072;&#1085;&#1080;&#1103;</strong><p>{{ bookingDetail.serviceContraindications }}</p></section>
          <a v-if="contactUrl(bookingDetail)" class="primary-button contact-open" :href="contactUrl(bookingDetail)" target="_blank" rel="noopener noreferrer">Открыть {{ bookingDetail.contact_method === 'instagram' ? 'Instagram' : 'Telegram' }} <ArrowRight :size="15" /></a>
          <section v-if="bookingDetail.client_care_notes" class="care-notes-box"><strong>Важные особенности и пожелания</strong><p>{{ bookingDetail.client_care_notes }}</p></section>
          <section v-if="bookingDetail.reschedule_requested && showStaffControls" class="care-notes-box"><strong>Запрос на перенос</strong><p>Клиент просит согласовать другое время. Свяжитесь с ним и отметьте запрос обработанным.</p><button class="quiet-action" @click="resolveReschedule(bookingDetail.id)">Запрос обработан</button></section>
          <section v-if="bookingDetail.reschedule_requested && showStaffControls" class="reschedule-editor"><strong>Согласовать новое время</strong><label class="field-label">Дата<input v-model="rescheduleForm.date" type="date" :min="todayDate" required /></label><label class="field-label">Начало<input v-model="rescheduleForm.start_time" type="time" required /></label><button class="primary-button compact-button" :disabled="!rescheduleForm.date || !rescheduleForm.start_time" @click="saveRescheduledBooking">Перенести и уведомить клиента</button></section>
          <section v-if="showStaffControls && bookingDetail.status === 'completed'" class="financial-entry-box">
            <strong>Финансы визита</strong>
            <p>Внесите, сколько получили за визит и сколько потратили на препараты и материалы. Прибыль рассчитается автоматически.</p>
            <div class="financial-grid">
              <label class="field-label">Получено, ₴<input v-model.number="financialForm.amount_received" type="number" min="0" step="0.01" placeholder="Например, 2500" /></label>
              <label class="field-label">Потрачено, ₴<input v-model.number="financialForm.amount_spent" type="number" min="0" step="0.01" placeholder="Например, 600" /></label>
            </div>
            <div class="financial-summary"><span>Прибыль по визиту</span><strong>{{ Number(bookingProfitPreview || 0).toLocaleString('ru-RU') }} ₴</strong></div>
            <small v-if="Number(bookingDetail.material_cost || 0) > 0">Материалы по карточке услуги: {{ Number(bookingDetail.material_cost).toLocaleString('ru-RU') }} ₴.</small>
            <button class="primary-button compact-button" :disabled="financialsBusy" @click="saveBookingFinancials">{{ financialsBusy ? 'Сохраняем…' : 'Сохранить финансы визита' }}</button>
          </section>
          <section v-if="showStaffControls && bookingDetail.status === 'completed'" class="certificate-redeem-box">
            <template v-if="bookingDetail.certificate && Number(bookingDetail.certificate_amount || 0) > 0">
              <strong>Сертификат применён</strong>
              <p>Скидка по сертификату: {{ Number(bookingDetail.certificate_amount).toLocaleString('ru-RU') }} ₴. К оплате после процедуры: {{ Number(bookingDetail.amount_due).toLocaleString('ru-RU') }} ₴.</p>
            </template>
            <template v-else>
              <strong>Подарочный сертификат</strong>
              <p>Проверьте код сертификата после процедуры и примените его к этому визиту.</p>
              <form class="redeem-form" @submit.prevent="redeemCertificate"><input v-model="redeemCode" maxlength="24" placeholder="ZAK-XXXXXXXXXX" autocomplete="off" required /><button class="primary-button compact-button" :disabled="redeemBusy || !redeemCode.trim()">{{ redeemBusy ? 'Применяем…' : 'Применить сертификат' }}</button></form>
            </template>
          </section>
          <section v-if="showStaffControls && bookingDetail.status === 'completed'" class="visit-followup-form"><label class="field-label">Внутренняя заметка косметолога<textarea v-model="bookingDetail.cosmetologist_notes" rows="3" maxlength="4000" placeholder="Что делали, реакция кожи и наблюдения"></textarea></label><label class="field-label">Рекомендации после процедуры<select v-model="selectedAftercareTemplate" @change="applyAftercareTemplate"><option value="">Выберите готовый текст или введите свой</option><option v-for="template in aftercareTemplates" :key="template.label" :value="template.label">{{ template.label }}</option></select><textarea v-model="bookingDetail.aftercare_instructions" rows="3" maxlength="4000" placeholder="Рекомендации будут видны клиенту после отправки"></textarea></label><label class="field-label">Рекомендуемая дата следующего визита<input v-model="bookingDetail.next_visit_date" type="date" :min="todayDate" /></label><div class="followup-actions"><button class="quiet-action" :disabled="visitNotesBusy" @click="saveVisitNotes">{{ visitNotesBusy ? 'Сохраняем…' : 'Сохранить заметки' }}</button><button class="primary-button compact-button" :disabled="visitNotesBusy || !bookingDetail.aftercare_instructions?.trim()" @click="sendAftercare">{{ visitNotesBusy ? 'Отправляем…' : 'Отправить рекомендации клиенту' }}</button></div></section>
          <section v-if="!showStaffControls && bookingDetail.status === 'completed' && bookingDetail.aftercare_instructions" class="booking-info-box"><strong>Рекомендации после процедуры</strong><p>{{ bookingDetail.aftercare_instructions }}</p></section>
          <p v-if="!showStaffControls && bookingDetail.status === 'completed' && bookingDetail.next_visit_date" class="panel-hint">Косметолог рекомендует повторный визит: {{ bookingDetail.next_visit_date }}</p>
          <p v-if="!showStaffControls && bookingDetail.status === 'completed' && !bookingDetail.aftercare_instructions && !bookingDetail.next_visit_date" class="panel-hint">Косметолог пока не добавил рекомендации.</p>
        </section>
      </div>
    </Transition>
    <Transition name="modal">
      <div v-if="giftCertificateOpen" class="modal-backdrop" @click.self="giftCertificateOpen = false">
        <section class="booking-modal" role="dialog" aria-modal="true" aria-labelledby="gift-certificate-title">
          <button class="modal-close" aria-label="Close" @click="giftCertificateOpen = false"><X :size="19" /></button>
          <h2 id="gift-certificate-title">Подарочный сертификат</h2><p class="modal-intro">Выберите сумму и укажите, кому отправить подарок.</p>
          <form class="gift-form" @submit.prevent="createGiftCertificate"><label class="field-label">Сумма, грн<input v-model.number="giftCertificateForm.amount" type="number" min="500" max="30000" step="100" required /></label><div class="amount-presets"><button v-for="amount in [1000, 1500, 2000, 3000, 5000]" :key="amount" type="button" :class="{ chosen: giftCertificateForm.amount === amount }" @click="giftCertificateForm.amount = amount">{{ amount.toLocaleString('uk-UA') }} ₴</button></div><label class="field-label">Имя получателя<input v-model.trim="giftCertificateForm.recipient_name" maxlength="120" required /></label><label class="field-label">Email получателя<input v-model.trim="giftCertificateForm.recipient_email" type="email" maxlength="254" required /></label><label class="field-label">Пожелание<textarea v-model="giftCertificateForm.message" rows="3" maxlength="500" placeholder="Небольшое поздравление"></textarea></label><p class="panel-hint">Это заявка, не оплата. Мы свяжемся для подтверждения оплаты вне сайта, затем косметолог выдаст код — он также придёт на email получателя. Оплата визита и сертификата производится после процедуры.</p><button class="primary-button modal-submit" :disabled="giftCertificateBusy">{{ giftCertificateBusy ? 'Отправляем...' : 'Оформить заявку' }} <ArrowRight :size="16" /></button></form>
        </section>
      </div>
    </Transition>
    <Transition name="modal">
      <div v-if="privacyPolicyOpen" class="modal-backdrop" @click.self="privacyPolicyOpen = false">
        <section class="booking-modal details-modal policy-modal" role="dialog" aria-modal="true" aria-labelledby="privacy-policy-title">
          <button class="modal-close" aria-label="Закрыть" @click="privacyPolicyOpen = false"><X :size="19" /></button>
          <h2 id="privacy-policy-title">Политика конфиденциальности</h2>
          <div class="policy-copy">
            <p>Студия Zakolyuka обрабатывает персональные данные клиентов только для записи на процедуры, связи по визиту и ведения истории обслуживания.</p>
            <p><strong>Какие данные собираем:</strong> имя и фамилию, логин, электронную почту, контакт для связи (Telegram или Instagram), пожелания и особенности здоровья, которые вы добровольно указываете в анкете, а также историю визитов и подарочных сертификатов.</p>
            <p><strong>Кто видит данные:</strong> ваши контакты, особенности и историю визитов видит косметолог студии. Технические данные хранятся на сервере сервиса и не передаются третьим лицам, кроме случаев, предусмотренных законом.</p>
            <p><strong>Как храним:</strong> данные защищены авторизацией. Пароль хранится только в виде необратимого хеша, а токены сессии — в локальном хранилище вашего браузера. Вы можете выйти из аккаунта в любой момент.</p>
            <p><strong>Ваши права:</strong> вы можете изменить или удалить свои данные в профиле либо запросить удаление аккаунта, написав на {{ studioInfo.email || 'hello@zakolyuka.com' }}. После удаления данные, необходимые для учёта завершённых визитов, могут храниться в объёме, требуемом законом.</p>
            <p><strong>Согласие:</strong> отмечая согласие при регистрации, вы разрешаете обработку указанных данных для работы личного кабинета и записи к косметологу.</p>
          </div>
          <button class="primary-button compact-button" @click="privacyPolicyOpen = false">Понятно</button>
        </section>
      </div>
    </Transition>
  </main>
</template>
