<script setup>
import { computed } from 'vue'
import {
  ArrowDownRight, ArrowLeft, ArrowRight, Bell, CalendarDays, Check, ChevronDown, CircleUserRound, Search,
  Clock3, Coins, House, LogOut, Plus, Scissors, Settings2, Sparkles, UsersRound, Gift, X, Images, Heart, Eye, Trash2,
} from '@lucide/vue'
import { studioPhotos } from './data'
import { dateLocale, t } from './i18n'
import LanguageSwitcher from './LanguageSwitcher.vue'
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
  studioInfo, landingServices, landingPortfolio, landingForm, landingBusy, saveLanding, loadPublicLanding, redeemCode, redeemBusy, redeemCertificate,
} = useZakolyuka()
const previewingClient = computed(() => Boolean(clientPreview?.value))
const showStaffBoard = computed(() => isStaff && !previewingClient.value)
const showStaffControls = computed(() => isStaff && !previewingClient.value)
const weekdays = ['Понедельник', 'Вторник', 'Среда', 'Четверг', 'Пятница', 'Суббота', 'Воскресенье']
</script>

<template>
  <main v-if="!authReady" class="auth-shell">
    <div class="auth-card"><LanguageSwitcher class="auth-locale" /><span class="brand-lockup"><span class="lotus-mark">❋</span><span>zakolyuka</span><small>{{ t('косметология') }}</small></span><p>{{ t('Подключаем ваш кабинет…') }}</p></div>
  </main>
  <main v-else-if="resetConfirmMode" class="auth-shell">
    <section class="auth-card">
      <LanguageSwitcher class="auth-locale" />
      <a class="auth-brand" href="/"><span class="lotus-mark">❋</span><span>zakolyuka</span></a>
      
      <h1>{{ resetConfirmDone ? t('Пароль обновлён') : t('Новый пароль') }}</h1>
      <template v-if="resetConfirmDone">
        <p class="auth-intro">{{ t('Теперь войдите в личный кабинет с новым паролем.') }}</p>
        <a class="primary-button auth-submit" href="/">{{ t('Войти') }} <ArrowRight :size="16" /></a>
      </template>
      <template v-else>
        <p class="auth-intro">{{ t('Придумайте новый пароль для входа в кабинет.') }}</p>
        <form class="auth-form" @submit.prevent="submitPasswordResetConfirm">
          <label class="field-label" for="reset-new-password">{{ t('Новый пароль') }}</label>
          <input id="reset-new-password" v-model="newPassword" type="password" autocomplete="new-password" required minlength="8" />
          <label class="field-label" for="reset-new-password-confirm">{{ t('Повторите пароль') }}</label>
          <input id="reset-new-password-confirm" v-model="newPasswordConfirm" type="password" autocomplete="new-password" required minlength="8" />
          <p v-if="resetConfirmError" class="form-error">{{ resetConfirmError }}</p>
          <button class="primary-button auth-submit" :disabled="resetConfirmBusy">{{ resetConfirmBusy ? t('Сохраняем…') : t('Сохранить пароль') }} <ArrowRight :size="16" /></button>
        </form>
      </template>
    </section>
  </main>
  <main v-else-if="!canAccessDashboard" class="auth-shell public-auth-shell">
    <div class="public-auth-layout">
      <div class="public-auth-toolbar"><LanguageSwitcher /></div>
      <section class="auth-card">
        <a class="auth-brand" href="/"><span class="lotus-mark">❋</span><span>zakolyuka</span></a>
        
        <h1>{{ user ? t('Этот кабинет предназначен для другого типа аккаунта') : (forgotPasswordMode ? t('Восстановление пароля') : (registerMode ? t('Создать аккаунт') : t('С возвращением'))) }}</h1>
        <p class="auth-intro" v-if="user">{{ t('Вы вошли как') }} {{ user.role === 'cosmetologist' ? t('косметолог') : t('клиент') }}.</p>
        <template v-if="user">
          <button class="primary-button auth-submit" @click="goToRole">{{ t('Открыть мой кабинет') }} <ArrowRight :size="16" /></button>
          <button class="auth-toggle" @click="logout">{{ t('Выйти из аккаунта') }}</button>
        </template>
        <form v-else-if="forgotPasswordMode" class="auth-form" @submit.prevent="submitForgotPassword">
          <p class="auth-intro">{{ t('Укажите email аккаунта — мы отправим ссылку для смены пароля.') }}</p>
          <label class="field-label" for="reset-email">{{ t('Электронная почта') }}</label>
          <input id="reset-email" v-model="resetEmail" type="email" autocomplete="email" required />
          <p v-if="resetMessage" class="form-success">{{ resetMessage }}</p>
          <p v-if="resetError" class="form-error">{{ resetError }}</p>
          <button class="primary-button auth-submit" :disabled="resetBusy">{{ resetBusy ? t('Отправляем…') : t('Отправить ссылку') }} <ArrowRight :size="16" /></button>
          <button type="button" class="auth-toggle" @click="forgotPasswordMode = false; resetError = ''; resetMessage = ''">{{ t('Вернуться к входу') }}</button>
        </form>
        <form v-else class="auth-form" @submit.prevent="submitAuth">
          <label class="field-label" for="auth-username">{{ t('Логин') }}</label>
          <input id="auth-username" v-model="username" autocomplete="username" required />
          <template v-if="registerMode">
            <label class="field-label" for="auth-email">{{ t('Электронная почта') }}</label>
            <input id="auth-email" v-model="email" type="email" autocomplete="email" required />
            <div class="name-fields"><div><label class="field-label" for="auth-first-name">{{ t('Имя') }}</label><input id="auth-first-name" v-model="firstName" autocomplete="given-name" /></div><div><label class="field-label" for="auth-last-name">{{ t('Фамилия') }}</label><input id="auth-last-name" v-model="lastName" autocomplete="family-name" /></div></div>
          </template>
          <label class="field-label" for="auth-password">{{ t('Пароль') }}</label>
          <input id="auth-password" v-model="password" type="password" :autocomplete="registerMode ? 'new-password' : 'current-password'" required minlength="8" />
          <label v-if="registerMode" class="consent-field"><input v-model="consentAccepted" type="checkbox" required /><span>{{ t('Я согласен(на) на обработку персональных данных и принимаю') }} <button type="button" class="inline-link" @click="privacyPolicyOpen = true">{{ t('политику конфиденциальности') }}</button>.</span></label>
          <p v-if="authError" class="form-error">{{ authError }}</p>
          <button class="primary-button auth-submit" :disabled="authBusy || (registerMode && !consentAccepted)">{{ authBusy ? t('Подождите…') : (registerMode ? t('Создать аккаунт') : t('Войти')) }} <ArrowRight :size="16" /></button>
          <button v-if="!isStaff && !registerMode" type="button" class="auth-toggle" @click="forgotPasswordMode = true; authError = ''; resetError = ''; resetMessage = ''">{{ t('Забыли пароль?') }}</button>
          <button v-if="!isStaff" type="button" class="auth-toggle" @click="registerMode = !registerMode; authError = ''">{{ registerMode ? t('Уже зарегистрированы? Войти') : t('Создать аккаунт клиента') }}</button>
          <p v-if="isStaff" class="auth-hint">{{ t('Аккаунт косметолога создаёт администратор студии.') }}</p>
        </form>
      </section>

      <section class="public-landing" :aria-label="t('О студии Zakolyuka')">
        <div class="public-landing-head">
          
          <h2>{{ studioInfo.hero_title || studioInfo.name || 'Zakolyuka' }}</h2>
          <p>{{ studioInfo.hero_subtitle || t('Мягкий уход, внимание к деталям и время только для вас. Запишитесь онлайн — оплата производится после процедуры.') }}</p>
        </div>
        <div class="public-info-grid">
          <div><span>{{ t('Адрес') }}</span><strong>{{ studioInfo.address || '—' }}</strong></div>
          <div><span>{{ t('Телефон') }}</span><strong><a v-if="studioInfo.phone" :href="`tel:${studioInfo.phone}`">{{ studioInfo.phone }}</a><template v-else>—</template></strong></div>
          <div><span>{{ t('Электронная почта') }}</span><strong><a v-if="studioInfo.email" :href="`mailto:${studioInfo.email}`">{{ studioInfo.email }}</a><template v-else>—</template></strong></div>
          <div><span>{{ t('Часы работы') }}</span><strong>{{ studioInfo.working_hours || '—' }}</strong></div>
        </div>
        <div v-if="studioInfo.instagram || studioInfo.telegram || studioInfo.map_url" class="public-socials">
          <a v-if="studioInfo.instagram" :href="studioInfo.instagram" target="_blank" rel="noopener noreferrer">Instagram <ArrowRight :size="13" /></a>
          <a v-if="studioInfo.telegram" :href="studioInfo.telegram" target="_blank" rel="noopener noreferrer">Telegram <ArrowRight :size="13" /></a>
          <a v-if="studioInfo.map_url" :href="studioInfo.map_url" target="_blank" rel="noopener noreferrer">{{ t('Карта проезда') }} <ArrowRight :size="13" /></a>
        </div>
        <div class="public-block">
          <div class="section-head"><h3>{{ studioInfo.services_title || t('Наши услуги') }}</h3><span class="summary-count">{{ landingServices.length }}</span></div>
          <div v-if="landingServices.length" class="public-service-grid">
            <article v-for="service in landingServices" :key="service.id" class="public-service-card">
              <img :src="service.image" :alt="service.title" />
              <div><strong>{{ service.title }}</strong><small>{{ service.duration }} · {{ formatServicePrice(service) }}</small><p v-if="service.priceNote" class="price-note">{{ service.priceNote }}</p><p v-if="service.description">{{ service.description }}</p><p v-if="service.contraindications" class="public-contra"><strong>{{ t('Противопоказания:') }}</strong> {{ service.contraindications }}</p></div>
            </article>
          </div>
          <p v-else class="panel-hint">{{ studioInfo.services_empty_text || t('Каталог услуг скоро появится.') }}</p>
        </div>
        <div v-if="landingPortfolio.length" class="public-block public-works-block">
          <div class="section-head works-section-head">
            <div><h3>{{ studioInfo.works_title || t('Работы косметолога') }}</h3><p class="works-lead">{{ studioInfo.works_lead || t('Реальные результаты процедур в студии Zakolyuka.') }}</p></div>
            <span class="summary-count">{{ landingPortfolio.length }} {{ t('работ') }}</span>
          </div>
          <div class="public-portfolio-grid">
            <figure v-for="work in landingPortfolio" :key="work.id" class="public-work-card" :class="{ 'is-video': work.media_type === 'video' }">
              <div class="public-work-media">
                <video v-if="work.media_type === 'video'" :src="work.video" muted playsinline controls preload="metadata"></video>
                <img v-else :src="work.image" :alt="work.title" />
                <span v-if="work.media_type === 'video'" class="portfolio-video-badge">{{ t('Видео') }}</span>
              </div>
              <figcaption>
                <strong>{{ work.title }}</strong>
                <small v-if="work.caption">{{ work.caption }}</small>
                <span class="public-work-meta"><Eye :size="14" /> {{ work.views_count }}</span>
              </figcaption>
            </figure>
          </div>
        </div>
        <p class="panel-hint public-payment-note">{{ studioInfo.payment_note || t('Онлайн-оплата не требуется. Оплата визита и подарочных сертификатов производится после процедуры или при подтверждении у косметолога.') }}</p>
      </section>
    </div>
  </main>
  <main v-else class="canvas">
    <header class="page-heading">
      <a class="wordmark" href="#top" :aria-label="t('Zakolyuka — на главную')">
        <span class="lotus" aria-hidden="true">❋</span>
        <span>zakolyuka</span>
      </a>
      <div class="heading-note"><span class="live-dot"></span> {{ t('Студия косметологии') }} <span class="note-divider">·</span> {{ t('Запорожье') }}</div>
      <a class="contact-link" href="mailto:hello@zakolyuka.com">{{ t('Связаться') }} <ArrowRight :size="15" /></a>
    </header>

    <section class="boards" id="top" :aria-label="isStaff ? t('Кабинет косметолога Zakolyuka') : t('Кабинет клиента Zakolyuka')">
      <article v-if="showStaffBoard" class="board staff-board">
        <aside class="sidebar">
          <a class="brand-lockup" href="#top" @click.prevent="goToStaffSection(staffNav[0].label)"><span class="lotus-mark">❋</span><span>zakolyuka</span><small>{{ t('косметология') }}</small></a>
          <div class="side-label">{{ t('Рабочее пространство') }}</div>
          <nav :aria-label="t('Панель косметолога')">
            <button v-for="item in staffNav" :key="item.label" class="nav-item" :class="{ active: staffActive === item.label }" @click="goToStaffSection(item.label)">
              <component :is="item.icon" :size="17" :stroke-width="1.7" /><span>{{ t(item.label) }}</span><span v-if="item.label === staffNav[1].label && (unread || bookingsRescheduleCount)" class="nav-count">{{ unread + bookingsRescheduleCount }}</span>
              <span v-if="item.label === 'Записи'" class="nav-count">{{ staffBookings.length }}</span>
            </button>
            <button class="nav-item staff-logout" @click="logout"><LogOut :size="17" /><span>{{ t('Выйти') }}</span></button>
          </nav>
          <div class="sidebar-bottom">
            <LanguageSwitcher class="sidebar-locale" />
            <button v-if="user?.role === 'cosmetologist'" class="nav-item preview-switch" @click="enterClientPreview"><Eye :size="17" /><span>{{ t('Перейти в клиента') }}</span></button>
            <button class="nav-item" @click="goToStaffSection(staffNav[7].label)"><Settings2 :size="17" /><span>{{ t('Профиль') }}</span></button>
            <button class="profile-mini profile-button" @click="goToStaffSection(staffNav[7].label)"><div class="avatar avatar-staff">{{ userInitial }}</div><div><strong>{{ userName }}</strong><small>{{ t('Косметолог') }}</small></div><ChevronDown :size="15" /></button>
          </div>
        </aside>

        <div class="board-main">
          <div class="board-content">
            <div v-if="pageError" class="api-error">{{ pageError }} <button @click="loadDashboard">Retry</button></div>
            <template v-if="staffActive === staffNav[0].label">
            <section class="staff-hero">
              <div class="hero-copy">
                <p class="hero-date">{{ todayLabel }}</p>
                <h1>{{ staffTitle }}<br /><em>{{ t('в Zakolyuka') }}</em></h1>
                <p>{{ t('Сегодня в расписании') }} {{ allStaffBookings.length }} {{ t('записей.') }}<br />{{ t('Планируйте свой день в одном месте.') }}</p>
                <button class="hero-link" @click="goToStaffSection(staffNav[4].label)">{{ t('Открыть расписание') }} <ArrowRight :size="15" /></button>
                <small class="hero-meta">{{ userName }} {{ t('· косметолог') }}</small>
              </div>
              <img class="hero-image" :src="studioPhotos.portrait" :alt="t('Косметолог за работой')" />
            </section>

            <section class="metric-row" :aria-label="t('Показатели за сегодня')">
              <div class="metric"><span class="metric-label">{{ t('Всего записей') }}</span><strong>{{ statistics.total_bookings ?? '—' }}</strong><small>{{ statistics.pending_bookings ?? 0 }} {{ t('ожидают ответа') }}</small></div>
              <div class="metric"><span class="metric-label">{{ t('Клиенты') }}</span><strong>{{ statistics.total_clients ?? '—' }}</strong><small>{{ t('с записями в студии') }}</small></div>
              <div class="metric profit-metric"><span class="metric-label">{{ t('Чистая прибыль за месяц') }}</span><strong>{{ Number(overviewRevenue.net_profit || 0).toLocaleString('ru-RU') }} <i>₴</i></strong><small>{{ t('после расходов и себестоимости') }}</small></div>
            </section>

            <div class="staff-grid">
              <section class="surface agenda-card">
                <div class="section-head"><div><h2>{{ t('Ближайшие записи') }}</h2></div><button class="text-link" @click="goToStaffSection(staffNav[1].label)">{{ t('Все записи') }} <ArrowRight :size="15" /></button></div>
                <div class="agenda-date"><CalendarDays :size="16" /> {{ t('Ближайшие визиты') }} <span>{{ staffBookings.length }} {{ t('записей') }}</span></div>
                <div v-for="booking in staffBookings" :key="booking.id" class="agenda-row">
                  <time>{{ booking.timeLabel }}</time><div class="agenda-person"><strong>{{ booking.clientName }}</strong><small>{{ booking.serviceName }} · {{ booking.dateLabel }}</small></div><span class="status-pill" :class="{ waiting: booking.status === 'pending', arrived: booking.status === 'completed' }">{{ booking.statusLabel }}</span><button v-if="booking.status === 'pending'" class="mini-action" @click="confirmBooking(booking.id)">{{ t('Подтвердить') }}</button><button v-else-if="booking.status === 'confirmed'" class="mini-action" @click="completeBooking(booking.id)">{{ t('Завершить') }}</button>
                </div>
              </section>

              <section class="surface revenue-card">
                <div class="section-head"><div><h2>{{ t('Выручка') }}</h2></div><span class="select-button">{{ t('Этот месяц') }}</span></div>
                <div class="revenue-total">{{ Number(overviewRevenue.total_revenue || 0).toLocaleString('ru-RU') }} ₴</div>
                <div class="revenue-detail"><span>{{ t('Средний чек') }}</span><strong>{{ Number(overviewRevenue.average_check || 0).toLocaleString('ru-RU') }} ₴</strong></div>
                <div class="revenue-detail"><span>{{ t('Завершённых визитов') }}</span><strong>{{ overviewRevenue.completed_bookings ?? 0 }}</strong></div>
              </section>
            </div>

            <section class="surface popular-section">
              <div class="section-head"><div><h2>{{ t('Популярные услуги') }}</h2></div><button class="text-link" @click="goToStaffSection(staffNav[3].label)">{{ t('Все услуги') }} <ArrowRight :size="15" /></button></div>
              <div class="service-grid compact-services">
                <button v-for="service in popularServices" :key="service.id" class="service-card" @click="editService(service)">
                  <img :src="service.image" :alt="service.title" /><span class="service-arrow"><ArrowDownRight :size="15" /></span><strong>{{ service.title }}</strong><small>{{ formatServicePrice(service) }} <span>· {{ service.duration }}</span></small><small class="price-note">{{ service.priceNote }}</small>
                </button>
              </div>
            </section>
            </template>

            <section v-if="staffActive === staffNav[1].label" class="surface management-panel">
              <div class="section-head"><div><h2>{{ t('Записи клиентов') }}</h2></div><button class="text-link" @click="loadDashboard">{{ t('Обновить') }} <ArrowRight :size="15" /></button></div>
              <div class="booking-tools"><label class="booking-search"><Search :size="16" /><input v-model="staffBookingSearch" type="search" :placeholder="t('Поиск: клиент, услуга, контакт')" /></label><label class="booking-filter"><span>{{ t('Статус') }}</span><select v-model="staffBookingStatus"><option value="all">{{ t('Все активные') }}</option><option value="pending">{{ t('Ожидают подтверждения') }}</option><option value="confirmed">{{ t('Подтверждены') }}</option><option value="reschedule">{{ t('Нужен перенос') }}</option></select></label></div>
              <div v-if="!allStaffBookings.length" class="empty-appointment">{{ t('Активных записей пока нет') }}</div>
              <div v-else-if="!filteredStaffBookings.length" class="empty-appointment">{{ t('По выбранным условиям записей не найдено') }}</div>
              <div v-for="booking in filteredStaffBookings" :key="booking.id" class="management-row"><div><strong>{{ booking.clientName }}</strong><small>{{ booking.serviceName }} · {{ booking.dateLabel }}, {{ booking.timeLabel }}</small><small v-if="booking.reschedule_requested" class="attention-note">{{ t('Клиент просит перенос') }}</small><small v-else-if="booking.client_confirmed">{{ t('Клиент подтвердил визит') }}</small></div><span class="status-pill" :class="{ waiting: booking.status === 'pending' }">{{ booking.statusLabel }}</span><button v-if="booking.reschedule_requested" class="quiet-action" @click="resolveReschedule(booking.id)">{{ t('Запрос обработан') }}</button><button v-if="booking.status === 'pending'" class="mini-action" @click="confirmBooking(booking.id)">{{ t('Подтвердить') }}</button><button v-else class="mini-action" @click="completeBooking(booking.id)">{{ t('Завершить') }}</button><button class="quiet-action" @click="cancelBooking(booking.id)">{{ t('Отменить') }}</button><button class="quiet-action" @click="openBookingDetails(booking)">{{ t('Подробнее') }}</button></div>
              <div class="completed-heading"><div><h3 class="subheading">{{ t('Завершённые визиты') }}</h3><small class="panel-hint">{{ t('После процедуры внесите, сколько получили и сколько потратили — прибыль посчитается автоматически.') }}</small></div></div>
              <div v-if="!completedStaffBookings.length" class="empty-appointment">{{ t('Завершённых визитов пока нет') }}</div>
              <div v-for="booking in completedStaffBookings" :key="`done-${booking.id}`" class="management-row completed-row">
                <div><strong>{{ booking.clientName }}</strong><small>{{ booking.serviceName }} · {{ booking.dateLabel }}, {{ booking.timeLabel }}</small><small>{{ t('Прибыль:') }} {{ Number(booking.profit || 0).toLocaleString('ru-RU') }} ₴ · {{ booking.amount_received !== null && booking.amount_received !== undefined ? t('получено ') + Number(booking.amount_received).toLocaleString('ru-RU') + ' ₴' : t('финансы не внесены') }}</small></div>
                <button class="primary-button compact-button" @click="openBookingDetails(booking)">{{ booking.amount_received !== null && booking.amount_received !== undefined ? t('Изменить финансы') : t('Внести финансы') }}</button>
              </div>
            </section>

            <section v-if="staffActive === staffNav[2].label" class="surface management-panel">
              <div class="section-head"><div><h2>{{ t('Клиенты') }}</h2></div><span class="summary-count">{{ clients.length }}</span></div>
              <label class="client-search"><Search :size="16" /><input v-model="clientSearch" :placeholder="t('Поиск по имени, контакту или особенностям')" /></label>
              <div v-if="!filteredClients.length" class="empty-appointment">{{ clients.length ? t('Ничего не найдено по этому запросу') : t('Список появится после первых записей') }}</div>
              <button v-for="client in filteredClients" :key="client.id" class="management-row client-row" @click="selectedClient = client"><div><strong>{{ client.name }}</strong><small>{{ client.email || client.contact || t('Контакт пока не указан') }}</small><small v-if="client.careNotes" class="client-care-preview">{{ t('Особенности:') }} {{ client.careNotes }}</small></div><span class="client-visits">{{ client.visits }} {{ t('визитов · последний') }} {{ client.lastVisitLabel }}</span><ArrowRight :size="16" /></button>
            </section>

            <section v-if="staffActive === staffNav[3].label" class="surface management-panel">
              <div class="section-head"><div><h2>{{ t('Услуги') }}</h2></div><button class="primary-button compact-button" @click="editService()"><Plus :size="15" /> {{ t('Добавить услугу') }}</button></div>
              <div class="staff-service-list"><article v-for="service in services" :key="service.id" class="staff-service"><img :src="service.image" :alt="service.title" /><div class="staff-service-copy"><strong>{{ service.title }}</strong><small>{{ service.description }}</small><small v-if="service.contraindications" class="contraindication-note"><strong>{{ t('Противопоказания:') }}</strong> {{ service.contraindications }}</small><span>{{ formatServicePrice(service) }} · {{ service.duration }} {{ t('· материалы') }} {{ service.materialCost.toLocaleString('ru-RU') }} ₴ <i v-if="!service.isActive">{{ t('· скрыта') }}</i></span><small class="price-note">{{ service.priceNote }}</small></div><button class="quiet-action" @click="editService(service)">{{ t('Изменить') }}</button><button class="quiet-action danger-action" :disabled="!service.isActive" @click="archiveService(service.id)">{{ t('Скрыть') }}</button></article></div>
            </section>

            <section v-if="staffActive === staffNav[4].label" class="management-panel schedule-layout">
              <section class="surface schedule-card schedule-export-card"><div class="section-head"><div><h2>{{ t('Экспорт расписания') }}</h2></div></div><div class="schedule-export-controls"><label class="field-label">{{ t('С даты') }}<input v-model="scheduleExportRange.from" type="date" required /></label><label class="field-label">{{ t('По дату') }}<input v-model="scheduleExportRange.to" type="date" :min="scheduleExportRange.from" required /></label><button class="primary-button compact-button" :disabled="scheduleExportBusy || !scheduleExportRange.from || !scheduleExportRange.to" @click="exportSchedule">{{ scheduleExportBusy ? t('Готовим файл…') : t('Скачать CSV') }}</button></div><p class="panel-hint">{{ t('Выгружаются все записи за период, кроме отменённых. Файл откроется в Excel и других таблицах.') }}</p></section>
              <section class="surface schedule-card"><div class="section-head"><div><h2>{{ t('Рабочие часы') }}</h2></div></div>
                <form class="schedule-form" @submit.prevent="saveSchedule"><label class="field-label">{{ t('День недели') }}<select v-model.number="scheduleForm.weekday"><option v-for="(day, index) in weekdays" :key="day" :value="index">{{ t(day) }}</option></select></label><label class="field-label">{{ t('Начало') }}<input v-model="scheduleForm.start_time" type="time" required /></label><label class="field-label">{{ t('Окончание') }}<input v-model="scheduleForm.end_time" type="time" required /></label><button class="primary-button compact-button"><Plus :size="15" /> {{ scheduleForm.id ? t('Сохранить') : t('Добавить интервал') }}</button></form>
                <div v-for="item in schedules" :key="item.id" class="management-row schedule-row" :class="{ 'is-inactive': !item.is_active }"><div><strong>{{ t(weekdays[item.weekday] || '') }}</strong><small>{{ item.start_time.slice(0,5) }}–{{ item.end_time.slice(0,5) }} · {{ item.is_active ? t('Активно') : t('Отключено') }}</small></div><button class="quiet-action" @click="editSchedule(item)">{{ t('Изменить') }}</button><button class="quiet-action" :class="{ 'danger-action': item.is_active }" @click="toggleSchedule(item)">{{ item.is_active ? t('Отключить') : t('Включить') }}</button><button class="quiet-action danger-action schedule-delete" @click="removeSchedule(item)">{{ t('Удалить') }}</button></div>
              </section>
              <section class="surface schedule-card"><div class="section-head"><div><h2>{{ t('Выходные и исключения') }}</h2></div></div>
                <form class="exception-form" @submit.prevent="saveException"><label class="field-label">{{ t('Дата') }}<input v-model="exceptionForm.date" type="date" :min="todayDate" required /></label><label class="check-field"><input v-model="exceptionForm.is_day_off" type="checkbox" /> {{ t('Выходной день') }}</label><template v-if="!exceptionForm.is_day_off"><label class="field-label">{{ t('Начало') }}<input v-model="exceptionForm.start_time" type="time" required /></label><label class="field-label">{{ t('Окончание') }}<input v-model="exceptionForm.end_time" type="time" required /></label></template><label class="field-label full-field">{{ t('Причина') }}<input v-model="exceptionForm.reason" maxlength="255" /></label><button class="primary-button compact-button">{{ t('Сохранить исключение') }}</button></form>
                <div v-for="item in exceptions" :key="item.id" class="management-row"><div><strong>{{ item.date }} · {{ item.is_day_off ? t('Выходной') : `${item.start_time.slice(0,5)}–${item.end_time.slice(0,5)}` }}</strong><small>{{ item.reason || t('Без комментария') }}</small></div><button class="quiet-action danger-action" @click="deleteException(item.id)">{{ t('Удалить') }}</button></div>
              </section>
            </section>

            <section v-if="staffActive === staffNav[5].label" class="surface management-panel">
              <div class="section-head"><div><h2>{{ t('Статистика') }}</h2></div><label class="period-select">{{ t('Период') }}<select v-model="statsPeriod"><option value="week">{{ t('7 дней') }}</option><option value="month">{{ t('Этот месяц') }}</option><option value="quarter">{{ t('3 месяца') }}</option><option value="year">{{ t('Этот год') }}</option></select></label></div>
              <p class="analytics-caption">{{ t('Записи и клиенты считаются по дате визита. Выручка — фактически полученные суммы по завершённым визитам. Расходы процедур — суммы, которые вы внесли после визита. Чистая прибыль = выручка − расходы процедур − расходы за период. Выручка на обзорном экране всегда показывает текущий месяц.') }}</p>
              <div class="period-profit-card"><div><span>{{ t('Прибыль за выбранный период') }}</span><small>{{ statsPeriod === 'week' ? t('Последние 7 дней') : statsPeriod === 'month' ? t('С текущего месяца') : statsPeriod === 'quarter' ? t('Последние 3 месяца') : t('С начала года') }}</small></div><strong>{{ Number(profitSummary.net_profit ?? revenue.net_profit ?? 0).toLocaleString('ru-RU') }} ₴</strong></div>
              <div class="analytics-grid"><div class="metric"><span class="metric-label">{{ t('Записи') }}</span><strong>{{ monthlyStatistics.total_bookings ?? 0 }}</strong></div><div class="metric"><span class="metric-label">{{ t('Клиенты') }}</span><strong>{{ monthlyStatistics.total_clients ?? 0 }}</strong></div><div class="metric"><span class="metric-label">{{ t('Завершено') }}</span><strong>{{ monthlyStatistics.completed_bookings ?? 0 }}</strong></div><div class="metric"><span class="metric-label">{{ t('Средний чек') }}</span><strong>{{ Number(revenue.average_check || 0).toLocaleString('ru-RU') }} ₴</strong></div><div class="metric"><span class="metric-label">{{ t('Выручка') }}</span><strong>{{ Number(revenue.total_revenue || 0).toLocaleString('ru-RU') }} ₴</strong></div><div class="metric"><span class="metric-label">{{ t('Расходы') }}</span><strong>{{ Number(revenue.total_expenses || 0).toLocaleString('ru-RU') }} ₴</strong></div><div class="metric"><span class="metric-label">{{ t('Себестоимость процедур') }}</span><strong>{{ Number(revenue.procedure_costs || 0).toLocaleString('ru-RU') }} ₴</strong></div><div class="metric profit-metric"><span class="metric-label">{{ t('Чистая прибыль') }}</span><strong>{{ Number(revenue.net_profit || 0).toLocaleString('ru-RU') }} ₴</strong></div></div>
              <section class="revenue-chart-card"><div class="section-head"><div><h3>{{ t('Выручка по дням и месяцам') }}</h3></div><strong>{{ Number(revenue.total_revenue || 0).toLocaleString('ru-RU') }} ₴</strong></div><div v-if="revenueChart.values?.some(value => Number(value) > 0)" class="analytics-bars"><div v-for="(value, index) in revenueChart.values" :key="revenueChart.labels[index]" class="analytics-bar-column"><span v-if="Number(value) > 0">{{ Number(value).toLocaleString('ru-RU') }} ₴</span><i v-if="Number(value) > 0" :style="{ height: `${Number(value) / Math.max(...revenueChart.values.map(Number)) * 100}%` }"></i><small v-if="Number(value) > 0 || index === 0 || index === revenueChart.values.length - 1 || index % 7 === 0">{{ revenueChart.labels[index] }}</small></div></div><p v-else class="availability-message">{{ t('За выбранный период завершённых записей с выручкой пока нет.') }}</p></section>
              <h3 class="subheading">{{ t('Популярные услуги') }}</h3><div v-for="item in popularServiceStats" :key="item.service__name" class="management-row"><strong>{{ item.service__name }}</strong><span>{{ item.booking_count }} {{ t('завершённых записей') }}</span></div>
              <section class="expense-manager"><div class="section-head"><div><h3>{{ t('Расходы') }}</h3></div><strong>{{ expenses.length }} {{ t('записей') }}</strong></div><form class="expense-form" @submit.prevent="saveExpense"><label class="field-label">{{ t('Дата') }}<input v-model="expenseForm.date" type="date" required /></label><label class="field-label">{{ t('Сумма, ₴') }}<input v-model.number="expenseForm.amount" type="number" min="0.01" step="0.01" required /></label><label class="field-label">{{ t('Категория') }}<select v-model="expenseForm.category"><option value="materials">{{ t('Материалы') }}</option><option value="rent">{{ t('Аренда') }}</option><option value="equipment">{{ t('Оборудование') }}</option><option value="other">{{ t('Другое') }}</option></select></label><label class="field-label">{{ t('Описание') }}<input v-model="expenseForm.description" maxlength="255" :placeholder="t('Например, сыворотка и маски')" /></label><button class="primary-button compact-button">{{ t('Добавить расход') }}</button></form><div v-if="!expenses.length" class="empty-appointment">{{ t('Расходов за выбранный период пока нет') }}</div><div v-for="expense in expenses" :key="expense.id" class="management-row expense-row"><div><strong>{{ expense.category === 'materials' ? t('Материалы') : expense.category === 'rent' ? t('Аренда') : expense.category === 'equipment' ? t('Оборудование') : t('Другое') }}</strong><small>{{ expense.date }} · {{ expense.description || t('Без описания') }}</small></div><strong>−{{ Number(expense.amount).toLocaleString('ru-RU') }} ₴</strong><button class="quiet-action danger-action" :aria-label="t('Удалить расход')" @click="deleteExpense(expense.id)"><Trash2 :size="15" /></button></div></section>
            </section>

            <section v-if="staffActive === staffNav[6].label" class="surface management-panel">
              <div class="section-head"><div><h2>{{ t('Заявки на сертификаты') }}</h2></div><span class="summary-count">{{ certificateOrders.filter(order => order.status === 'requested').length }} {{ t('ожидают') }}</span></div>
              <p class="panel-hint">{{ t('Подтвердите оплату вне сайта, затем выдайте код сертификата.') }}</p>
              <div v-if="!certificateOrders.length" class="empty-appointment">{{ t('Заявок пока нет.') }}</div>
              <article v-for="order in certificateOrders" :key="order.id" class="certificate-row"><div class="certificate-row-main"><strong>{{ Number(order.amount).toLocaleString('uk-UA') }} ₴ · {{ order.recipient_name }}</strong><small>{{ order.buyer_name }} · {{ order.buyer_email }} · {{ order.recipient_email }} · {{ new Date(order.created_at).toLocaleDateString(dateLocale) }}</small><small v-if="order.expires_at">{{ t('Действует до') }} {{ new Date(order.expires_at).toLocaleDateString(dateLocale) }}</small><small v-if="order.redeemed_at">{{ t('Использован') }} {{ new Date(order.redeemed_at).toLocaleDateString(dateLocale) }}</small><p v-if="order.message">{{ order.message }}</p></div><span class="status-pill" :class="{ waiting: order.status === 'requested' }">{{ order.status === 'redeemed' ? t('Использован') : order.status === 'issued' ? (order.is_expired ? t('Срок истёк') : t('Выдан')) : t('Ожидает оплаты') }}</span><button v-if="order.status === 'requested'" class="quiet-action" @click="issueGiftCertificate(order.id)">{{ t('Выдать после оплаты') }}</button><button v-else-if="order.code" class="quiet-action" @click="copyCertificateCode(order.code)">{{ order.code }} {{ t('· Копировать') }}</button></article>
            </section>

            <section v-if="staffActive === staffNav[8].label" class="surface management-panel works-panel">
              <header class="works-head">
                <div class="works-head-copy">
                  <h2>{{ t('Работы косметолога') }}</h2>
                  <p class="works-lead">{{ t('Реальные результаты процедур: фото и видео, которые клиенты видят на сайте и в личном кабинете.') }}</p>
                </div>
                <div class="works-count"><strong>{{ portfolioWorks.length }}</strong><span>{{ t('работ опубликовано') }}</span></div>
              </header>
              <form class="portfolio-upload" @submit.prevent="uploadPortfolioWork">
                <div class="portfolio-upload-head">
                  <div><h3>{{ t('Добавить работу') }}</h3><p>{{ t('Загрузите одно фото или короткое видео и коротко опишите результат.') }}</p></div>
                  <span class="portfolio-hint">{{ t('JPG, PNG, WebP до 8 МБ · MP4, WebM, MOV до 100 МБ') }}</span>
                </div>
                <label class="portfolio-file">
                  <span class="portfolio-file-icon"><Images :size="22" /></span>
                  <span class="portfolio-file-copy"><strong>{{ portfolioFile?.name || t('Выберите фото или видео работы') }}</strong><small>{{ t('Нажмите, чтобы выбрать файл на устройстве') }}</small></span>
                  <input type="file" accept="image/jpeg,image/png,image/webp,video/mp4,video/webm,video/quicktime,video/x-m4v" required @change="selectPortfolioFile" />
                </label>
                <div class="portfolio-upload-fields">
                  <label class="field-label">{{ t('Название') }}<input v-model="portfolioForm.title" maxlength="120" required :placeholder="t('Например, результат чистки лица')" /></label>
                  <label class="field-label">{{ t('Описание') }}<textarea v-model="portfolioForm.caption" maxlength="1200" rows="3" :placeholder="t('Коротко о процедуре и результате')"></textarea></label>
                </div>
                <div class="portfolio-upload-actions">
                  <button class="primary-button" :disabled="portfolioBusy"><Plus :size="16" />{{ portfolioBusy ? t('Загружаю…') : t('Опубликовать работу') }}</button>
                  <small class="portfolio-hint">{{ t('Работа сразу появится в галерее для клиентов.') }}</small>
                </div>
              </form>
              <div v-if="!portfolioWorks.length" class="works-empty">
                <span class="works-empty-icon"><Images :size="24" /></span>
                <strong>{{ t('Работ пока нет') }}</strong>
                <p>{{ t('Добавьте первое фото или видео после процедуры — они появятся здесь и в галерее для клиентов.') }}</p>
              </div>
              <div v-else class="portfolio-grid">
                <article v-for="work in portfolioWorks" :key="work.id" class="portfolio-card">
                  <button type="button" class="portfolio-photo" :class="{ 'is-video': work.media_type === 'video' }" :aria-label="t('Открыть работу: {arg1}', { arg1: work.title })" @click="openPortfolioWork(work)">
                    <video v-if="work.media_type === 'video'" :src="`${work.video}#t=0.1`" muted playsinline preload="metadata"></video>
                    <img v-else :src="work.image" :alt="work.title" />
                    <span v-if="work.media_type === 'video'" class="portfolio-video-badge">{{ t('Видео') }}</span>
                  </button>
                  <div class="portfolio-card-copy">
                    <h3>{{ work.title }}</h3>
                    <p v-if="work.caption">{{ work.caption }}</p>
                    <div class="portfolio-card-stats">
                      <span><Eye :size="14" /> {{ work.views_count }} {{ t('просмотров') }}</span>
                      <span><Heart :size="14" /> {{ work.likes_count }}</span>
                    </div>
                    <div class="portfolio-card-actions">
                      <button type="button" class="quiet-action" @click="openPortfolioWork(work)">{{ t('Открыть') }}</button>
                      <button type="button" class="quiet-action danger-action" :aria-label="t('Удалить работу')" @click="deletePortfolioWork(work)"><Trash2 :size="15" /> {{ t('Удалить') }}</button>
                    </div>
                  </div>
                </article>
              </div>
            </section>

            <section v-if="staffActive === staffNav[7].label" class="surface management-panel profile-panel">
              <div class="section-head"><div><h2>{{ t('Профиль косметолога') }}</h2></div></div>
              <div v-if="user && !user.email_verified" class="verify-notice"><div><strong>{{ t('Подтвердите электронную почту') }}</strong><p>{{ t('Мы отправили ссылку на') }} {{ user.email }}{{ t('. Подтверждение нужно для надёжной доставки уведомлений.') }}</p></div><button type="button" class="quiet-action" @click="resendVerificationEmail">{{ t('Отправить ещё раз') }}</button></div>
              <form class="profile-form" @submit.prevent="saveProfile"><label class="field-label">{{ t('Имя') }}<input v-model="profileForm.first_name" autocomplete="given-name" /></label><label class="field-label">{{ t('Фамилия') }}<input v-model="profileForm.last_name" autocomplete="family-name" /></label><label class="field-label full-field">{{ t('Электронная почта') }}<input v-model="profileForm.email" type="email" required autocomplete="email" /></label><label class="field-label full-field">Telegram chat ID<input v-model.trim="profileForm.telegram_chat_id" maxlength="64" autocomplete="off" :placeholder="t('Например, 123456789')" /><small>{{ t('Необязательно. На этот чат будут дублироваться уведомления о новых записях, если настроен Telegram-бот студии.') }}</small></label><button class="primary-button compact-button">{{ t('Сохранить профиль') }}</button></form>
              <section class="landing-editor">
                <div class="section-head"><div><h3>{{ t('Оформление сайта') }}</h3><p class="panel-hint">{{ t('Текст на главной странице и контакты, которые видят клиенты до входа.') }}</p></div></div>
                <form class="profile-form landing-form" @submit.prevent="saveLanding">
                  <label class="field-label">{{ t('Название студии') }}<input v-model="landingForm.name" maxlength="120" /></label>
                  <label class="field-label">{{ t('Адрес') }}<input v-model="landingForm.address" maxlength="255" /></label>
                  <label class="field-label">{{ t('Телефон') }}<input v-model="landingForm.phone" maxlength="64" autocomplete="tel" /></label>
                  <label class="field-label">{{ t('Электронная почта') }}<input v-model="landingForm.email" type="email" maxlength="254" autocomplete="email" /></label>
                  <label class="field-label">{{ t('Часы работы') }}<input v-model="landingForm.working_hours" maxlength="255" /></label>
                  <label class="field-label">{{ t('Instagram (ссылка)') }}<input v-model="landingForm.instagram" maxlength="255" /></label>
                  <label class="field-label">{{ t('Telegram (ссылка)') }}<input v-model="landingForm.telegram" maxlength="255" /></label>
                  <label class="field-label">{{ t('Ссылка на карту') }}<input v-model="landingForm.map_url" maxlength="500" /></label>
                  <label class="field-label">{{ t('Заголовок hero') }}<input v-model="landingForm.hero_title" maxlength="160" /></label>
                  <label class="field-label">{{ t('Подзаголовок hero') }}<textarea v-model="landingForm.hero_subtitle" rows="3" maxlength="2000"></textarea></label>
                  <label class="field-label">{{ t('Заголовок раздела услуг') }}<input v-model="landingForm.services_title" maxlength="160" /></label>
                  <label class="field-label">{{ t('Текст, если услуг пока нет') }}<input v-model="landingForm.services_empty_text" maxlength="255" /></label>
                  <label class="field-label">{{ t('Заголовок раздела работ') }}<input v-model="landingForm.works_title" maxlength="160" /></label>
                  <label class="field-label">{{ t('Подзаголовок раздела работ') }}<input v-model="landingForm.works_lead" maxlength="300" /></label>
                  <label class="field-label full-field">{{ t('Дисклеймер об оплате') }}<textarea v-model="landingForm.payment_note" rows="3" maxlength="2000"></textarea></label>
                  <p class="panel-hint full-field">{{ t('Пустое поле — используется стандартный текст на языке интерфейса.') }}</p>
                  <div class="full-field"><button class="primary-button compact-button" :disabled="landingBusy">{{ landingBusy ? t('Сохраняем…') : t('Сохранить оформление') }}</button></div>
                </form>
              </section>
              <section class="password-section"><div class="section-head"><div><h3>{{ t('Смена пароля') }}</h3></div></div><form class="password-form" @submit.prevent="submitPasswordChange"><label class="field-label">{{ t('Текущий пароль') }}<input v-model="passwordForm.old_password" type="password" autocomplete="current-password" required /></label><label class="field-label">{{ t('Новый пароль') }}<input v-model="passwordForm.new_password" type="password" autocomplete="new-password" required minlength="8" /></label><label class="field-label">{{ t('Повторите новый пароль') }}<input v-model="passwordForm.confirm_password" type="password" autocomplete="new-password" required minlength="8" /></label><button class="primary-button compact-button" :disabled="passwordBusy">{{ passwordBusy ? t('Сохраняем…') : t('Изменить пароль') }}</button></form><p v-if="passwordError" class="form-error">{{ passwordError }}</p><p v-if="passwordSuccess" class="form-success">{{ passwordSuccess }}</p></section>
            </section>
          </div>
        </div>
      </article>

      <article v-else class="board client-board">
        <aside class="sidebar client-sidebar">
          <a class="brand-lockup" href="#top" @click.prevent="goToClientSection(clientNav[0].label)"><span class="lotus-mark">❋</span><span>zakolyuka</span><small>{{ t('косметология') }}</small></a>
          <div class="side-label">{{ t('Личный кабинет') }}</div>
          <nav :aria-label="t('Кабинет клиента')">
            <button v-for="item in clientNav" :key="item.label" class="nav-item" :class="{ active: clientActive === item.label }" @click="goToClientSection(item.label)">
              <component :is="item.icon" :size="17" :stroke-width="1.7" /><span>{{ t(item.label) }}</span><span v-if="item.label === 'Мои записи' && appointment" class="nav-count">1</span>
            </button>
          </nav>
          <div class="sidebar-note"><div class="note-mark">✳</div><strong>{{ t('Время для себя') }}</strong><p>{{ t('Маленький ритуал заботы — большое чувство спокойствия.') }}</p><button @click="openBooking()">{{ t('Выбрать процедуру') }} <ArrowRight :size="14" /></button></div>
          <div class="sidebar-bottom"><LanguageSwitcher class="sidebar-locale" /><button class="nav-item" @click="logout"><LogOut :size="17" /><span>{{ t('Выйти') }}</span></button></div>
        </aside>

        <div class="board-main client-main">
                    <div class="board-content client-content">
            <div v-if="previewingClient" class="preview-banner" role="status">
              <div><strong>{{ t('Просмотр глазами клиента') }}</strong><span>{{ t('Так выглядит личный кабинет клиента. Вы по-прежнему в аккаунте косметолога.') }}</span></div>
              <button class="primary-button compact-button" @click="exitClientPreview"><ArrowLeft :size="15" /> {{ t('Вернуться в кабинет') }}</button>
            </div>
            <div v-if="pageError" class="api-error">{{ pageError }} <button @click="loadDashboard">Retry</button></div>
            <section v-if="clientActive === clientNav[0].label" class="client-hero">
              <div class="client-hero-copy">
                <h1>{{ t('Красота —') }}<br />{{ t('в вашем ритме') }}</h1>
                <p>{{ t('Мягкий уход, внимание к деталям') }}<br />{{ t('и время только для вас.') }}</p>
                <button class="primary-button" @click="openBooking()">{{ t('Записаться онлайн') }} <ArrowRight :size="16" /></button>
              </div>
              <img class="hero-image" :src="studioPhotos.hero" :alt="t('Студия косметологии Zakolyuka')" />
            </section>

            <section v-if="clientActive === clientNav[0].label" class="client-section next-visit">
              <div class="section-head"><div><h2>{{ t('Ближайшая запись') }}</h2></div><button class="text-link" @click="goToClientSection(clientNav[2].label)">{{ t('Все записи') }} <ArrowRight :size="15" /></button></div>
              <div v-if="appointment" class="appointment-card"><img :src="services.find(s => s.id === appointment.service)?.image || studioPhotos.facial" :alt="appointment.serviceName" /><div class="appointment-info"><div class="appointment-date"><CalendarDays :size="15" /> {{ appointment.dateLabel }} <span>·</span> {{ appointment.timeLabel }}</div><strong>{{ appointment.serviceName }}</strong><small>Zakolyuka <span>·</span> {{ services.find(s => s.id === appointment.service)?.duration || "" }}</small></div><span class="status-pill" :class="{ waiting: appointment.status === 'pending' }">{{ appointment.statusLabel }}</span><button class="more-button" aria-label="Cancel appointment" @click="cancelBooking(appointment.id)"><X :size="15" /></button></div>
              <div v-else class="empty-appointment"><span>{{ t('Пока нет запланированных визитов') }}</span><button class="text-link" @click="bookingOpen = true">{{ t('Выбрать время') }} <ArrowRight :size="15" /></button></div>
            </section>

            <section v-if="clientActive === clientNav[0].label || clientActive === clientNav[1].label" class="client-section services-section">
              <div class="section-head"><div><h2>{{ t('Наши услуги') }}</h2></div><button v-if="clientActive === clientNav[0].label" class="text-link" @click="goToClientSection(clientNav[1].label)">{{ t('Все услуги') }} <ArrowRight :size="15" /></button></div>
              <div class="service-grid">
                <button v-for="service in services" :key="service.id" class="service-card" @click="openBooking(service)">
                  <img :src="service.image" :alt="service.title" /><span class="service-arrow"><ArrowRight :size="15" /></span><strong>{{ service.title }}</strong><small>{{ formatServicePrice(service) }} <span>· {{ service.duration }}</span></small><small class="price-note">{{ service.priceNote }}</small>
                </button>
              </div>
            </section>

            <section v-if="clientActive === clientNav[2].label" class="surface management-panel">
              <div class="section-head"><div><h2>{{ t('Мои записи') }}</h2></div><button class="text-link" @click="loadDashboard">{{ t('Обновить') }} <ArrowRight :size="15" /></button></div>
              <div v-if="!clientBookings.length" class="empty-appointment">{{ t('Записей пока нет') }} <button class="text-link" @click="openBooking()">{{ t('Выбрать процедуру') }} <ArrowRight :size="15" /></button></div>
              <div v-for="booking in clientBookings" :key="booking.id" class="management-row"><div><strong>{{ booking.serviceName }}</strong><small>{{ booking.dateLabel }}, {{ booking.timeLabel }} · {{ formatBookingPrice(booking) }}<template v-if="Number(booking.certificate_amount || 0) > 0"> {{ t('· сертификат −') }}{{ Number(booking.certificate_amount).toLocaleString('ru-RU') }} {{ t('₴, к оплате') }} {{ Number(booking.amount_due ?? booking.total_price).toLocaleString('ru-RU') }} ₴</template></small><small v-if="booking.reschedule_requested" class="attention-note">{{ t('Запрос на перенос отправлен') }}</small></div><span class="status-pill" :class="{ waiting: booking.status === 'pending' }">{{ booking.statusLabel }}</span><button class="quiet-action" @click="openBookingDetails(booking)">{{ t('Подробнее') }}</button><button v-if="booking.status === 'confirmed' && !booking.client_confirmed" class="quiet-action" @click="clientConfirmVisit(booking.id)">{{ t('Подтвердить визит') }}</button><span v-else-if="booking.client_confirmed" class="client-visits">{{ t('Вы подтвердили') }}</span><button v-if="['pending','confirmed'].includes(booking.status) && !booking.reschedule_requested" class="quiet-action" @click="requestReschedule(booking.id)">{{ t('Нужен перенос') }}</button><button v-if="['pending','confirmed'].includes(booking.status)" class="quiet-action" @click="downloadCalendar(booking)">{{ t('В календарь') }}</button><button v-if="['pending','confirmed'].includes(booking.status)" class="quiet-action danger-action" @click="cancelBooking(booking.id)">{{ t('Отменить') }}</button></div>
            </section>

            <section v-if="clientActive === clientNav[4].label" class="surface management-panel">
              <div class="section-head"><div><h2>{{ t('Мои сертификаты') }}</h2></div><button class="primary-button compact-button" @click="openGiftCertificate">{{ t('Заказать') }}</button></div>
              <p class="panel-hint">{{ t('Покупка оформляется заявкой. После подтверждения оплаты косметолог выдаст код, он также придёт на email получателя. Применить сертификат можно к завершённому визиту.') }}</p>
              <div v-if="!certificateOrders.length" class="empty-appointment">{{ t('Заявок пока нет. Нажмите «Заказать», чтобы создать заявку.') }}</div>
              <article v-for="order in certificateOrders" :key="order.id" class="certificate-row"><div class="certificate-row-main"><strong>{{ Number(order.amount).toLocaleString('uk-UA') }} ₴ · {{ order.recipient_name }}</strong><small>{{ order.recipient_email }} · {{ new Date(order.created_at).toLocaleDateString(dateLocale) }}</small><small v-if="order.expires_at">{{ t('Действует до') }} {{ new Date(order.expires_at).toLocaleDateString(dateLocale) }}</small><small v-if="order.redeemed_at">{{ t('Использован') }} {{ new Date(order.redeemed_at).toLocaleDateString(dateLocale) }}</small><p v-if="order.message">{{ order.message }}</p></div><span class="status-pill" :class="{ waiting: order.status === 'requested' }">{{ order.status === 'redeemed' ? t('Использован') : order.status === 'issued' ? (order.is_expired ? t('Срок истёк') : t('Сертификат готов')) : t('Ожидает оплаты') }}</span><button v-if="order.code" class="quiet-action" @click="copyCertificateCode(order.code)">{{ order.code }} {{ t('· Копировать') }}</button></article>
            </section>

            <section v-if="clientActive === clientNav[6].label" class="surface management-panel works-panel">
              <header class="works-head">
                <div class="works-head-copy">
                  <h2>{{ t('Работы Анастасии') }}</h2>
                  <p class="works-lead">{{ t('Реальные результаты ухода. Откройте работу, чтобы рассмотреть фото или видео и прочитать описание.') }}</p>
                </div>
                <div class="works-count"><strong>{{ portfolioWorks.length }}</strong><span>{{ t('работ в галерее') }}</span></div>
              </header>
              <div v-if="!portfolioWorks.length" class="works-empty">
                <span class="works-empty-icon"><Images :size="24" /></span>
                <strong>{{ t('Работы скоро появятся') }}</strong>
                <p>{{ t('Косметолог ещё не добавил работы в галерею. Загляните сюда позже.') }}</p>
              </div>
              <div v-else class="portfolio-grid">
                <article v-for="work in portfolioWorks" :key="work.id" class="portfolio-card">
                  <button type="button" class="portfolio-photo" :class="{ 'is-video': work.media_type === 'video' }" :aria-label="t('Открыть работу: {arg1}', { arg1: work.title })" @click="openPortfolioWork(work)">
                    <video v-if="work.media_type === 'video'" :src="`${work.video}#t=0.1`" muted playsinline preload="metadata"></video>
                    <img v-else :src="work.image" :alt="work.title" />
                    <span v-if="work.media_type === 'video'" class="portfolio-video-badge">{{ t('Видео') }}</span>
                  </button>
                  <div class="portfolio-card-copy">
                    <h3>{{ work.title }}</h3>
                    <p v-if="work.caption">{{ work.caption }}</p>
                    <div class="portfolio-card-stats">
                      <span><Eye :size="14" /> {{ work.views_count }}</span>
                      <button type="button" class="portfolio-like" :class="{ liked: work.is_liked }" :aria-label="work.is_liked ? t('Убрать отметку нравится') : t('Отметить работу')" @click="togglePortfolioLike(work)">
                        <Heart :size="15" :fill="work.is_liked ? 'currentColor' : 'none'" /> {{ work.likes_count }}
                      </button>
                    </div>
                    <div class="portfolio-card-actions">
                      <button type="button" class="primary-button compact-button" @click="openPortfolioWork(work)">{{ t('Смотреть работу') }}</button>
                    </div>
                  </div>
                </article>
              </div>
            </section>

            <section v-if="clientActive === clientNav[5].label" class="surface management-panel profile-panel">
              <div class="section-head"><div><h2>{{ t('Профиль') }}</h2></div></div>
              <div v-if="user && !user.email_verified" class="verify-notice"><div><strong>{{ t('Подтвердите электронную почту') }}</strong><p>{{ t('Мы отправили ссылку на') }} {{ user.email }}{{ t('. Подтверждение нужно для надёжной доставки уведомлений и рекомендаций.') }}</p></div><button type="button" class="quiet-action" @click="resendVerificationEmail">{{ t('Отправить ещё раз') }}</button></div>
              <form class="profile-form" @submit.prevent="saveProfile"><label class="field-label">{{ t('Имя') }}<input v-model="profileForm.first_name" autocomplete="given-name" /></label><label class="field-label">{{ t('Фамилия') }}<input v-model="profileForm.last_name" autocomplete="family-name" /></label><label class="field-label full-field">{{ t('Электронная почта') }}<input v-model="profileForm.email" type="email" required autocomplete="email" /></label><label class="field-label">{{ t('Логин') }}<input :value="user.username" disabled /></label><label class="field-label full-field">Telegram chat ID<input v-model.trim="profileForm.telegram_chat_id" maxlength="64" autocomplete="off" :placeholder="t('Например, 123456789')" /><small>{{ t('Необязательно. На этот чат будут дублироваться уведомления о записях, если настроен Telegram-бот студии.') }}</small></label><label class="field-label full-field">{{ t('Важные особенности и пожелания') }}<textarea v-model="profileForm.care_notes" rows="4" maxlength="2000" :placeholder="t('Аллергии, беременность, чувствительная кожа, страх игл или вида крови')"></textarea><small>{{ t('Поле необязательно. Это увидит только косметолог.') }}</small></label><button class="primary-button compact-button">{{ t('Сохранить профиль') }}</button></form>
              <section class="password-section"><div class="section-head"><div><h3>{{ t('Смена пароля') }}</h3></div></div><form class="password-form" @submit.prevent="submitPasswordChange"><label class="field-label">{{ t('Текущий пароль') }}<input v-model="passwordForm.old_password" type="password" autocomplete="current-password" required /></label><label class="field-label">{{ t('Новый пароль') }}<input v-model="passwordForm.new_password" type="password" autocomplete="new-password" required minlength="8" /></label><label class="field-label">{{ t('Повторите новый пароль') }}<input v-model="passwordForm.confirm_password" type="password" autocomplete="new-password" required minlength="8" /></label><button class="primary-button compact-button" :disabled="passwordBusy">{{ passwordBusy ? t('Сохраняем…') : t('Изменить пароль') }}</button></form><p v-if="passwordError" class="form-error">{{ passwordError }}</p><p v-if="passwordSuccess" class="form-success">{{ passwordSuccess }}</p></section>
              <section class="password-section account-privacy-section">
                <div class="section-head"><div><h3>{{ t('Мои данные') }}</h3></div></div>
                <p class="account-privacy-copy">{{ t('Можно скачать копию данных профиля и записей в JSON или удалить аккаунт. При удалении активные записи отменяются, а личные данные обезличиваются.') }}</p>
                <div class="account-actions">
                  <button type="button" class="quiet-action" @click="exportAccountData">{{ t('Скачать мои данные') }}</button>
                  <button type="button" class="quiet-action danger-action" @click="openDeleteAccount">{{ t('Удалить аккаунт') }}</button>
                </div>
                <form v-if="deleteAccountOpen" class="password-form" @submit.prevent="confirmDeleteAccount">
                  <label class="field-label">{{ t('Подтвердите пароль, чтобы удалить аккаунт') }}<input v-model="deleteAccountPassword" type="password" autocomplete="current-password" required /></label>
                  <p v-if="deleteAccountError" class="form-error">{{ deleteAccountError }}</p>
                  <div class="account-actions">
                    <button type="submit" class="primary-button compact-button" :disabled="deleteAccountBusy">{{ deleteAccountBusy ? t('Удаляем…') : t('Удалить аккаунт') }}</button>
                    <button type="button" class="quiet-action" :disabled="deleteAccountBusy" @click="closeDeleteAccount">{{ t('Отмена') }}</button>
                  </div>
                </form>
              </section>
            </section>

            <div v-if="clientActive === clientNav[0].label || clientActive === clientNav[3].label" class="client-bottom-grid" :class="{ 'notifications-only': clientActive === clientNav[3].label }">
              <section class="surface notifications-card">
                <div class="section-head"><div><h2>{{ t('Уведомления') }} <span v-if="unread" class="unread-count">{{ unread }}</span></h2></div><button class="text-link" @click="markRead">{{ t('Прочитать') }} <Check :size="14" /></button></div>
                <div v-for="notification in notifications" :key="notification.id" class="notice-row" role="button" tabindex="0" @click="markNotificationRead(notification.id)"><span class="notice-icon" :class="notification.is_read ? 'tan' : 'green'"><Check v-if="notification.is_read" :size="16" /><Bell v-else :size="16" /></span><div><strong>{{ notification.message }}</strong><small>{{ formatNotificationDate(notification.created_at) }}</small></div><i v-if="!notification.is_read" class="unread-dot"></i></div>
                <div v-if="!notifications.length" class="notice-empty">{{ t('Нет уведомлений') }}</div>
              </section>
              <section v-if="clientActive === clientNav[0].label" class="gift-card">
                <div class="gift-card-copy">
                  <h2>{{ t('Подарите') }}<br />{{ t('заботу близким') }}</h2>
                  <p>{{ t('Небольшой повод') }}<br />{{ t('почувствовать себя лучше.') }}</p>
                  <button type="button" class="gift-button" @click="openGiftCertificate">{{ t('Узнать подробнее') }} <ArrowRight :size="14" /></button>
                </div>
                <img class="gift-image" :src="studioPhotos.care" :alt="t('Уход в студии Zakolyuka')" />
              </section>
            </div>
          </div>
        </div>
      </article>
    </section>

    <footer class="page-footer"><span>© 2025 Zakolyuka</span><span>{{ t('Забота о коже начинается с внимания') }}</span><a href="mailto:hello@zakolyuka.com">hello@zakolyuka.com</a><button class="logout-link" @click="logout">{{ t('Выйти') }}</button></footer>

    <Transition name="modal">
      <div v-if="portfolioPreview" class="modal-backdrop" @click.self="portfolioPreview = null">
        <section class="portfolio-preview" role="dialog" aria-modal="true" :aria-label="t('Просмотр работы')">
          <button type="button" class="modal-close" :aria-label="t('Закрыть просмотр')" @click="portfolioPreview = null"><X :size="19" /></button>
          <div class="portfolio-preview-media" :class="{ 'is-video': portfolioPreview.media_type === 'video' }">
            <video v-if="portfolioPreview.media_type === 'video'" :src="portfolioPreview.video" controls autoplay playsinline></video>
            <img v-else :src="portfolioPreview.image" :alt="portfolioPreview.title" />
          </div>
          <div class="portfolio-preview-copy">
            <p class="portfolio-preview-type">{{ portfolioPreview.media_type === 'video' ? t('Видео работы') : t('Фото работы') }}</p>
            <h2>{{ portfolioPreview.title }}</h2>
            <p v-if="portfolioPreview.caption" class="portfolio-preview-caption">{{ portfolioPreview.caption }}</p>
            <div class="portfolio-preview-footer">
              <div class="portfolio-card-stats">
                <span><Eye :size="15" /> {{ portfolioPreview.views_count }} {{ t('просмотров') }}</span>
                <button type="button" class="portfolio-like" :class="{ liked: portfolioPreview.is_liked }" @click="togglePortfolioLike(portfolioPreview)">
                  <Heart :size="16" :fill="portfolioPreview.is_liked ? 'currentColor' : 'none'" /> {{ portfolioPreview.likes_count }}
                </button>
              </div>
              <button type="button" class="primary-button compact-button" @click="portfolioPreview = null">{{ t('Закрыть') }}</button>
            </div>
          </div>
        </section>
      </div>
    </Transition>
    <Transition name="toast"><div v-if="toast" class="toast-message"><Check :size="17" /> {{ toast }}</div></Transition>
    <Transition name="modal">
      <div v-if="bookingOpen" class="modal-backdrop" @click.self="bookingOpen = false">
        <section class="booking-modal" role="dialog" aria-modal="true" aria-labelledby="booking-title">
          <button class="modal-close" :aria-label="t('Закрыть')" @click="bookingOpen = false"><X :size="19" /></button>
          <h2 id="booking-title">{{ t('Время для себя') }}</h2><p class="modal-intro">{{ t('Выберите процедуру и удобное время визита.') }}</p>
          <label class="field-label" for="service-choice">{{ t('Процедура') }}</label>
          <select id="service-choice" v-model="selectedServiceId"><option v-for="service in services" :key="service.id" :value="service.id">{{ service.title }} · {{ formatServicePrice(service) }}</option></select>
          <div class="contact-fields"><label class="field-label">{{ t('Куда написать?') }}<select v-model="bookingContactMethod"><option value="telegram">Telegram</option><option value="instagram">Instagram</option></select></label><label class="field-label">{{ t('Ваш username') }}<input v-model="bookingContactValue" required maxlength="100" autocomplete="off" placeholder="@username" /></label></div><small class="modal-footnote">{{ t('Косметолог использует его только для уточнения записи.') }}</small>
          <label class="field-label care-input-label">{{ t('Важные особенности и пожелания') }}<textarea v-model="profileForm.care_notes" rows="3" maxlength="2000" :placeholder="t('Например: боюсь вида крови, беременность, аллергия на компоненты, чувствительная кожа')"></textarea><small>{{ t('Косметолог увидит эту информацию вместе с записью. Можно оставить пустым.') }}</small></label>
          <div class="modal-appointment-meta"><label><CalendarDays :size="16" /><input v-model="selectedDate" type="date" :min="todayDate" /></label><span><Clock3 :size="16" /> {{ selectedService?.duration || "?" }}</span></div>
          <p v-if="selectedService?.contraindications" class="contraindication-alert"><strong>{{ t('Перед записью:') }}</strong> {{ selectedService.contraindications }}</p>
          <span class="field-label">{{ t('Свободное время') }}</span><div v-if="availabilityLoading" class="availability-message">{{ t('Загружаем…') }}</div><div v-else-if="availableSlots.length" class="time-slots"><button v-for="slot in availableSlots" :key="slot" :class="{ chosen: selectedTime === slot }" @click="selectedTime = slot">{{ slot }}</button></div><div v-else class="availability-message">{{ t('На эту дату нет свободного времени.') }}</div><button v-if="!availabilityLoading && !availableSlots.length" class="quiet-action waitlist-button" :disabled="waitlistJoined" @click="joinWaitlist">{{ waitlistJoined ? t('Вы в листе ожидания') : t('Сообщить, если время освободится') }}</button>
          <div class="booking-total"><span>{{ t('Стоимость процедуры') }}</span><strong>{{ selectedService ? formatServicePrice(selectedService) : '—' }}</strong></div>
          <p v-if="selectedService?.priceNote" class="price-note modal-price-note">{{ selectedService.priceNote }}</p>
          <button class="primary-button modal-submit" :disabled="bookingBusy || availabilityLoading || !selectedTime || !bookingContactValue.trim()" @click="book">{{ bookingBusy ? t('Отправляем…') : t('Подтвердить запись') }} <ArrowRight :size="16" /></button>
          <small class="modal-footnote">{{ t('Оплата производится после процедуры в студии. Онлайн-оплата не требуется.') }}</small>
        </section>
      </div>
    </Transition>
    <Transition name="modal">
      <div v-if="selectedClient" class="modal-backdrop" @click.self="selectedClient = null">
        <section class="booking-modal details-modal" role="dialog" aria-modal="true" aria-labelledby="client-detail-title">
          <button class="modal-close" :aria-label="t('Закрыть')" @click="selectedClient = null"><X :size="19" /></button>
          <p class="modal-meta">{{ t('Визитов:') }} {{ selectedClient.visits }}</p><h2 id="client-detail-title">{{ selectedClient.name }}</h2>
          <div class="detail-grid"><span>{{ t('Эл. почта') }}</span><strong>{{ selectedClient.email || '—' }}</strong><span>{{ t('Контакт') }}</span><strong>{{ selectedClient.contact || '—' }}</strong><span>{{ t('Последний визит') }}</span><strong>{{ selectedClient.lastVisitLabel }}</strong></div>
          <section class="care-notes-box"><strong>{{ t('Особенности и пожелания') }}</strong><p>{{ selectedClient.careNotes || t('Клиент пока ничего не указал.') }}</p></section>
          <h3 class="subheading">{{ t('История визитов') }}</h3><div class="client-history"><div v-for="visit in selectedClient.history" :key="visit.id" class="client-history-row"><div><strong>{{ visit.serviceName }}</strong><small>{{ visit.dateLabel }} · {{ visit.start_time?.slice(0,5) }} · {{ formatBookingPrice(visit) }}</small></div><span class="status-pill" :class="{ waiting: visit.status === 'pending' }">{{ visit.status === 'completed' ? t('Завершена') : visit.status === 'cancelled' ? t('Отменена') : visit.status === 'confirmed' ? t('Подтверждена') : t('Ожидает') }}</span></div></div>
        </section>
      </div>
    </Transition>
    <Transition name="modal">
      <div v-if="serviceEditorOpen" class="modal-backdrop" @click.self="closeServiceEditor">
        <section class="booking-modal" role="dialog" aria-modal="true" aria-labelledby="service-editor-title">
          <button class="modal-close" :aria-label="t('Закрыть')" @click="closeServiceEditor"><X :size="19" /></button>
          <h2 id="service-editor-title">{{ serviceForm.id ? t('Изменить услугу') : t('Новая услуга') }}</h2>
          <form class="service-editor-form" @submit.prevent="saveService">
            <label class="field-label">{{ t('Название') }}<input v-model="serviceForm.name" maxlength="100" required /></label>
            <label class="field-label">{{ t('Описание') }}<textarea v-model="serviceForm.description" rows="3" required /></label>
            <label class="field-label">{{ t('Противопоказания') }}<textarea v-model="serviceForm.contraindications" rows="3" maxlength="3000" :placeholder="t('Например: активное воспаление, индивидуальная непереносимость')"></textarea><small>{{ t('Укажите важные ограничения для клиента.') }}</small></label>
            <label class="field-label">{{ t('Фото услуги') }}
              <span class="portfolio-file service-image-file"><Images :size="18" /><span>{{ serviceFile?.name || t('Выберите фото услуги') }}</span><input type="file" accept="image/jpeg,image/png,image/webp" @change="selectServiceFile" /></span>
              <small>{{ t('JPG, PNG или WebP, до 8 МБ. Если фото не выбрано, останется стандартная картинка.') }}</small>
            </label>
            <img v-if="serviceImagePreview" class="service-image-preview" :src="serviceImagePreview" :alt="serviceForm.name || t('Фото услуги')" />
            <div class="editor-grid">
              <label class="field-label">{{ t('Цена от, ₴') }}<input v-model.number="serviceForm.price_min" type="number" min="0" step="0.01" required /></label>
              <label class="field-label">{{ t('Цена до, ₴') }}<input v-model.number="serviceForm.price_max" type="number" min="0" step="0.01" required /></label>
              <label class="field-label">{{ t('Единица цены') }}<input v-model.trim="serviceForm.price_unit" maxlength="50" required :placeholder="t('за процедуру или за 1 мл')" /></label>
              <label class="field-label">{{ t('Материалы на процедуру, ₴') }}<input v-model.number="serviceForm.material_cost" type="number" min="0" step="0.01" required /><small>{{ t('Себестоимость материалов для одного визита.') }}</small></label>
              <label class="field-label">{{ t('Длительность, минут') }}<input v-model.number="serviceForm.duration_minutes" type="number" min="1" step="1" required /></label>
            </div>
            <p class="price-note modal-price-note">{{ PRICE_NOTE_FALLBACK }}</p>
            <button class="primary-button modal-submit"><Check :size="16" /> {{ t('Сохранить услугу') }}</button>
          </form>
        </section>
      </div>
    </Transition>
    <Transition name="modal">
      <div v-if="bookingDetail" class="modal-backdrop" @click.self="bookingDetail = null">
        <section class="booking-modal details-modal" role="dialog" aria-modal="true" aria-labelledby="booking-detail-title">
          <button class="modal-close" aria-label="Close" @click="bookingDetail = null"><X :size="19" /></button>
          <h2 id="booking-detail-title">{{ bookingDetail.clientName }}</h2>
          <div class="detail-grid"><span>{{ t('Услуга') }}</span><strong>{{ bookingDetail.serviceName }}</strong><span>{{ t('Дата и время') }}</span><strong>{{ bookingDetail.dateLabel }}, {{ bookingDetail.timeLabel }}</strong><span>{{ t('Статус') }}</span><strong>{{ bookingDetail.statusLabel }}</strong><span>{{ t('Эл. почта') }}</span><strong>{{ bookingDetail.client_email || '—' }}</strong><span>{{ t('Контакт') }}</span><strong>{{ bookingDetail.contact_method === 'instagram' ? 'Instagram' : 'Telegram' }} · {{ bookingDetail.contact_value || '—' }}</strong><span>{{ t('Стоимость') }}</span><strong><template v-if="Number(bookingDetail.price_max || 0) > Number(bookingDetail.total_price || 0)">{{ Number(bookingDetail.total_price || 0).toLocaleString('ru-RU') }}–{{ Number(bookingDetail.price_max).toLocaleString('ru-RU') }} ₴</template><template v-else>{{ Number(bookingDetail.total_price || 0).toLocaleString('ru-RU') }} ₴</template> · {{ bookingDetail.price_unit || bookingDetail.servicePriceUnit }}</strong><span>{{ t('Условия цены') }}</span><strong>{{ bookingDetail.servicePriceNote || PRICE_NOTE_FALLBACK }}</strong><template v-if="Number(bookingDetail.certificate_amount || 0) > 0"><span>{{ t('Сертификат') }}</span><strong>−{{ Number(bookingDetail.certificate_amount).toLocaleString('ru-RU') }} ₴</strong></template><span>{{ t('К оплате после процедуры') }}</span><strong>{{ Number(bookingDetail.amount_due ?? bookingDetail.total_price ?? 0).toLocaleString('ru-RU') }} ₴</strong></div>
          <section v-if="bookingDetail.serviceDescription" class="booking-info-box"><strong>{{ t('Описание процедуры') }}</strong><p>{{ bookingDetail.serviceDescription }}</p></section>
          <section v-if="bookingDetail.serviceContraindications" class="care-notes-box booking-info-box"><strong>{{ t('Противопоказания') }}</strong><p>{{ bookingDetail.serviceContraindications }}</p></section>
          <a v-if="contactUrl(bookingDetail)" class="primary-button contact-open" :href="contactUrl(bookingDetail)" target="_blank" rel="noopener noreferrer">{{ t('Открыть') }} {{ bookingDetail.contact_method === 'instagram' ? 'Instagram' : 'Telegram' }} <ArrowRight :size="15" /></a>
          <section v-if="bookingDetail.client_care_notes" class="care-notes-box"><strong>{{ t('Важные особенности и пожелания') }}</strong><p>{{ bookingDetail.client_care_notes }}</p></section>
          <section v-if="bookingDetail.reschedule_requested && showStaffControls" class="care-notes-box"><strong>{{ t('Запрос на перенос') }}</strong><p>{{ t('Клиент просит согласовать другое время. Свяжитесь с ним и отметьте запрос обработанным.') }}</p><button class="quiet-action" @click="resolveReschedule(bookingDetail.id)">{{ t('Запрос обработан') }}</button></section>
          <section v-if="bookingDetail.reschedule_requested && showStaffControls" class="reschedule-editor"><strong>{{ t('Согласовать новое время') }}</strong><label class="field-label">{{ t('Дата') }}<input v-model="rescheduleForm.date" type="date" :min="todayDate" required /></label><label class="field-label">{{ t('Начало') }}<input v-model="rescheduleForm.start_time" type="time" required /></label><button class="primary-button compact-button" :disabled="!rescheduleForm.date || !rescheduleForm.start_time" @click="saveRescheduledBooking">{{ t('Перенести и уведомить клиента') }}</button></section>
          <section v-if="showStaffControls && bookingDetail.status === 'completed'" class="financial-entry-box">
            <strong>{{ t('Финансы визита') }}</strong>
            <p>{{ t('Внесите, сколько получили за визит и сколько потратили на препараты и материалы. Прибыль рассчитается автоматически.') }}</p>
            <div class="financial-grid">
              <label class="field-label">{{ t('Получено, ₴') }}<input v-model.number="financialForm.amount_received" type="number" min="0" step="0.01" :placeholder="t('Например, 2500')" /></label>
              <label class="field-label">{{ t('Потрачено, ₴') }}<input v-model.number="financialForm.amount_spent" type="number" min="0" step="0.01" :placeholder="t('Например, 600')" /></label>
            </div>
            <div class="financial-summary"><span>{{ t('Прибыль по визиту') }}</span><strong>{{ Number(bookingProfitPreview || 0).toLocaleString('ru-RU') }} ₴</strong></div>
            <small v-if="Number(bookingDetail.material_cost || 0) > 0">{{ t('Материалы по карточке услуги:') }} {{ Number(bookingDetail.material_cost).toLocaleString('ru-RU') }} ₴.</small>
            <button class="primary-button compact-button" :disabled="financialsBusy" @click="saveBookingFinancials">{{ financialsBusy ? t('Сохраняем…') : t('Сохранить финансы визита') }}</button>
          </section>
          <section v-if="showStaffControls && bookingDetail.status === 'completed'" class="certificate-redeem-box">
            <template v-if="bookingDetail.certificate && Number(bookingDetail.certificate_amount || 0) > 0">
              <strong>{{ t('Сертификат применён') }}</strong>
              <p>{{ t('Скидка по сертификату:') }} {{ Number(bookingDetail.certificate_amount).toLocaleString('ru-RU') }} {{ t('₴. К оплате после процедуры:') }} {{ Number(bookingDetail.amount_due).toLocaleString('ru-RU') }} ₴.</p>
            </template>
            <template v-else>
              <strong>{{ t('Подарочный сертификат') }}</strong>
              <p>{{ t('Проверьте код сертификата после процедуры и примените его к этому визиту.') }}</p>
              <form class="redeem-form" @submit.prevent="redeemCertificate"><input v-model="redeemCode" maxlength="24" placeholder="ZAK-XXXXXXXXXX" autocomplete="off" required /><button class="primary-button compact-button" :disabled="redeemBusy || !redeemCode.trim()">{{ redeemBusy ? t('Применяем…') : t('Применить сертификат') }}</button></form>
            </template>
          </section>
          <section v-if="showStaffControls && bookingDetail.status === 'completed'" class="visit-followup-form"><label class="field-label">{{ t('Внутренняя заметка косметолога') }}<textarea v-model="bookingDetail.cosmetologist_notes" rows="3" maxlength="4000" :placeholder="t('Что делали, реакция кожи и наблюдения')"></textarea></label><label class="field-label">{{ t('Рекомендации после процедуры') }}<select v-model="selectedAftercareTemplate" @change="applyAftercareTemplate"><option value="">{{ t('Выберите готовый текст или введите свой') }}</option><option v-for="template in aftercareTemplates" :key="template.label" :value="template.label">{{ t(template.label) }}</option></select><textarea v-model="bookingDetail.aftercare_instructions" rows="3" maxlength="4000" :placeholder="t('Рекомендации будут видны клиенту после отправки')"></textarea></label><label class="field-label">{{ t('Рекомендуемая дата следующего визита') }}<input v-model="bookingDetail.next_visit_date" type="date" :min="todayDate" /></label><div class="followup-actions"><button class="quiet-action" :disabled="visitNotesBusy" @click="saveVisitNotes">{{ visitNotesBusy ? t('Сохраняем…') : t('Сохранить заметки') }}</button><button class="primary-button compact-button" :disabled="visitNotesBusy || !bookingDetail.aftercare_instructions?.trim()" @click="sendAftercare">{{ visitNotesBusy ? t('Отправляем…') : t('Отправить рекомендации клиенту') }}</button></div></section>
          <section v-if="!showStaffControls && bookingDetail.status === 'completed' && bookingDetail.aftercare_instructions" class="booking-info-box"><strong>{{ t('Рекомендации после процедуры') }}</strong><p>{{ bookingDetail.aftercare_instructions }}</p></section>
          <p v-if="!showStaffControls && bookingDetail.status === 'completed' && bookingDetail.next_visit_date" class="panel-hint">{{ t('Косметолог рекомендует повторный визит:') }} {{ bookingDetail.next_visit_date }}</p>
          <p v-if="!showStaffControls && bookingDetail.status === 'completed' && !bookingDetail.aftercare_instructions && !bookingDetail.next_visit_date" class="panel-hint">{{ t('Косметолог пока не добавил рекомендации.') }}</p>
        </section>
      </div>
    </Transition>
    <Transition name="modal">
      <div v-if="giftCertificateOpen" class="modal-backdrop" @click.self="giftCertificateOpen = false">
        <section class="booking-modal" role="dialog" aria-modal="true" aria-labelledby="gift-certificate-title">
          <button class="modal-close" aria-label="Close" @click="giftCertificateOpen = false"><X :size="19" /></button>
          <h2 id="gift-certificate-title">{{ t('Подарочный сертификат') }}</h2><p class="modal-intro">{{ t('Выберите сумму и укажите, кому отправить подарок.') }}</p>
          <form class="gift-form" @submit.prevent="createGiftCertificate"><label class="field-label">{{ t('Сумма, грн') }}<input v-model.number="giftCertificateForm.amount" type="number" min="500" max="30000" step="100" required /></label><div class="amount-presets"><button v-for="amount in [1000, 1500, 2000, 3000, 5000]" :key="amount" type="button" :class="{ chosen: giftCertificateForm.amount === amount }" @click="giftCertificateForm.amount = amount">{{ amount.toLocaleString('uk-UA') }} ₴</button></div><label class="field-label">{{ t('Имя получателя') }}<input v-model.trim="giftCertificateForm.recipient_name" maxlength="120" required /></label><label class="field-label">{{ t('Email получателя') }}<input v-model.trim="giftCertificateForm.recipient_email" type="email" maxlength="254" required /></label><label class="field-label">{{ t('Пожелание') }}<textarea v-model="giftCertificateForm.message" rows="3" maxlength="500" :placeholder="t('Небольшое поздравление')"></textarea></label><p class="panel-hint">{{ t('Это заявка, не оплата. Мы свяжемся для подтверждения оплаты вне сайта, затем косметолог выдаст код — он также придёт на email получателя. Оплата визита и сертификата производится после процедуры.') }}</p><button class="primary-button modal-submit" :disabled="giftCertificateBusy">{{ giftCertificateBusy ? t('Отправляем...') : t('Оформить заявку') }} <ArrowRight :size="16" /></button></form>
        </section>
      </div>
    </Transition>
    <Transition name="modal">
      <div v-if="privacyPolicyOpen" class="modal-backdrop" @click.self="privacyPolicyOpen = false">
        <section class="booking-modal details-modal policy-modal" role="dialog" aria-modal="true" aria-labelledby="privacy-policy-title">
          <button class="modal-close" :aria-label="t('Закрыть')" @click="privacyPolicyOpen = false"><X :size="19" /></button>
          <h2 id="privacy-policy-title">{{ t('Политика конфиденциальности') }}</h2>
          <div class="policy-copy">
            <p>{{ t('Студия Zakolyuka обрабатывает персональные данные клиентов только для записи на процедуры, связи по визиту и ведения истории обслуживания.') }}</p>
            <p><strong>{{ t('Какие данные собираем:') }}</strong> {{ t('имя и фамилию, логин, электронную почту, контакт для связи (Telegram или Instagram), пожелания и особенности здоровья, которые вы добровольно указываете в анкете, а также историю визитов и подарочных сертификатов.') }}</p>
            <p><strong>{{ t('Кто видит данные:') }}</strong> {{ t('ваши контакты, особенности и историю визитов видит косметолог студии. Технические данные хранятся на сервере сервиса и не передаются третьим лицам, кроме случаев, предусмотренных законом.') }}</p>
            <p><strong>{{ t('Как храним:') }}</strong> {{ t('данные защищены авторизацией. Пароль хранится только в виде необратимого хеша, а токены сессии — в локальном хранилище вашего браузера. Вы можете выйти из аккаунта в любой момент.') }}</p>
            <p><strong>{{ t('Ваши права:') }}</strong> {{ t('вы можете изменить или удалить свои данные в профиле либо запросить удаление аккаунта, написав на') }} {{ studioInfo.email || 'hello@zakolyuka.com' }}{{ t('. После удаления данные, необходимые для учёта завершённых визитов, могут храниться в объёме, требуемом законом.') }}</p>
            <p><strong>{{ t('Согласие:') }}</strong> {{ t('отмечая согласие при регистрации, вы разрешаете обработку указанных данных для работы личного кабинета и записи к косметологу.') }}</p>
          </div>
          <button class="primary-button compact-button" @click="privacyPolicyOpen = false">{{ t('Понятно') }}</button>
        </section>
      </div>
    </Transition>
  </main>
</template>
