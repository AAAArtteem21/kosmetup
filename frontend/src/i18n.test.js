import { beforeEach, describe, expect, it, vi } from 'vitest'

describe('interface localization', () => {
  beforeEach(() => {
    localStorage.clear()
    vi.resetModules()
  })

  it('defaults to Ukrainian and persists a language switch', async () => {
    const i18n = await import('./i18n')

    expect(i18n.DEFAULT_LOCALE).toBe('uk')
    expect(i18n.locale.value).toBe('uk')
    expect(i18n.t('Наши услуги')).toBe('Наші послуги')
    expect(document.documentElement.lang).toBe('uk')
    expect(document.title).toBe('Zakolyuka — студія косметології')

    i18n.setLocale('ru')

    expect(i18n.locale.value).toBe('ru')
    expect(i18n.t('Наши услуги')).toBe('Наши услуги')
    expect(localStorage.getItem(i18n.LOCALE_STORAGE_KEY)).toBe('ru')
    expect(document.documentElement.lang).toBe('ru')
    expect(document.title).toBe('Zakolyuka — студия косметологии')
  })

  it('reads a stored locale, ignores unsupported values, and toggles', async () => {
    localStorage.setItem('zakolyuka.locale', 'ru')
    vi.resetModules()

    const i18n = await import('./i18n')

    expect(i18n.locale.value).toBe('ru')
    expect(i18n.setLocale('de')).toBe('ru')
    expect(i18n.toggleLocale()).toBe('uk')
    expect(localStorage.getItem(i18n.LOCALE_STORAGE_KEY)).toBe('uk')
  })

  it('interpolates translated parameters', async () => {
    const { t } = await import('./i18n')
    expect(t('Добрый день, {name}', { name: 'Анна' })).toBe('Добрий день, Анна')
    expect(t('Сертификат применён: {amount} ₴', { amount: '500' })).toBe('Сертифікат застосовано: 500 ₴')
  })
})
