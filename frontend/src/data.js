// Replace these curated temporary image URLs with Zakolyuka's approved photos.
export const studioPhotos = {
  portrait: 'https://images.unsplash.com/photo-1570172619644-dfd03ed5d881?auto=format&fit=crop&w=1000&q=85',
  facial: 'https://images.unsplash.com/photo-1570172619644-dfd03ed5d881?auto=format&fit=crop&w=800&q=85',
  peel: 'https://images.unsplash.com/photo-1616394584738-fc6e612e71b9?auto=format&fit=crop&w=800&q=85',
  care: 'https://images.unsplash.com/photo-1601049541289-9b1b7bbbfe19?auto=format&fit=crop&w=800&q=85',
  massage: 'https://images.unsplash.com/photo-1512290923902-8a9f81dc236c?auto=format&fit=crop&w=800&q=85',
  hero: 'https://images.unsplash.com/photo-1570172619644-dfd03ed5d881?auto=format&fit=crop&w=1600&q=90',
}

export const aftercareTemplates = [
  {
    label: 'Универсальный уход',
    text: 'Сегодня бережно очищайте кожу и используйте привычный увлажняющий уход. В ближайшие дни избегайте интенсивного воздействия солнца и следуйте индивидуальным рекомендациям косметолога. Если появится необычная или сильная реакция, свяжитесь со специалистом.',
  },
  {
    label: 'После чистки лица',
    text: 'В течение суток не трогайте и не выдавливайте кожу, отложите скрабы и активные средства. Используйте мягкое очищение и увлажнение, а при выходе на улицу — солнцезащитное средство. Следуйте индивидуальным рекомендациям косметолога.',
  },
  {
    label: 'После пилинга',
    text: 'Бережно очищайте и увлажняйте кожу. Не используйте скрабы и активные средства, пока кожа восстанавливается, не сдирайте шелушения и защищайте кожу от солнца. Соблюдайте индивидуальные рекомендации косметолога.',
  },
]

export const services = [
  { id: 1, title: 'Чистка лица', duration: '60 мин', price: 2000, image: studioPhotos.facial },
  { id: 2, title: 'Пилинг', duration: '45 мин', price: 2500, image: studioPhotos.peel },
  { id: 3, title: 'Уходовая процедура', duration: '75 мин', price: 3000, image: studioPhotos.care },
  { id: 4, title: 'Массаж лица', duration: '40 мин', price: 1800, image: studioPhotos.massage },
]
