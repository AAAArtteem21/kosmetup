# Zakolyuka

Zakolyuka — сайт и система управления записями для студии косметологии. Репозиторий разделён на Vue 3 интерфейс и Django REST API.

## Структура проекта

```text
backend/       Django, DRF, Celery и тесты
frontend/      Vue 3, Vite и интерфейс Zakolyuka
railway/       конфигурация сервисов Railway (API, worker, beat)
scripts/       резервное копирование и восстановление БД/медиа
.github/       CI/CD workflow
compose.yaml   локальный стек приложения
```

Для клиента открывается личный кабинет по адресу `/`, для косметолога — отдельная панель по адресу `/staff`. Они не отображаются одновременно. Frontend использует JWT endpoints (access/refresh с ротацией и отзывом через blacklist при выходе) и API услуг, доступности, записей, статистики и уведомлений. Косметолог может учитывать себестоимость материалов для каждой услуги и общие расходы; чистая прибыль считается по завершённым визитам с учётом обоих видов затрат. В панели расписания можно выгрузить записи за выбранный период в CSV. После визита косметолог может сохранить внутренние заметки, отметить дату следующего визита и отправить клиенту рекомендации по электронной почте из готового шаблона или своего текста. Напоминания о подтверждённых записях отправляются за сутки; перенос и освобождение времени также уведомляют клиента и лист ожидания. Косметолог получает уведомление о каждой новой записи (email и, при настроенном боте, Telegram).

На публичной странице `/` до входа показываются контакты студии, активные услуги и портфолио; регистрация требует согласия на обработку персональных данных, после неё отправляется письмо для подтверждения email. Интерфейс переключается между украинским (по умолчанию) и русским языками, выбор сохраняется в браузере. Косметолог может редактировать оформление публичной страницы в разделе «Профиль»: название студии, контакты, часы работы, ссылки на Instagram/Telegram/карту, заголовок и подзаголовок hero, заголовок и пустое состояние услуг, заголовок и подзаголовок работ, а также дисклеймер об оплате. Публичное чтение — `GET /api/studio/`, сохранение — `PATCH /api/studio/` только для косметолога; пустые поля оформления заменяются локализованными значениями по умолчанию. Доступны восстановление и смена пароля, а также выход с отзывом refresh-токена. Изображения услуг и фото/видео работ портфолио загружаются из кабинета косметолога: JPG, PNG и WebP до 8 МБ или MP4, WebM и MOV до 100 МБ, содержимое файлов проверяется на сервере. Счётчик просмотров работ обновляется атомарно и синхронизируется в галерее. Подарочный сертификат оформляется заявкой, косметолог выдаёт код после подтверждения оплаты вне сайта; код приходит получателю на email, действует 365 дней и применяется к завершённому визиту. Онлайн-оплата не подключена: визит и сертификат оплачиваются после процедуры или при подтверждении у косметолога.

## Локальный запуск

### Frontend

```bash
cd frontend
npm ci
npm run dev
```

Vite откроет клиентский кабинет по адресу `http://localhost:5173`, кабинет косметолога — `http://localhost:5173/staff`. Запросы `/api` и `/admin` проксируются на локальный Django сервер `http://localhost:8000`.

Клиент может зарегистрироваться через форму сайта, подтвердив согласие на обработку персональных данных и приняв политику конфиденциальности; на указанный email приходит ссылка для подтверждения. Создайте одну учётную запись косметолога через Django admin, затем выберите её и примените действие «Grant cosmetologist role». Назначать эту роль может только superuser; система не позволит назначить её второй учётной записи. Все клиенты видят общий список работ, опубликованных косметологом.

### Backend

