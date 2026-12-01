import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createApp, nextTick, ref } from 'vue'
import App from './App.vue'

vi.mock('./useZakolyuka', () => ({
  useZakolyuka: () => globalThis.__mockZakolyuka,
}))

describe('schedule export controls', () => {
  let app
  let container

  beforeEach(() => {
    globalThis.__mockZakolyuka = {
      isStaff: true,
      authReady: ref(true),
      canAccessDashboard: ref(true),
      user: ref({ role: 'cosmetologist', username: 'demo' }),
      staffActive: ref('Расписание'),
      unread: ref(0),
      bookingsRescheduleCount: ref(0),
      staffBookings: ref([]),
      userName: ref('Косметолог'),
      userInitial: ref('К'),
      pageError: ref(''),
      scheduleExportRange: ref({ from: '2026-11-30', to: '2026-12-06' }),
      scheduleExportBusy: ref(false),
      exportSchedule: vi.fn(),
      schedules: ref([]),
      scheduleForm: ref({
        id: '',
        weekday: 0,
        start_time: '09:00',
        end_time: '17:00',
        is_active: true,
      }),
      exceptions: ref([]),
      exceptionForm: ref({
        date: '2026-12-01',
        is_day_off: true,
        start_time: '',
        end_time: '',
        reason: '',
      }),
      toast: ref(''),
      logout: vi.fn(),
    }
    container = document.createElement('div')
    document.body.append(container)
    app = createApp(App)
    app.mount(container)
  })

  afterEach(() => {
    app.unmount()
    container.remove()
  })

  it('calls the export handler when the enabled download button is clicked', async () => {
    container.querySelector('.schedule-export-card button').click()
    await nextTick()

    expect(globalThis.__mockZakolyuka.exportSchedule).toHaveBeenCalledOnce()
  })

  it('disables download when either date is missing', async () => {
    for (const range of [
      { from: '', to: '2026-12-06' },
      { from: '2026-11-30', to: '' },
    ]) {
      globalThis.__mockZakolyuka.scheduleExportRange.value = range
      await nextTick()
      expect(container.querySelector('.schedule-export-card button').disabled).toBe(true)
    }
  })
})
