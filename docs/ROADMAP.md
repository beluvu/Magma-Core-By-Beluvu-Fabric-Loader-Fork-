# Дорожная карта Magma Core

Порядок этапов задан зависимостями: каждый этап начинается только после выполнения критериев предыдущего.
Сроки не указаны намеренно: они зависят от доступности CI и Maven-инфраструктуры, которой в текущей среде нет.

## Состояние

| Этап | Содержание | Статус |
|---|---|---|
| 1. Fork bootstrap | Форк, атрибуция, координаты, CI, отключение publish | Готов, PR #1 открыт, не смержен |
| 2. Архитектура | Аудит, документация, проектирование API и совместимости | В работе (ветка `magma/stage2-architecture`) |
| 3a. Magma API v0 | `magma-api`, мост, `LoaderReadyEvent`, тесты, документация | Реализовано; CI зелёный; интеграция проверена в клиенте (этап 5) |
| 3b. Отчёт о разрешении | `magma-report.json` без изменения решений | Не начат |
| 4. Решение по `CONFLICTS` | Диагностика `CONFLICTS`, `RECOMMENDS`, `SUGGESTS` | Выполнено: `CONFLICTS` остаётся мягким (вариант A), см. `DEPENDENCY_SYSTEM.md` |
| 5r. Runtime-интеграция API | Проверка API в настоящем клиенте, smoke-мод | Выполнено (CI `client_test`), см. `ARCHITECTURE.md` §9 |
| 5. Magma API v0 | Реализация `io.github.magma.api` (отчёты, метаданные) | Не начат |
| 8a. Сторонние моды | Mod Menu и fabric-language-kotlin в клиенте, сравнение с upstream | Выполнено частично, CI зелёный, см. `THIRD_PARTY_TESTING.md` |
| 7a. Совместимость и платформа | Аудит, загрузка без `magma-api`, runtime-инварианты, `COMPATIBILITY.md` §5.4 | Выполнено, CI зелёный (`2af2559`) |
| 6b. Сборка и распространение | Координаты `magma-api`, Maven Local, проверка состава JAR, внешний потребитель | Реализовано в ветке `magma/stage6-build-distribution`; результаты CI — см. раздел ниже |
| 6. Тесты совместимости | R1–R4, parity-тесты, корпус модов | Не начат |
| 7. Minecraft 26.2 | Game provider и smoke-тест (R6) | Не начат |
| 8. Публикация | Собственные Maven-координаты, подпись, release.yml | Не начат |

## Этап 2 — критерии завершения

- [x] Аудит архитектуры (`ARCHITECTURE.md`), факты сверены с кодом.
- [x] Описание загрузки (`MOD_LOADING.md`).
- [x] Дизайн API (`API_DESIGN.md`), без реализации.
- [x] Стратегия совместимости (`COMPATIBILITY.md`), план проверок R1–R7.
- [ ] Ревью документации владельцем проекта.
- [ ] Решение по открытым вопросам (ниже).

Этап 2 не меняет код загрузчика. Единственные изменения — документация и правка `.gitignore`,
чтобы `docs/` попадал в репозиторий.

## Открытые решения (блокируют этапы 4–5)

1. **`CONFLICTS`:** только отчёт или кодирование в SAT? Рекомендация — сначала только отчёт (этап 3).
2. **Отдельный артефакт `magma-api`** или пакет внутри основного JAR?
3. **Формат версий отчёта:** одна версия или по секциям?
4. **Версия загрузчика:** менять ли `0.20.1` в `fabric.mod.json`? Рекомендация — нет до этапа 6.
5. **Корпус модов (R3):** какие моды и с какими лицензиями можно хранить в тестах?

## Этап 3a — Magma API v0 (реализовано локально)

- [x] Модуль `magma-api`: фасад, логгер, информация о модах и окружении, шина событий, `LoaderReadyEvent`.
- [x] Мост `MagmaBridge` и три аддитивные точки интеграции (`ARCHITECTURE.md`, раздел 9).
- [x] Тесты: 25 тестов (регистрация, снятие, отправка, несколько слушателей, исключения, точный класс,
  отмена и подписка во время отправки, защита от рекурсии, инициализация фасада). Запущены локально
  через shim JUnit API; настоящий JUnit и Gradle — в CI.