Создайте корневой `.env` по образцу `.env.example`, затем установите backend зависимости и запустите сервер из каталога `backend`:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r backend/requirements.txt
cd backend
python manage.py migrate
python manage.py runserver
```

Для локальной разработки укажите `DB_ENGINE=django.db.backends.sqlite3` и `DB_NAME=db.sqlite3` в корневом `.env`, либо запустите PostgreSQL и Redis через Compose. Django загружает настройки из корневого `.env`.

API доступно на `/api/`; проверка доступности backend — `GET /api/health/` (проверяет подключение к БД и возвращает `{"status":"ok"}` или `503`); OpenAPI схема — `/api/schema/`, Swagger UI — `/api/docs/`, ReDoc — `/api/redoc/`. В production документация API закрыта авторизацией, пока явно не включён `PUBLIC_API_DOCS=True`. Django admin — `/admin/` (путь можно изменить через `ADMIN_URL`).

Django admin содержит списки клиентов, записей, услуг, расписания, портфолио, расходов, листа ожидания, сертификатов и уведомлений. Для ежедневного управления записями и расписанием также доступен кабинет косметолога `/staff`.

### Переменные окружения

Основные параметры задаются в корневом `.env` (пример — `.env.example`). `FRONTEND_URL` используется в ссылках подтверждения email и сброса пароля, поэтому в production укажите публичный адрес frontend. Контакты студии для публичной страницы (`STUDIO_*`) задают начальные значения, пока косметолог не сохранил оформление в профиле; после первого сохранения контакты и тексты хранятся в БД и редактируются через `GET/PATCH /api/studio/`. `TELEGRAM_BOT_TOKEN` включает дублирование уведомлений в Telegram для клиентов с заполненным `telegram_chat_id`. Правила отмены и сертификатов задают `CANCELLATION_HOURS_BEFORE` и `GIFT_CERTIFICATE_VALID_DAYS`, сроки ссылок — `PASSWORD_RESET_TIMEOUT` и `EMAIL_VERIFICATION_MAX_AGE`, лимиты запросов — `THROTTLE_ANON`, `THROTTLE_USER`, `THROTTLE_AUTH`. Для S3-совместимого хранилища изображений задайте `AWS_STORAGE_BUCKET_NAME` и при необходимости `AWS_S3_REGION_NAME`, `AWS_S3_ENDPOINT_URL` (или `AWS_ENDPOINT_URL`), `AWS_S3_CUSTOM_DOMAIN`, `AWS_DEFAULT_ACL`, `AWS_QUERYSTRING_AUTH`; иначе файлы хранятся в `MEDIA_ROOT`. Для Railway также поддерживаются `RAILWAY_PUBLIC_DOMAIN` (автоматически добавляется в `ALLOWED_HOSTS`), `REDIS_URL`, `TRUST_PROXY_SSL_HEADER`, `SECURE_HSTS_SECONDS` и `SENTRY_DSN`.

## Docker Compose

Compose запускает frontend через Nginx, Django API, PostgreSQL, Redis, Celery worker и Celery Beat. Перед запуском скопируйте `.env.example` в `.env` и задайте надёжные секреты.

```bash
docker compose up --build -d
```

Откройте клиентский кабинет на `http://localhost:8080`, панель косметолога — на `http://localhost:8080/staff`. API доступно по `/api/`, админка — по `/admin/`. Отдельно backend проброшен на `http://localhost:8000`. Создать администратора можно так:

```bash
docker compose exec web python manage.py createsuperuser
```

Остановить сервисы, сохранив данные PostgreSQL: `docker compose down`. Логи: `docker compose logs -f frontend web worker beat`.

## Деплой в Railway

Проект рассчитан на Railway: backend, Celery worker и Celery beat запускаются как отдельные сервисы из одного Docker-образа, frontend — как Railway Website (статика на CDN), PostgreSQL и Redis — как managed-сервисы Railway.

### Сервисы

Создайте проект из GitHub-репозитория и добавьте сервисы:

| Сервис | Как создать | Railway Config File | Примечание |
|---|---|---|---|
| `api` | GitHub repo, Dockerfile | `/railway/api.json` | публичный домен, pre-deploy `migrate` |
| `worker` | GitHub repo, Dockerfile | `/railway/worker.json` | без публичного домена |
| `beat` | GitHub repo, Dockerfile | `/railway/beat.json` | ровно 1 реплика, без публичного домена |
| `frontend` | Railway Website | не требуется | Root Directory: `frontend`, build: `npm ci && npm run build`, output: `dist` |
| `Postgres` | Railway PostgreSQL | — | переменная `DATABASE_URL` |
| `Redis` | Railway Redis | — | переменная `REDIS_URL` |

