import { describe, expect, it, vi } from 'vitest'
import { filterStaffBookings } from './useZakolyuka'

vi.mock('./api', () => ({
  apiRequest: vi.fn(),
  clearTokens: vi.fn(),
  hasSession: vi.fn(),
  signIn: vi.fn(),
  signUp: vi.fn(),
}))

const bookings = [
  {
    clientName: 'Мария Коваленко',
    client_email: 'maria@example.com',
    contact_value: '@maria',
    serviceName: 'Чистка лица',
    status: 'pending',
    reschedule_requested: false,
  },
  {
    clientName: 'Анна Мельник',
    client_email: 'anna@example.com',
    contact_value: '@anna',
    serviceName: 'Пилинг',
    status: 'confirmed',
    reschedule_requested: true,
  },
]

describe('staff booking filters', () => {
  it('searches by client or service and combines search with the selected status', () => {
    expect(filterStaffBookings(bookings, 'МЕЛЬНИК', 'confirmed')).toEqual([bookings[1]])
    expect(filterStaffBookings(bookings, 'Пилинг', 'pending')).toEqual([])
  })

  it('filters reschedule requests independently of booking status', () => {
    expect(filterStaffBookings(bookings, '', 'reschedule')).toEqual([bookings[1]])
  })
})