- [x] Сторонний проект компилируется и работает против jar (с `--release 8`), в двух режимах.
- [x] Документация: `API_DESIGN.md`, `ARCHITECTURE.md`, `ROADMAP.md`, `API_USAGE.md`.
- [x] CI: сборка, checkstyle, spotless, тесты JUnit (этап 3, коммит `c580437`).
- [x] Интеграция в полный загрузчик (`preLaunch` и `LoaderReadyEvent`): проверено в клиенте (этап 5, маркер
  `MAGMA_RUNTIME_SMOKE: PASSED` в `client_test`).

## Этап 5r — runtime-интеграция Magma API (выполнено)

- [x] Фактический порядок: установка провайдера в `load()`, событие после `preLaunch`, ровно один раз.
- [x] Однократная отправка `LoaderReadyEvent` и потокобезопасная установка моста (тесты `MagmaBridgeTest`).
- [x] Тестовый мод на публичном API, проверка в настоящем клиенте.
- [x] Обычные Fabric-моды загружаются (93 мода, включая `fabric-api`).
- [x] Исправлен classpath dev-запуска `minecraft-test` (явная зависимость на `magma-api`).
- [ ] Dev-запуск через `runClient`, серверное окружение, Minecraft 26.2: не проверено.
- [ ] Публикация `magma-api` в Maven Local (`:magma-api:publishToMavenLocal`): в CI не запускалась, не
  подтверждена.

## Этап 6b — сборка и распространение

Координаты: `io.github.magma:magma-api:0.1.0-SNAPSHOT`. Версия API независима от версии загрузчика
(`magma_api_version` в `gradle.properties`).

Сделано (ветка `magma/stage6-build-distribution`):
- [x] `magma-api` получил `maven-publish`. До этого блок `publishing` не применялся, и задачи
  `:magma-api:publishToMavenLocal` не существовало (подтверждено по логу CI до этапа 6).
- [x] Публикация только в Maven Local: без репозиториев и без подписи, секреты не нужны.
- [x] В JAR и sources-JAR `magma-api` добавлены `LICENSE` и `NOTICE` (`META-INF/`).
- [x] В `finalJar` добавлен `NOTICE` (Apache-2.0, раздел 4(d)).
- [x] Внешний потребитель `tools/consumer-check/` (отдельный `settings.gradle`, не входит в сборку Magma Core,
  использует только `mavenLocal()` и публичные классы `io.github.magma.api`).
- [x] Скрипты проверки в `tools/`: `verify-maven-local.sh`, `check-consumer.sh`, `verify-finaljar.sh`,
  `check-reproducible.sh`.
- [x] CI: новые job `distribution` и `reproducible`. Существующие job `build` и `client_test` не изменены.

Проверено в песочнице (без Gradle): компиляция `Main.java` потребителя против исходников `magma-api`
(`--release 8`, запуск выводит `CONSUMER_OK`); скрипты проверки на синтетических JAR (корректный проходит,
дубликаты обнаруживаются).

Проверено в CI на коммите `657d161` (run `47617250738`):
- [x] `:magma-api:publishToMavenLocal`: в Maven Local `magma-api-0.1.0-SNAPSHOT.jar`, `-sources.jar`, `.pom`;
  POM с координатами `io.github.magma:magma-api:0.1.0-SNAPSHOT`, без зависимостей и репозиториев (job `distribution`).
- [x] Внешний потребитель из Maven Local: единственный артефакт на classpath — `magma-api`, вывод `CONSUMER_OK`
  (`distribution`, `CONSUMER_CHECK: PASSED`). Потребитель собран на Java 8 и не использует `net.fabricmc.*`.
- [x] Состав `finalJar` (`magma-core-0.20.1.jar`, 944 записи): дубликатов нет, 17 классов `magma-api` по одному разу,
  тестовых классов и `MagmaRuntimeSmoke` нет, `LICENSE_magma-core` и `NOTICE_magma-core` есть, `META-INF/versions/17` есть.
- [x] Идентичность двух чистых сборок `magma-api`: одинаковый SHA-256 `9e54ec40…4984b` (job `reproducible`,
  обе сборки выполнили `compileJava` и `jar`, без кэша). Это только `magma-api`.
- [x] `build (21)`, `build (25)`, `client_test` успешны; маркер `MAGMA_RUNTIME_SMOKE: PASSED (events=1, mods=93,
  environment=CLIENT, development=false)`.

Не проверено: воспроизводимость `finalJar` и всего корня; публикация во внешний репозиторий (не делалась намеренно).

Ограничения:
- Версия `0.1.0-SNAPSHOT` — предварительная. Публичного Maven-репозитория нет (этап 8).
- `finalJar` и корень проекта не проверены на воспроизводимость; настройки архива (`preserveFileTimestamps`,
  `reproducibleFileOrder`) в корне уже были, для `magma-api` добавлены в этом этапе.

