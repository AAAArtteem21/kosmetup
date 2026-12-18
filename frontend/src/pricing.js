export const PRICE_NOTE_FALLBACK = 'Цена зависит от препарата — уточните у косметолога лично'

export function formatPriceRange(minValue, maxValue, unit = 'за процедуру') {
  const min = Number(minValue ?? 0)
  const max = Number(maxValue ?? min)
  const range = max > min
    ? `${min.toLocaleString('ru-RU')}–${max.toLocaleString('ru-RU')} ₴`
    : `${min.toLocaleString('ru-RU')} ₴`
  return `${range} · ${unit || 'за процедуру'}`
}

export function formatServicePrice(service) {
  return formatPriceRange(service?.priceMin ?? service?.price, service?.priceMax, service?.priceUnit)
}

export function formatBookingPrice(booking) {
  return formatPriceRange(booking?.total_price, booking?.price_max, booking?.price_unit)
}