Для backend-сервисов не задавайте Root Directory: Dockerfile `backend/Dockerfile` собирается из корня репозитория и копирует `backend/`. Файл конфигурации указывается в настройках сервиса как абсолютный путь от корня репозитория, потому что в монорепозитории Railway не применяет Root Directory к пути config-файла. В `api` укажите Target Port `8000` (или задайте `PORT=8000`).

Для `frontend` Railway Website автоматически делает SPA-fallback; дополнительно в `frontend/dist` попадают `_redirects` (маршруты `/staff` и `/reset-password` при перезагрузке) и `_headers` (CSP и защитные заголовки).

### Переменные окружения

Общие переменные для `api`, `worker` и `beat` (значения Railway-ссылок подставьте через UI Variables):

```env
SECRET_KEY=<сгенерируйте длинный случайный секрет>
DEBUG=false
SECURE_SSL_REDIRECT=true
SECURE_HSTS_SECONDS=31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS=true
TRUST_PROXY_SSL_HEADER=true
DATABASE_URL=${{Postgres.DATABASE_URL}}
REDIS_URL=${{Redis.REDIS_URL}}
FRONTEND_HOST=<домен frontend без https://>
FRONTEND_URL=https://<домен frontend>
PUBLIC_API_DOCS=false
ADMIN_URL=<нестандартный путь админки, необязательно>
SERVE_MEDIA_FILES=false
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=<smtp host>
EMAIL_PORT=587
EMAIL_HOST_USER=<smtp user>
EMAIL_HOST_PASSWORD=<smtp password>
EMAIL_USE_TLS=true
EMAIL_USE_SSL=false
DEFAULT_FROM_EMAIL=<адрес отправителя>
SENTRY_DSN=<DSN проекта Sentry, необязательно>
```

`RAILWAY_PUBLIC_DOMAIN` добавляется в `ALLOWED_HOSTS` автоматически, а `FRONTEND_HOST` — в `CORS_ALLOWED_ORIGINS` и `CSRF_TRUSTED_ORIGINS`. Для frontend при сборке задайте `VITE_API_HOST=<домен api без https://>`.

Контейнеры Railway эфемерны, поэтому медиафайлы лучше хранить в S3-совместимом bucket (Railway Bucket, Cloudflare R2, AWS S3): задайте `AWS_STORAGE_BUCKET_NAME`, `AWS_S3_REGION_NAME`, `AWS_S3_ENDPOINT_URL`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_DEFAULT_ACL=public-read`, `AWS_QUERYSTRING_AUTH=False` и оставьте `SERVE_MEDIA_FILES=false`. Если нужен локальный volume, подключите его к `api` в `/app/media` и включите `SERVE_MEDIA_FILES=true`, но для видео до 100 МБ это менее надёжно. При своём домене API не забудьте добавить его в `connect-src` в `frontend/public/_headers`.

### Резервное копирование

Скрипты лежат в `scripts/`:

```bash
# Дамп PostgreSQL (custom format), медиа при наличии MEDIA_ROOT и загрузка в S3
DATABASE_URL="postgresql://..." BACKUP_S3_BUCKET="zakolyuka-backups" \
  BACKUP_S3_PREFIX="production" MEDIA_ROOT="/app/media" ./scripts/backup.sh

