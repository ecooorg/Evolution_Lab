# ТЕХНИЧЕСКОЕ ЗАДАНИЕ (ТЗ)

**Проект:** Автономное когнитивное ядро `aether` внутри репозитория агента `Reverse`  
**Архитектурная роль:** `aether` является **главным и ведущим модулем** в существующем репозитории `Reverse`. Ядро обладает собственной непрерывной памятью, внутренними драйвами (гомеостазом), интерфейсом общения с владельцем через **GitHub Issues** и полномочиями по исследованию, тестированию и эволюционной оптимизации кода/промптов агента `Reverse`.  
**Среда исполнения:** 100% на инфраструктуре **GitHub** (GitHub Actions + Git-репозиторий как долговременная память и журнал эволюции + GitHub Issues как UI).

---

## 1. Эталонные когнитивные архитектуры и ссылки (Reference Blueprints)

ИИ-ассистент должен опираться на архитектурные паттерны из следующих 4 проектов (адаптируя их под Python 3.12+ и Gemini API без тяжелых внешних зависимостей):

1. **Letta (бывший MemGPT)** — https://github.com/letta-ai/letta
   * *Что заимствуем:* Разделение памяти на **Core Memory** (всегда видимый ядру блок оперативного самосознания) и **Archival/Recall Memory** (внешняя БД), **инструменты саморедактирования памяти** (`core_memory_append`, `core_memory_replace`), а также концепцию **Sleep-time compute** (фоновая консолидация памяти во время простоя).
2. **LIDA (Global Workspace Theory)** — https://github.com/topics/lida (и фреймворк https://ccrg.cs.memphis.edu/framework.html)
   * *Что заимствуем:* Когнитивный цикл с конкуренцией фоновых детекторов (**кодлетов / codelets**) за попадание в узкое «бутылочное горлышко» **Global Workspace** по формуле значимости (`Salience`), а также затухание неактивных сигналов (`Decay`).
3. **OpenCog Hyperon (AtomSpace & ECAN)** — https://github.com/trueagi-io/hyperon-experimental и https://github.com/opencog/atomspace
   * *Что заимствуем:* Представление знаний о мире и об архитектуре `Reverse` в виде гиперграфа, где каждый факт/связь имеет **Truth Value** `(strength, confidence)` и **Short-Term Importance (`STI`)**, а поиск по памяти работает через **распространение активации (Spreading Activation)** и разрешение логических противоречий.
4. **The Consciousness Prior (Йошуа Бенжио)** — https://github.com/AI-ON/TheConsciousnessPrior
   * *Что заимствуем:* Жесткое отделение огромного «подсознания» (вся кодовая база `Reverse` и архив эпизодов) от крошечного разреженного **Conscious State** (вектора из 3–5 абстрактных факторов), а также **мысленную симуляцию последствий (Mental Simulation / World Model Check)** перед любым реальным изменением кода.

---

## 2. Инструкции перед стартом разработки (Discovery Phase)

Так как `aether` внедряется в **уже существующий репозиторий `Reverse`**, перед созданием файлов ИИ-ассистент обязан:
1. Проинспектировать текущую структуру репозитория `Reverse`, его зависимости (`pyproject.toml` / `requirements.txt`), точки входа (CLI / Python API), формат входных задач и выходных отчетов.
2. Сохранить полную работоспособность `Reverse` при ручном запуске, но создать для него единый мост управления `aether/bridge/reverse_adapter.py`.
3. Определить список директорий/файлов `Reverse`, разрешенных для эволюционных экспериментов, и прописать их в `aether/config/settings.yaml`.

---

## 3. Архитектурные границы и безопасность (Три зоны доступа)

1. **Зона I — Неизменяемое Ядро (Protected Kernel):**
   * Пути: `aether/core/`, `aether/llm/`, `aether/storage/`, `aether/comms/`, `aether/config/settings.yaml`, `.github/workflows/aether_*.yml`, `tests/aether/`.
   * Отвечает за цикл сознания, шлюз общения с владельцем, учет бюджета API, логику Критика и откат в Git.
   * **Абсолютный запрет на самомодификацию.** Любой патч, затрагивающий эти пути, блокируется на уровне `Critic` и `git_sync.py`.
