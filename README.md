# Zakolyuka

Zakolyuka — сайт и система управления записями для студии косметологии. Репозиторий разделён на Vue 3 интерфейс и Django REST API.

## Структура проекта

```text
backend/       Django, DRF, Celery и тесты
frontend/      Vue 3, Vite и интерфейс Zakolyuka
.github/       CI/CD workflow
compose.yaml   локальный стек приложения
```

Для клиента открывается личный кабинет по адресу `/`, для косметолога — отдельная панель по адресу `/staff`. Они не отображаются одновременно. Frontend использует JWT endpoints (access/refresh с ротацией и отзывом через blacklist при выходе) и API услуг, доступности, записей, статистики и уведомлений. Косметолог может учитывать себестоимость материалов для каждой услуги и общие расходы; чистая прибыль считается по завершённым визитам с учётом обоих видов затрат. В панели расписания можно выгрузить записи за выбранный период в CSV. После визита косметолог может сохранить внутренние заметки, отметить дату следующего визита и отправить клиенту рекомендации по электронной почте из готового шаблона или своего текста. Напоминания о подтверждённых записях отправляются за сутки; перенос и освобождение времени также уведомляют клиента и лист ожидания. Косметолог получает уведомление о каждой новой записи (email и, при настроенном боте, Telegram).

На публичной странице `/` до входа показываются контакты студии, активные услуги и портфолио; регистрация требует согласия на обработку персональных данных, после неё отправляется письмо для подтверждения email. Доступны восстановление и смена пароля, а также выход с отзывом refresh-токена. Изображения услуг и фото/видео работ портфолио загружаются из кабинета косметолога: JPG, PNG и WebP до 8 МБ или MP4, WebM и MOV до 100 МБ, содержимое файлов проверяется на сервере. Счётчик просмотров работ обновляется атомарно и синхронизируется в галерее. Подарочный сертификат оформляется заявкой, косметолог выдаёт код после подтверждения оплаты вне сайта; код приходит получателю на email, действует 365 дней и применяется к завершённому визиту. Онлайн-оплата не подключена: визит и сертификат оплачиваются после процедуры или при подтверждении у косметолога.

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

API доступно на `/api/`; проверка доступности backend — `GET /api/health/` (возвращает `{"status":"ok"}`); OpenAPI схема — `/api/schema/`, Swagger UI — `/api/docs/`, ReDoc — `/api/redoc/`; Django admin — `/admin/`.

Django admin содержит списки клиентов, записей, услуг, расписания, портфолио, расходов, листа ожидания, сертификатов и уведомлений. Для ежедневного управления записями и расписанием также доступен кабинет косметолога `/staff`.

### Переменные окружения

Основные параметры задаются в корневом `.env` (пример — `.env.example`). `FRONTEND_URL` используется в ссылках подтверждения email и сброса пароля, поэтому в production укажите публичный адрес frontend. Контакты студии для публичной страницы настраиваются через `STUDIO_*`; `TELEGRAM_BOT_TOKEN` включает дублирование уведомлений в Telegram для клиентов с заполненным `telegram_chat_id`. Правила отмены и сертификатов задают `CANCELLATION_HOURS_BEFORE` и `GIFT_CERTIFICATE_VALID_DAYS`, сроки ссылок — `PASSWORD_RESET_TIMEOUT` и `EMAIL_VERIFICATION_MAX_AGE`, лимиты запросов — `THROTTLE_ANON`, `THROTTLE_USER`, `THROTTLE_AUTH`. Для S3-совместимого хранилища изображений задайте `AWS_STORAGE_BUCKET_NAME` и при необходимости `AWS_S3_REGION_NAME`, `AWS_S3_ENDPOINT_URL`, `AWS_DEFAULT_ACL`, `AWS_QUERYSTRING_AUTH`; иначе файлы хранятся в `MEDIA_ROOT`.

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

## Проверки и CI/CD

GitHub Actions проверяет конфигурацию Django, миграции и backend-тесты с PostgreSQL/Redis, требует не менее 85% покрытия backend-кода, проверяет frontend-зависимости через `npm audit`, запускает frontend-тесты и собирает Vue production bundle. После успешных проверок workflow собирает Docker-образ; push в `main` и теги `v*` публикуют его в GitHub Container Registry. Workflow не выполняет деплой на VPS.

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