## Этап 7a — совместимость и платформа

Это задание «Stage 7» из списка этапов разработки. В нумерации этого файла оно отдельное от этапа 7 (Minecraft 26.2) ниже.

Ветка `magma/stage7-compatibility` от `magma/stage6-build-distribution`. Аудит и результаты — `COMPATIBILITY.md`, раздел 5.4.

Сделано:
- [x] Аудит изменений загрузчика этапов 3–6 относительно upstream; найдены S7-1 и S7-2 (см. `COMPATIBILITY.md`).
- [x] S7-1: загрузчик не падает без `magma-api` (`MagmaIntegration`, регрессионный тест `MagmaIntegrationTest`).
- [x] S7-2: исправлена документация по `SUGGESTS magma-api`.
- [x] Smoke-мод в клиенте проверяет согласованность Magma и загрузчика и наличие Fabric API модов.

Подтверждено в CI на `2af2559` (run `47618426359`):
- [x] `:test` (включая `MagmaIntegrationTest`) и сборка на Java 21 и 25 — `BUILD SUCCESSFUL`.
- [x] `client_test`: `MAGMA_RUNTIME_SMOKE: PASSED (events=1, mods=93, fabricModules=88, environment=CLIENT, development=false)`.
- [x] `distribution` и `reproducible` — зелёные (без изменений относительно этапа 6b).

Не проверено и не заявляется: Minecraft 26.2, серверное окружение, сторонние моды из реального корпуса (R3),
dev-запуск `runClient`.

## Этап 8a — сторонние моды

Ветка `magma/stage8-third-party-compatibility` от `magma/stage7-compatibility`. Подробности — `THIRD_PARTY_TESTING.md`.

- [x] Аудит и список кандидатов с лицензиями (Mod Menu MIT, fabric-language-kotlin Apache-2.0; Cloth Config исключён: лицензия не подтверждена).
- [x] Mod Menu 7.2.2 и fabric-language-kotlin 1.10.20+kotlin.1.9.24 загружены в клиенте; проверки версии, лицензии, зависимостей и entrypoints (`THIRD_PARTY ... PASSED`).
- [x] Сравнение с upstream `cb9523b`: 106 модов в обоих, наборы идентичны (`upstream_compare`).
- [ ] Категории «mixin» и «optional-зависимости» не покрыты сторонними модами.

## Этап 3b — отчёт о разрешении

Цель: показывать пользователю и разработчикам, почему мод выбран или отброшен, не меняя решения.

- Сериализация `ResultAnalyzer`/`Explanation` в `magma-report.json` в `.fabric/`.
- Схема отчёта (JSON Schema) в репозитории.
- Тесты: golden-файлы для нескольких наборов модов.
- Критерий: решение, выбранные моды и порядок совпадают с upstream на всех тестах R2.

## Этап 4 — `CONFLICTS`

- Вариант A (рекомендуется): только предупреждение в отчёте и в логе.
- Вариант B: кодирование в SAT. Меняет результат для существующих наборов; требует R5 и явного
  предупреждения в CHANGELOG.

## Этап 5 — Magma API v0

- Пакет `io.github.magma.api`: `MagmaLoader`, `ResolutionReport`, `MagmaModMetadata`, `ResolutionListener`.
- Политики (`magma_policies.json`) — только если решён вопрос 1.
- Всё помечено как экспериментальное.
- Критерий: мод без Magma API загружается идентично; тест на это есть.

## Этап 6 — тесты совместимости

- R1, R2, R4, R7 из `COMPATIBILITY.md`.
- R3: корпус модов, размер N задаётся здесь.
- Критерий: `COMPATIBILITY.md` содержит дату, SHA и результаты; до этого совместимость не заявляется.

## Этап 7 — Minecraft 26.2

- Game provider для 26.2 (или проверка существующего), маппинги, смоук-тест R6.
- До выполнения — в README и релизах «не проверено».

## Этап 8 — публикация

- Собственный Maven-репозиторий, ключи подписи, `release.yml` с Magma-целями.
- Решение по `checkVersion` (сейчас читает Fabric Maven).
- Upstream-синхронизация: отдельная ветка `upstream-sync`, без автоматического merge.

## Что не входит ни в один этап

- Изменение пакетов `net.fabricmc.*`.
- Переписывание загрузчика или замена SAT-решателя.
- Поддержка Minecraft-версий, для которых нет game provider.
- Автоматический merge с upstream.