2. **Зона II — Память и Состояние Ядра (Mutable State & Memory):**
   * Пути: `aether/state/`, `aether/memory/`.
   * Разрешено к чтению и записи самим ядром `aether` на каждом такте.
3. **Зона III — Экспериментальный полигон (`Reverse` + Навыки ядра):**
   * Пути: директории кода/промптов/конфигов агента `Reverse` (указанные в `allowed_evolution_paths`) + `aether/skills/`.
   * Ядро `aether` имеет **полные права на эксперименты над `Reverse`**: рефакторинг, оптимизацию промптов и алгоритмов, создание новых навыков анализа.
   * Любое изменение в Зоне III обязано пройти шлюз `pytest` (`tests/aether/` + `tests/reverse/`) и проверку метрик до фиксации коммитом (иначе — мгновенный `git checkout` откат).

---

## 4. Интерфейс общения с владельцем (GitHub Issues Channel)

Система использует **GitHub Issues** как двусторонний мессенджер-консоль (доступный с ПК и в мобильном приложении GitHub) без внешних серверов и дополнительных ключей.

### 4.1. Механика диалога (`aether/comms/github_issues.py`)
1. **Входящий канал (Владелец → Ядро):**
   * Владелец создает новый Issue либо пишет комментарий в уже открытый Issue (например, закрепленный `🧠 Aether Direct Channel`).
   * В `.github/workflows/aether_pulse.yml` срабатывает триггер `issues: [opened]` или `issue_comment: [created]`.
   * **Авторизация и анти-рекурсия:** Job запускается **строго** при выполнении условия:
     `github.event.sender.login == github.repository_owner && github.actor != 'github-actions[bot]'`.
2. **Обработка сигнала:**
   * Воркфлоу передает в `aether.main` аргументы `--issue-number` и `--stimulus` (плюс подгружает последние `K=10` комментариев из этого Issue через `gh issue view`).
   * Сообщение владельца получает максимальный приоритет (`source = "owner_issue"`, `urgency = 1.0`) и гарантированно выигрывает конкуренцию за внимание в `Global Workspace`.
   * **Поддержка быстрых слэш-команд:**
     * `/status` — сводка состояния (`workspace.json`, `homeostasis.json`, статистика БД, последние эксперименты над `Reverse`).
     * `/sleep` — принудительный запуск цикла консолидации памяти и рефлексии.
     * `/experiment [цель]` — немедленный запуск целевого эксперимента по оптимизации `Reverse` с проверкой тестами и отчетом.
     * `/graph [запрос]` — поиск связей и фактов по семантическому графу знаний (`knowledge_graph.json`).
     * Любой свободный текст — обрабатывается как полноценный диалог, поручение на запуск `Reverse` или постановка исследовательской задачи.
3. **Исходящий канал (Ядро → Владелец):**
   * После сохранения состояния в Git (`git_sync.py`) ядро публикует ответ в тот же Issue через `gh issue comment <number> --body-file ...` (используя `${{ secrets.GITHUB_TOKEN }}`).
   * Ответ оформляется в структурированном Markdown: суть ответа/результат работы, краткая телеметрия такта (значения гомеостаза, расход токенов) и ссылка на SHA-коммита, если в репозиторий внесены изменения.

---

## 5. Детальная спецификация когнитивных модулей (Реализация паттернов 4 архитектур)

### 5.1. Память с саморедактированием (Паттерн Letta / MemGPT)
Реализуется в `aether/state/workspace.json` и инструментах ядра:
* **`CoreMemory` (всегда в контексте модели, лимит ~1500 токенов):**
  * `persona`: текущая самоидентификация ядра, его главная миссия (управление и эволюция `Reverse`) и выработанные им самим правила поведения.
  * `owner_context`: ключевые предпочтения и долгосрочные поручения владельца.
  * `active_focus`: текущая рабочая гипотеза или активная задача (не более 3 подзадач).
* **Функции саморедактирования памяти (вызываются моделью как Structured Actions):**
  * `core_memory_append(section, content)` — добавить важное наблюдение в оперативное самосознание.
  * `core_memory_replace(section, old_text, new_text)` — обновить/переписать устаревшее убеждение или стратегию ядра.
  * `archival_memory_search(query, limit)` — поиск по таблице `episodes` и `reflections` в `memory.db`.

