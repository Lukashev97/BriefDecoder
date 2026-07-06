# AI Brief Decoder Lite

Прототип, превращающий сырой текст клиентского брифа в **структурированный
разбор** (резюме, цели, артефакты, ограничения, риски, уточняющие вопросы,
рекомендованное действие).

End-to-end slice:

```
Chrome Extension (React + TS)
        │  POST /v1/briefs/decode
        ▼
FastAPI backend ── provider abstraction ──► LLM (fake | PydanticAI)
        │                                        │
        │  ◄── сырой вывод ─────────────────────┘
        │  json.loads → Pydantic BriefResult (валидация)
        ▼
PostgreSQL (decode_runs: input, result, raw output, safe error, timestamps)
```

Проект **полностью запускается локально без платного API-ключа** — за счёт
детерминированного fake-провайдера.

---

## Что сделано (по ТЗ)

**Backend (FastAPI)**
- ✅ Эндпоинты `POST /v1/briefs/decode`, `GET /v1/briefs/runs/{run_id}`, `GET /health`
- ✅ Приём сырого текста брифа + вызов LLM через абстракцию провайдера
- ✅ Fake/mock-провайдер (работает без ключей) и реальный провайдер на **PydanticAI**
- ✅ Валидация структурного вывода через **Pydantic** (`BriefResult`)
- ✅ Хранение прогонов в **PostgreSQL** со всеми обязательными полями:
  `id`, `status`, `input_text`, `result`, `raw_provider_output`,
  `error_code`/`error_message`, `created_at`/`updated_at`
- ✅ Безопасные ошибки: сбой провайдера/валидации → прогон `failed` с кодом,
  без 5xx и утечки внутренних деталей

**Обработка структурного вывода LLM** — покрыты все случаи:
- ✅ валидный вывод
- ✅ битый/некорректный JSON (`malformed_json`)
- ✅ отсутствие обязательных полей (`validation_failed`)
- ✅ неверное значение `severity` (`validation_failed`)
- ✅ падение провайдера (`provider_failure`)

**Chrome Extension (WXT + React + TS)**
- ✅ Поле ввода брифа, кнопка запуска, состояние загрузки
- ✅ Рендер результата (с бейджами severity), состояние ошибки, копирование JSON

**Тесты**
- ✅ Тесты валидации структурного вывода
- ✅ Happy-path API с fake-провайдером
- ✅ Failure-path тесты (провайдер/JSON/схема)
- ✅ Typecheck + сборка расширения (`npm run compile`, `npm run build`)
- Итого: **23 backend-теста зелёные**

**Документация**
- ✅ README (setup/run/test, fake + real провайдер)
- ✅ [AI_USAGE.md](AI_USAGE.md) — как использовался AI-агент
- ✅ [NOTES.md](NOTES.md) — допущения, компромиссы, дальнейшие шаги

**Сознательно оставлено за рамками прототипа** (подробнее в [NOTES.md](NOTES.md)):
decode синхронный (статус `pending` заведён на будущее); схема БД через
`create_all` без Alembic; тесты на SQLite (интеграционного теста на Postgres нет);
адрес бэкенда в расширении захардкожен.

---

## Демонстрация

**1. Расширение установлено** — «AI Brief Decoder Lite» появляется в списке
расширений Chrome после загрузки распакованной сборки.

![Расширение установлено в Chrome](docs/images/01-installed.png)

**2. Пустой popup** — поле ввода брифа, кнопки «Разобрать» и «Пример».

![Пустой popup](docs/images/02-empty.png)

**3. Ввод брифа** — можно вставить свой текст или подставить пример кнопкой
«Пример».

![Popup с примером брифа](docs/images/03-example.png)

**4. Структурированный результат** — после «Разобрать» бэкенд возвращает разбор:
резюме, цели, артефакты, ограничения, риски (с severity), уточняющие вопросы и
рекомендованное действие. Рядом — id прогона и кнопка «Копировать JSON».

![Результат разбора брифа](docs/images/04-result.png)

**5. Экспорт результата** — кнопка «Копировать JSON» кладёт структурированный
результат в буфер обмена.

![Копирование JSON](docs/images/05-copy-json.png)

**6. Разбор короткого брифа** — на скудном вводе (например, «Реши задачу»)
эвристика fake-провайдера помечает риск «недостаточно деталей в брифе» с
severity `низкий` и формирует уточняющие вопросы.

![Разбор короткого брифа](docs/images/06-short-brief.png)

**7. Бэкенд обслуживает запросы** — логи сервера: `POST /v1/briefs/decode → 200 OK`
(fake-провайдер, SQLite). Подтверждает полный цикл extension → backend → ответ.

![Логи бэкенда](docs/images/07-backend-logs.png)

---

## Структура

```
brief-decoder/
├── backend/            FastAPI + Pydantic + SQLAlchemy + PydanticAI
│   ├── app/
│   │   ├── main.py            приложение, CORS, lifespan
│   │   ├── config.py          настройки (env / .env)
│   │   ├── schemas.py         Pydantic-схемы + BriefResult (структурный вывод)
│   │   ├── models.py          ORM-модель DecodeRun
│   │   ├── db.py              async-движок SQLAlchemy
│   │   ├── errors.py          доменные ошибки + безопасные коды
│   │   ├── providers/         абстракция LLM: base / fake / pydantic_ai
│   │   ├── services/decoder.py оркестрация: provider → JSON → валидация → БД
│   │   └── routers/           /health, /v1/briefs/*
│   └── tests/                 валидация, API happy-path, пути ошибок
├── extension/          Chrome Extension (WXT + React + TS)
│   └── entrypoints/popup/     UI: ввод, запуск, загрузка, результат, ошибки, копирование
├── docker-compose.yml  PostgreSQL для локального запуска
├── AI_USAGE.md         как использовался AI-агент
└── README.md
```

