# TaskFlow — менеджер задач на Django

Учебный веб-проект: приложение для управления проектами и задачами с дедлайнами,
приоритетами, авторизацией и развёртыванием в Docker.

![Дашборд TaskFlow](presentation/screens/dashboard.jpg)

## Возможности

- **Аккаунты**: регистрация, вход/выход, смена пароля, профиль со статистикой.
- **Проекты**: создание, редактирование, удаление, архив, цветовая метка, прогресс.
- **Задачи**: CRUD, статусы (к выполнению / в работе / готово), 4 приоритета, дедлайн.
- **Бизнес-логика**:
  - автоматическая фиксация времени выполнения (`completed_at`);
  - определение просрочки (`is_overdue`) и остатка дней (`days_left`);
  - процент выполнения проекта;
  - сортировка по важности и дедлайну;
  - запрет дедлайна в прошлом для новых задач;
  - изоляция данных: пользователь видит только свои проекты и задачи.
- **Поиск и фильтры**: по тексту, статусу, приоритету, проекту и просрочке.
- **Дашборд**: активные задачи, просрочки, дедлайны на неделе, выполнено за 7 дней,
  общий прогресс и ближайшие задачи.
- **Обработка ошибок**: валидация форм, кастомные страницы 403 / 404 / 500.
- **Тесты**: 52 автотеста на модели, формы, представления и права доступа.

## Стек

| Слой | Технологии |
|---|---|
| Язык | Python 3.13 |
| Backend | Django 5.2 LTS |
| БД | PostgreSQL 16 (Docker), SQLite (локальная разработка) |
| Сервер | Gunicorn + WhiteNoise |
| Инфраструктура | Docker, Docker Compose |
| Конфигурация | python-dotenv, переменные окружения |
| Frontend | Django Templates, собственный CSS, минимум JS |
| Тесты | Django TestCase (`manage.py test`) |

## Быстрый запуск в Docker

Нужны Docker и Docker Compose.

```bash
cp .env.example .env
# сгенерируйте секрет и вставьте в DJANGO_SECRET_KEY:
python -c "import secrets; print(secrets.token_urlsafe(50))"
docker compose up --build
```

Приложение: <http://localhost:8000>

Контейнер `web` при старте сам применяет миграции. PostgreSQL поднимается в
отдельном контейнере с healthcheck и volume `pgdata`.

Демо-данные (необязательно):

```bash
docker compose exec web python manage.py seed_demo
# или свой аккаунт администратора:
docker compose exec web python manage.py createsuperuser
```

Демо-доступ: `demo` / `demo12345` (пароль задаётся переменной `DEMO_PASSWORD`).

Остановить: `docker compose down`. Удалить данные БД: `docker compose down -v`.

## Локальный запуск без Docker

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate
pip install -r requirements.txt

python manage.py migrate
python manage.py seed_demo      # необязательно
python manage.py runserver
```

По умолчанию используется SQLite (`db.sqlite3`), поэтому PostgreSQL для разработки
не требуется. Чтобы подключить PostgreSQL локально, задайте переменные
`POSTGRES_HOST`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_PORT`.

## Тесты

```bash
python manage.py test
# 52 теста, все проходят
```

Покрыты: расчёт прогресса и просрочки, переходы статусов, уникальность проектов,
валидация форм, фильтры и поиск, права доступа (чужие объекты → 404), регистрация
и статистика дашборда.

## Структура проекта

```
TaskFlow/
├── accounts/                 # регистрация, вход, профиль, смена пароля
│   ├── forms.py
│   ├── urls.py
│   └── views.py
├── config/                   # настройки и корневые маршруты
│   ├── settings.py           # всё через переменные окружения
│   ├── urls.py
│   └── views.py              # обработчики 403/404/500
├── tasks/                    # основная предметная область
│   ├── management/commands/seed_demo.py
│   ├── migrations/
│   ├── models.py             # Project, Task, QuerySet-логика
│   ├── forms.py
│   ├── views.py
│   ├── urls.py
│   ├── admin.py
│   ├── tests.py
│   └── templatetags/task_extras.py
├── templates/                # base, лендинг, страницы приложения, ошибки
├── static/css/style.css      # тёмная тема, адаптивная вёрстка
├── static/js/app.js          # мобильное меню и уведомления
├── presentation/             # PPTX и скриншоты для защиты
├── docker/entrypoint.sh
├── Dockerfile
├── compose.yaml
├── requirements.txt
├── requirements-dev.txt
├── .env.example
└── README.md
```

## Модель данных

```
User 1 ──< Project 1 ──< Task
```

- `Project`: владелец, название, описание, цвет, архив, дата создания.
  Ограничение: название уникально в рамках владельца.
- `Task`: проект, название, описание, статус, приоритет, дедлайн, время выполнения,
  даты создания/обновления. Индексы по `(project, status)` и `due_date`.

Ключевые методы и свойства: `Task.mark_done()`, `Task.reopen()`,
`Task.toggle_status()`, `Task.is_overdue`, `Task.days_left`, `Project.progress`,
`Task.objects.overdue()`, `Task.objects.due_within(days)`, `by_priority()`.

## Безопасность и качество

- Секреты и режим отладки — только через переменные окружения; в репозитории
  лежит `.env.example`, а `.env` исключён из Git.
- В production (`DJANGO_DEBUG=False`) приложение не стартует с dev-ключом,
  включены `X-Frame-Options`, `nosniff`, referrer policy, опционально secure cookies.
- Все выборки объектов фильтруются по владельцу — чужие проекты и задачи отдают 404.
- Изменяющие операции (logout, archive, toggle, delete) выполняются только POST
  с CSRF-токеном.
- Docker-образ работает от непривилегированного пользователя, статика собирается
  на этапе сборки.
- Осмысленные миграции, типизация в сигнатурах, переиспользуемые QuerySet-методы,
  отсутствие дублирования в шаблонах (partials).

## Переменные окружения

| Переменная | Назначение | По умолчанию |
|---|---|---|
| `DJANGO_SECRET_KEY` | секретный ключ Django | dev-заглушка (только DEBUG) |
| `DJANGO_DEBUG` | режим отладки | `True` |
| `DJANGO_ALLOWED_HOSTS` | список хостов через запятую | `localhost,127.0.0.1` |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | доверенные origin для CSRF | пусто |
| `POSTGRES_*` | подключение к PostgreSQL | SQLite, если `POSTGRES_HOST` не задан |
| `DEMO_PASSWORD` | пароль для `seed_demo` | `demo12345` |

## Презентация

Файл: [`presentation/TaskFlow_presentation.pptx`](presentation/TaskFlow_presentation.pptx)
(15 слайдов по структуре из ТЗ). Скрипт сборки: `presentation/build_presentation.py`.

## Автор

Учебный проект, декабрь 2026. Срок сдачи по ТЗ — 9 декабря 2026.