# Восстановление с обязательным подтверждением
DATABASE_URL="postgresql://..." ./scripts/restore.sh --confirm backups/zakolyuka-db-20260101T020000Z.dump
```

Для запуска нужны `pg_dump`/`pg_restore` (клиент PostgreSQL 17) и `aws` CLI при загрузке в S3. Ниже описано, как включить автоматический еженедельный дамп в Railway; для локального `MEDIA_ROOT` архив медиа восстанавливается командой `tar -C "$(dirname "$MEDIA_ROOT")" -xzf backups/zakolyuka-media-*.tar.gz`.

#### Еженедельный бэкап на Railway

Отдельный сервис создавать не нужно: бэкап выполняет задача Celery `apps.users.tasks.create_database_backup` в уже существующем сервисе `worker`, а расписание задаёт существующий `beat` (`backend/config/settings.py`). Запуск — **каждый понедельник в 03:00 по Киеву** (`Europe/Kyiv`). В образ backend уже включён `pg_dump` 17.

Выберите способ хранения:

**Вариант 1 — S3/R2 (рекомендуется, копия вне Railway):**

Добавьте в Variables сервиса `worker` (и при желании `api`/`beat`):

```env
BACKUP_S3_BUCKET=<приватный bucket для бэкапов>
BACKUP_S3_PREFIX=production
BACKUP_S3_ENDPOINT_URL=<endpoint для R2/другого S3; для AWS можно не задавать>
BACKUP_S3_REGION_NAME=auto
AWS_ACCESS_KEY_ID=<ключ>
AWS_SECRET_ACCESS_KEY=<секрет>
```

Если медиа уже хранится в S3/R2, ключи и endpoint можно не дублировать: задача использует `AWS_ACCESS_KEY_ID`/`AWS_SECRET_ACCESS_KEY` из окружения и fallback на `AWS_S3_ENDPOINT_URL`/`AWS_S3_REGION_NAME`. Для бэкапов всё равно укажите отдельный **приватный** bucket или префикс с закрытым доступом.

**Вариант 2 — volume на сервисе `worker`:**

Добавьте volume к сервису `worker`, смонтируйте его в `/app/backups` и задайте:

```env
BACKUP_DIR=/app/backups
BACKUP_RETENTION_DAYS=56
RAILWAY_RUN_UID=0
```

`RAILWAY_RUN_UID=0` нужен потому, что образ backend запускается от пользователя `app`, а Railway монтирует volume с правами root — без этой переменной запись дампа завершится ошибкой `Permission denied`.

Тогда в volume хранятся последние 56 дней дампов (около 8 недельных копий), старые удаляются автоматически.

Проверить вручную можно в Railway Shell сервиса `worker`:

```bash
python manage.py backup_database
```

Или локально из `backend/` с настроенными переменными. При настроенном S3 локальная копия после загрузки удаляется; чтобы оставить её в `BACKUP_DIR`, задайте `BACKUP_KEEP_LOCAL=true`. Для S3 настройте lifecycle/versioning и срок хранения 30–90 дней. Бэкапы содержат персональные данные — используйте приватный bucket с шифрованием, а не публичный bucket для медиа.

## Проверки и CI/CD

GitHub Actions проверяет конфигурацию Django, валидность JSON-конфигов Railway, миграции и backend-тесты с PostgreSQL/Redis, требует не менее 85% покрытия backend-кода, проверяет backend-зависимости через `pip-audit`, frontend-зависимости через `npm audit`, запускает frontend-тесты и собирает Vue production bundle. После успешных проверок workflow собирает Docker-образ; push в `main` и теги `v*` публикуют его в GitHub Container Registry. Деплой выполняет Railway из подключённого GitHub-репозитория.

Backend-тесты и проверка покрытия локально запускаются из `backend/`:

```bash
python -m pip install -r requirements-test.txt
python -m coverage run manage.py test
python -m coverage report
```

Frontend-тесты и production-сборка запускаются из `frontend/`:

```bash
npm ci
npm test
npm run build
```

## Дизайн

Визуальная работа учитывает рекомендации [unslop от Damir Sokolovsky](https://github.com/heydamir/unslop), лицензия CC BY 4.0. Подход адаптирован для интерфейса Zakolyuka.

## Статус

Проект в разработке. Онлайн-оплата не подключена: визиты и подарочные сертификаты оплачиваются после процедуры или при подтверждении оплаты косметологом вне сайта.


## Local demo data

For a safe local setup, use a separate SQLite database instead of the configured production database. Copy `.env.demo.example` to `.env.demo` in the repository root, then from PowerShell run:

```powershell
$env:DJANGO_ENV_FILE = ".env.demo"
cd backend
python manage.py migrate
python manage.py seed_demo --confirm
python manage.py runserver
```

Run the Vue app in a second terminal with `cd frontend` and `npm run dev`. The client panel is at `http://localhost:5173`; the cosmetologist panel is at `http://localhost:5173/staff`. Demo accounts use the password `ZakolyukaDemo2026!`: `demo_client` and `demo_cosmetologist`. Other sample clients are `demo_client_2`, `demo_client_3`, and `demo_client_4`. Re-running `seed_demo` is safe; use `--reset-passwords` only when you want to reset those demo accounts. Демо-портфолио содержит 8 работ с фотографиями из Unsplash (Unsplash License); их можно заменить своими фото и видео в кабинете косметолога.