### 5.2. Конкуренция кодлетов за внимание (Паттерн LIDA)
Реализуется в `aether/core/attention.py`:
* При каждом запуске независимые детекторы (**кодлеты**) генерируют кандидатов-сигналов (`Signal`):
  1. `OwnerCodelet` — проверяет наличие нового сообщения из GitHub Issue.
  2. `HomeostasisCodelet` — проверяет отклонение внутренних драйвов от нормы.
  3. `ReverseAnomalyCodelet` — проверяет логи последних запусков `Reverse` на ошибки, деградацию скорости или высокий расход токенов.
  4. `CuriosityCodelet` — находит неизученные файлы `Reverse` или узлы графа знаний с низким `confidence`.
* Для каждого сигнала рассчитывается **Salience Score (Индекс значимости)**:
  `Salience = 0.45 * Urgency + 0.30 * Novelty + 0.25 * Drive_Alignment`
  * `Urgency` (`0.0..1.0`): срочность события (`1.0` для `owner_issue`, `0.2..0.7` для внутренних импульсов).
  * `Novelty` (`0.0..1.0`): новизна (обратно пропорциональна схожести с последними 20 записями в `episodes`).
  * `Drive_Alignment` (`0.0..1.0`): насколько сигнал помогает выровнять текущий дефицит в `homeostasis.json`.
* **Узкое горлышко сознания:** В `Global Workspace` (и далее в промпт `Reasoning`) попадают **только топ-3 сигнала** с наивысшим `Salience`. Остальные получают снижение приоритета (`decay *= 0.8`) или отбрасываются.

### 5.3. Семантический гиперграф с Truth Values (Паттерн OpenCog Hyperon)
Реализуется в `aether/memory/knowledge_graph.json` и `aether/storage/db.py`:
* **Структура узла (`Node`):** `id`, `type` (`module | function | prompt | pattern | bug | metric | concept`), `name`, `sti` (Short-Term Importance `0.0..1.0`), `updated_at`.
* **Структура связи (`Edge / Atom`):** `source`, `relation` (`depends_on | bottlenecks | optimized_by | breaks_when | implements`), `target`, **`strength`** (`0.0..1.0` — насколько сильно утверждение), **`confidence`** (`0.0..1.0` — насколько оно подтверждено тестами/опытом), `evidence_count`.
* **Spreading Activation (Распространение активации):** Когда в `Global Workspace` упоминается конкретный модуль `Reverse`, ядро повышает его `sti` и рекурсивно (глубина 2 хопа) подтягивает в контекст связанные узлы с наибольшим произведением `sti * confidence`.
* **Разрешение противоречий:** Если новый вывод Gemini противоречит существующему ребру с `confidence > 0.75`, ядро не перезаписывает его, а снижает параметр гомеостаза `coherence` и создает задачу на экспериментальную проверку.

### 5.4. Низкоразмерная гипотеза и Mental Simulation (Паттерн Consciousness Prior)
Реализуется в `aether/core/critic.py` и `aether/core/sleep_engine.py`:
* Перед любым изменением кода или промптов `Reverse` ядро обязано сформулировать **Conscious Hypothesis** — строго сжатую причинно-следственную модель из 4 полей (Pydantic):
  * `target_component`: конкретный файл/функция `Reverse`;
  * `intervention`: суть изменения (1–2 предложения);
  * `expected_effect`: какая метрика улучшится (`latency`, `token_cost`, `accuracy`, `code_clarity`);
  * `risk_factors`: какие соседние модули по графу знаний могут пострадать.
* **Mental Simulation (Предварительная симуляция Критиком):** Быстрая модель-Критик оценивает гипотезу *до* правки файлов: проверяет права доступа к пути, сверяет `risk_factors` с прошлыми неудачами в таблице `reflections` и выставляет `approval_score`. При `approval_score < 0.7` эксперимент отклоняется без траты ресурсов на запуск тестов.

### 5.5. Гомеостаз и Внутренняя Мотивация (`aether/core/homeostasis.py`)
Четыре числовых драйва (`0.0..1.0`), сохраняемых в `aether/state/homeostasis.json`:
1. `curiosity` (Любопытство) — растет на `+0.08` за каждый «пустой» пульс без задач; при `> 0.75` толкает ядро изучать код `Reverse` через `repo_inspector.py`.
2. `coherence` (Согласованность) — падает при противоречиях в графе знаний или падении тестов; при `< 0.50` запускает ревизию фактов.
3. `efficiency` (Эффективность) — пересчитывается по скользящему среднему расхода токенов и времени работы `Reverse`.
4. `reverse_mastery` (Понимание `Reverse`) — доля файлов `Reverse`, проиндексированных в `knowledge_graph.json` с `confidence >= 0.7`.

