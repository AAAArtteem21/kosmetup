<script setup>
import { locale, setLocale, t } from './i18n'
</script>

<template>
  <div class="locale-switch" role="group" :aria-label="t('Язык интерфейса')" data-locale-switcher>
    <button
      type="button"
      class="locale-option"
      :class="{ active: locale === 'uk' }"
      :aria-pressed="locale === 'uk'"
      aria-label="Українська"
      title="Українська"
      data-locale="uk"
      @click="setLocale('uk')"
    >UK</button>
    <button
      type="button"
      class="locale-option"
      :class="{ active: locale === 'ru' }"
      :aria-pressed="locale === 'ru'"
      aria-label="Русский"
      title="Русский"
      data-locale="ru"
      @click="setLocale('ru')"
    >RU</button>
  </div>
</template>
