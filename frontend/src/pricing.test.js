import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('./api', () => ({
  apiRequest: vi.fn(),
  clearTokens: vi.fn(),
  hasSession: vi.fn(),
  signIn: vi.fn(),
  signUp: vi.fn(),
}))

import {
  PRICE_NOTE_FALLBACK,
  formatBookingPrice,
  formatPriceRange,
  formatServicePrice,
  mapService,
} from './useZakolyuka'
import { setLocale } from './i18n'

describe('service price presentation', () => {
  beforeEach(() => {
    setLocale('ru')
  })

  it('formats a single price and a range with the unit', () => {
    expect(formatPriceRange(700, 700)).toBe('700 ₴ · за процедуру')
    expect(formatPriceRange(500, 800, 'за 1 мл')).toBe('500–800 ₴ · за 1 мл')
    expect(formatPriceRange(500, 500, '')).toBe('500 ₴ · за процедуру')
  })

  it('maps API services with minimum, maximum, unit, and note', () => {
    const service = mapService({
      id: 7,
      name: 'Биоревитализация',
      description: 'Увлажнение кожи',
      contraindications: 'Беременность',
      duration_minutes: 45,
      price_min: '1200.00',
      price_max: '2400.00',
      price_unit: 'за 1 мл',
      price_note: 'Стоимость зависит от препарата',
      material_cost: '350.00',
      is_active: true,
      image: '/media/service.jpg',
    }, 0)

    expect(service).toMatchObject({
      id: 7,
      title: 'Биоревитализация',
      duration: '45 мин',
      durationMinutes: 45,
      price: 1200,
      priceMin: 1200,
      priceMax: 2400,
      priceUnit: 'за 1 мл',
      priceNote: 'Стоимость зависит от препарата',
      materialCost: 350,
      isActive: true,
      hasImage: true,
      image: '/media/service.jpg',
    })
    expect(formatServicePrice(service)).toBe('1\u00a0200–2\u00a0400 ₴ · за 1 мл')
  })

  it('falls back to a single price and default unit for older payloads', () => {
    const service = mapService({
      id: 8,
      name: 'Уход',
      description: '',
      duration_minutes: 30,
      price: 600,
      is_active: false,
    }, 1)

    expect(service.priceMin).toBe(600)
    expect(service.priceMax).toBe(600)
    expect(service.priceUnit).toBe('за процедуру')
    expect(service.priceNote).toBe(PRICE_NOTE_FALLBACK)
    expect(service.materialCost).toBe(0)
    expect(service.isActive).toBe(false)
    expect(service.hasImage).toBe(false)
    expect(service.image).toBeTruthy()
  })

  it('formats booking snapshots with range and unit', () => {
    expect(formatBookingPrice({
      total_price: 1500,
      price_max: 2200,
      price_unit: 'за 1 мл',
    })).toBe('1\u00a0500–2\u00a0200 ₴ · за 1 мл')
    expect(formatBookingPrice({ total_price: 1500 })).toBe('1\u00a0500 ₴ · за процедуру')
  })
})