---

## 6. Лаборатория экспериментов над `Reverse` (`aether/core/sleep_engine.py`)

Запускается в ночном цикле (`aether_sleep.yml`) либо по команде владельца `/experiment`:
1. **Выбор цели:** На основе `reflections`, поручений владельца и узлов графа с высоким `sti` глубокая модель Gemini выбирает 1 файл в разрешенной зоне `Reverse` и формирует `Conscious Hypothesis`.
2. **Mental Simulation & Guardrails:** Критик проверяет путь по белым/черным спискам из `config/settings.yaml` и оценивает риски.
3. **Изолированное применение и экзамен:**
   * Патч записывается в целевой файл `Reverse`.
   * Запускается `pytest tests/aether/` (проверка неприкосновенности ядра) и `pytest tests/reverse/` (проверка работоспособности и метрик `Reverse`).
4. **Вердикт (Commit или Rollback):**
   * **Успех (`exit_code == 0`):** Обновляется `knowledge_graph.json` (растет `confidence` гипотезы и `reverse_mastery`), запись добавляется в `evolution_log` (`status = 'applied'`), делается отдельный коммит `evo(reverse): <краткое описание>`.
   * **Провал (`exit_code != 0`):** Немедленный `git checkout -- <changed_files>`, запись причины ошибки в `reflections` (чтобы ядро не повторяло ту же ошибку), запись `rolled_back` в `evolution_log`.

---

## 7. Целевая структура репозитория и стек

* **Стек:** Python `3.12+`, `google-genai`, `pydantic`, `pytest`, `pyyaml`, `sqlite3`.
* **Модели Gemini (настраиваются в `aether/config/settings.yaml` с переопределением через env):**
  * `AETHER_FAST_MODEL`: актуальная быстрая модель семейства Flash/Flash-Lite (например, `gemini-3.5-flash-lite` или `gemini-3.8-flash`) — для кодлетов, Критика и Mental Simulation.
  * `AETHER_DEEP_MODEL`: актуальная старшая модель семейства Pro/Flash (например, `gemini-3.8-flash` или `gemini-3.1-pro`) — для ответов владельцу, рефлексии во сне и генерации патчей оптимизации для `Reverse`.