---

## Требования

- Python 3.11+
- Node.js 18+
- Docker (для Postgres) — либо используйте SQLite (см. ниже)
- Chrome / Chromium (для загрузки расширения)

---

## Быстрый старт (fake-провайдер, без ключей)

### 1. Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[test]"

# Вариант A — Postgres через Docker (из корня проекта):
#   docker compose up -d db
# Вариант B — без Docker, на SQLite:
export DATABASE_URL="sqlite+aiosqlite:///./dev.db"

export LLM_PROVIDER=fake
uvicorn app.main:app --reload --port 8000
```

Проверка:

```bash
curl http://localhost:8000/health
curl -X POST http://localhost:8000/v1/briefs/decode \
  -H 'Content-Type: application/json' \
  -d '{"text":"We need a landing page for a B2B SaaS product, ready in 2 weeks. Budget is limited."}'
```

Swagger UI доступен на `http://localhost:8000/docs`.

### 2. Chrome Extension

```bash
cd extension
npm install
npm run build        # сборка в extension/.output/chrome-mv3
```

Загрузка в браузер:

1. Откройте `chrome://extensions`.
2. Включите **Developer mode**.
3. **Load unpacked** → выберите `extension/.output/chrome-mv3`.
4. Откройте popup расширения, вставьте бриф (или кнопка «Пример»), нажмите
   «Разобрать».

> **macOS:** папка `.output` начинается с точки и по умолчанию скрыта в
> диалоге выбора. В открытом окне нажмите `Cmd + Shift + .`, чтобы показать
> скрытые папки, либо `Cmd + Shift + G` и вставьте полный путь до
> `extension/.output/chrome-mv3`.

> После каждого `npm run build` нажимайте ↻ на карточке расширения в
> `chrome://extensions`, чтобы Chrome подхватил свежую сборку.

Для разработки с hot-reload: `npm run dev` (запускает Chrome с расширением).

> Backend должен быть запущен на `http://localhost:8000` — адрес задан в
> `extension/entrypoints/popup/api.ts` и в `host_permissions` манифеста.

---

## Реальный LLM-провайдер (PydanticAI)

Опционально. Требуется ключ Anthropic или OpenAI.

```bash
cd backend
export LLM_PROVIDER=pydantic_ai
export LLM_MODEL="anthropic:claude-sonnet-5"   # или "openai:gpt-4o-mini"
export ANTHROPIC_API_KEY=sk-ant-...            # или OPENAI_API_KEY=...
uvicorn app.main:app --reload --port 8000
```

Реальный провайдер использует `pydantic_ai.Agent` со структурированным
`output_type=BriefResult`: модель обязана ответить строго по схеме, PydanticAI
сам делает retry при несоответствии. Сырой JSON результата затем ещё раз
проходит **тот же** путь валидации, что и fake-провайдер.

Все настройки можно положить в `backend/.env` (см. `backend/.env.example`).

---

## Тесты

```bash
cd backend
source .venv/bin/activate
pytest -q
```

Покрывают:

- **валидацию структурированного вывода** (`test_validation.py`): валидный ответ,
  битый JSON, отсутствие обязательного поля, неверный `severity`, лишние поля;
- **happy-path API** с fake-провайдером (`test_api.py`);
- **пути ошибок** (`test_api.py`): падение провайдера, битый JSON, невалидная
  структура — все возвращают `run.status=failed` с безопасным кодом, без 5xx;
- **fake-провайдер** (`test_providers.py`): соответствие схеме, детерминизм.

Тесты гоняются на in-memory SQLite — Postgres для них не нужен.

Проверка расширения (typecheck + сборка):

```bash
cd extension
npm run compile      # tsc --noEmit
npm run build        # wxt build
```

---

## Модель ошибок

Сбои провайдера и валидации **не** отдаются как HTTP 5xx. Вместо этого
создаётся прогон со статусом `failed` и безопасной ошибкой:

| Код                 | Когда                                         |
|---------------------|-----------------------------------------------|
| `provider_failure`  | провайдер недоступен / бросил исключение       |
| `malformed_json`    | ответ модели — не валидный JSON               |
| `validation_failed` | JSON не проходит `BriefResult` (поля/severity) |
| `internal_error`    | непредвиденная ошибка (детали не раскрываются) |

Клиент всегда получает прогон, по которому видно, что пошло не так; сырой вывод
провайдера сохраняется для аудита.

---

## API

| Метод | Путь                        | Назначение                          |
|-------|-----------------------------|-------------------------------------|
| POST  | `/v1/briefs/decode`         | разобрать бриф, вернуть прогон       |
| GET   | `/v1/briefs/runs/{run_id}`  | получить прогон по id                |
| GET   | `/health`                   | health-check                        |

См. также [NOTES.md](NOTES.md) — допущения, компромиссы и что осталось бы сделать.