```text
<корень_репозитория_Reverse>/
├── .github/
│   └── workflows/
│       ├── aether_pulse.yml      # Пульс (cron) + мгновенный чат через GitHub Issues + workflow_dispatch
│       ├── aether_sleep.yml      # Ночной цикл сна: консолидация памяти и эксперимент над Reverse
│       └── aether_ci.yml         # CI: прогон всех тестов при ручных коммитах/PR
├── aether/                       # АВТОНОМНОЕ ЯДРО (ГЛАВНЫЙ МОДУЛЬ РЕПОЗИТОРИЯ)
│   ├── config/
│   │   └── settings.yaml         # Лимиты API/тактов, модели, allowed_evolution_paths, protected_paths
│   ├── state/
│   │   ├── workspace.json        # CoreMemory (Letta) + Global Workspace топ-3 сигнала (LIDA)
│   │   ├── homeostasis.json      # Драйвы: curiosity, coherence, efficiency, reverse_mastery
│   │   └── strategies.json       # Адаптивные когнитивные правила ядра
│   ├── memory/
│   │   ├── memory.db             # Локальная SQLite БД (episodes, issue_conversations, reflections, evolution_log, budget)
│   │   └── knowledge_graph.json  # Гиперграф знаний с Truth Values (strength, confidence) и STI (Hyperon)
│   ├── comms/
│   │   ├── __init__.py
│   │   └── github_issues.py      # Чтение истории Issue, парсинг /команд, публикация ответов через gh CLI
│   ├── bridge/
│   │   ├── __init__.py
│   │   └── reverse_adapter.py    # Мост управления: запуск Reverse, сбор метрик, инспекция его кода
│   ├── skills/
│   │   ├── __init__.py
│   │   ├── base.py               # Базовый контракт подключаемых навыков ядра
│   │   └── repo_inspector.py     # AST-анализ и индексация модулей Reverse в knowledge_graph.json
│   ├── core/
│   │   ├── __init__.py
│   │   ├── loop.py               # Главный когнитивный цикл
│   │   ├── attention.py          # Кодлеты + расчет Salience + отбор в Global Workspace
│   │   ├── critic.py             # Mental Simulation (Consciousness Prior) + проверка путей и бюджета
│   │   ├── homeostasis.py        # Динамика внутренних драйвов
│   │   ├── sleep_engine.py       # Sleep-time compute + лаборатория экспериментов над Reverse
│   │   └── git_sync.py           # Безопасный commit, rollback, pull --rebase и push
│   ├── llm/
│   │   ├── __init__.py
│   │   └── gemini_client.py      # Клиент google-genai (structured outputs, учет токенов, лимиты)
│   ├── storage/
│   │   ├── __init__.py
│   │   ├── db.py                 # Инициализация и запросы к SQLite (с консолидацией WAL перед коммитом)
│   │   └── schemas.py            # Pydantic-модели всех когнитивных структур
│   └── main.py                   # CLI (--mode pulse|sleep|experiment|status, --issue-number, --stimulus, --dry-run)
├── tests/
│   ├── aether/                   # Тесты ядра aether (неприкосновенны)
│   └── reverse/                  # Тесты агента Reverse (полигон приемки экспериментов)
├── docs/
│   ├── AETHER_ARCHITECTURE.md    # Архитектура, математика Salience/TruthValues, схема БД
│   ├── AETHER_EVOLUTION.md      # Протокол экспериментов над Reverse и механизм отката
│   ├── AETHER_CHAT_GUIDE.md      # Инструкция по общению с ядром в GitHub Issues и слэш-команды
│   └── AETHER_OPERATIONS.md      # Настройка Secrets, прав Actions (Read & Write) и мониторинг коммитов
└── <существующие папки и файлы агента Reverse>
```

---

## 8. Спецификация GitHub Actions (`.github/workflows/`)

1. **`aether_pulse.yml`:**
   * Триггеры: `schedule` (`cron: '*/30 * * * *'`), `issues: [opened]`, `issue_comment: [created]`, `workflow_dispatch`.
   * Concurrency: `group: aether-cognitive-lock`, `cancel-in-progress: false`.
   * Условие запуска job (`if`):
     `github.event_name == 'schedule' || github.event_name == 'workflow_dispatch' || (github.event.sender.login == github.repository_owner && github.actor != 'github-actions[bot]')`
   * Права: `permissions: { contents: write, issues: write }`.
   * Переменные окружения: `GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}`, `GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}`.
2. **`aether_sleep.yml`:**
   * Триггер: `schedule` (`cron: '0 3 * * *'`), `workflow_dispatch`.
   * Concurrency: `group: aether-cognitive-lock`, `cancel-in-progress: false`.
   * Права: `permissions: { contents: write, issues: write }`.
   * Выполняет `python -m aether.main --mode sleep` (консолидация памяти, `VACUUM` базы SQLite, 1 безопасный эксперимент над `Reverse`, `git push` и публикация утреннего отчета в закрепленный Issue при его наличии).
3. **`aether_ci.yml`:**
   * Триггер: `push` / `pull_request` при ручных коммитах; прогоняет `pytest`.

---

## 9. Документация и критерии приемки (Definition of Done)

ИИ-ассистент обязан создать всю документацию в `docs/` (`AETHER_ARCHITECTURE.md`, `AETHER_EVOLUTION.md`, `AETHER_CHAT_GUIDE.md`, `AETHER_OPERATIONS.md`), обновить корневой `README.md` и подтвердить готовность следующими проверками:
1. Успешный локальный запуск `python -m aether.main --mode status` и `--mode pulse --dry-run --stimulus "/status"`.
2. Прохождение всех тестов в `tests/aether/` (включая тесты на запрет самомодификации защищенных путей и откат при провале эксперимента) и `tests/reverse/` (включая базовый smoke-тест `Reverse`, если в репозитории его еще не было).
3. Полная валидность YAML-файлов `.github/workflows/aether_*.yml`.
