# Дизайн Magma API

Статус: **часть v0 реализована** (этап 3), остальное остаётся проектом. Что реализовано и что отложено —
в разделе 0. Руководство по использованию с проверенными примерами — `API_USAGE.md`.

## 0. Статус реализации и отклонения от проекта

Реализовано в модуле `magma-api` (пакет `io.github.magma.api`) и мосте `net.fabricmc.loader.impl.magma`:

| Элемент | Статус | Примечание |
|---|---|---|
| `Magma` (фасад) | реализовано | `isAvailable`, `getModInfo`, `getMods`, `getEnvironment`, `getLogger`, `getEventBus`, `install` (только для загрузчика) |
| `MagmaLogger` | реализовано | `debug/info/warn/error`; на Magma Core пишет в лог загрузчика |
| `MagmaModInfo` | реализовано | неизменяемый; равенство по `id` и `version` |
| `MagmaEnvironment` | реализовано | собственный `Type` (CLIENT/SERVER), без `EnvType` Fabric |
| `MagmaEvent`, `MagmaEventListener`, `MagmaEventBus`, `MagmaSubscription`, `MagmaDispatchResult` | реализовано | см. раздел 6 |
| `MagmaEvents` | реализовано | `createBus()` для изолированных шин; общая шина — `Magma.getEventBus()` |
| `LoaderReadyEvent` | реализовано, проверено в клиенте | отправляется загрузчиком после `preLaunch`, ровно один раз (этап 5, `ARCHITECTURE.md` §9) |
| `spi.MagmaProvider` | реализовано | интерфейс между API и загрузчиком |
| `MagmaLoader`, `ResolutionReport` | **не реализовано** | этап 3 (`ROADMAP.md`): нужен отчёт о разрешении |
| `MagmaModMetadata` (`magma:*` в `custom`) | **не реализовано** | после решения по `CONFLICTS` |
| Политики (`magma_policies.json`) | **не реализовано** | этап 5, блокируется решением по `CONFLICTS` |
| `ResolutionListener` через entrypoint `magma:resolution` | **заменено** | см. ниже |

Отклонения от исходного проекта, обоснованные аудитом:

1. **Без `record`.** Основной код компилируется с `release = 8`, поэтому все типы — обычные классы.
2. **`LoaderReadyEvent` вместо `onResolved`.** Исходный проект ставил событие сразу после разрешения. Аудит
   показал, что моды не могут подписаться до `preLaunch`, а `preLaunch` вызывается уже после
   `freeze()`. Поэтому первое событие отправляется после `preLaunch`. Новый entrypoint не нужен.
3. **Отдельный модуль `magma-api` без зависимостей.** Он не зависит от `net.fabricmc.loader`, поэтому
   его можно подключать как `compileOnly`. Связь с загрузчиком идёт только через `MagmaProvider`.
4. **Нет точки входа через `FabricLoader`.** Доступ через `Magma`, который работает и без Magma Core.
   Метода `Magma.get()` нет: все операции — статические методы класса `Magma`, проверка доступности —
   `Magma.isAvailable()`.
5. **Только точное совпадение классов событий.** Иерархия не поддерживается: это проще объяснить и проще
   протестировать.

## 1. Принципы

1. **Аддитивность.** Magma API — отдельный пакет, моды подключают его по желанию. Мод без Magma API
   работает в Magma Core так же, как в Fabric Loader.
2. **Только чтение состояния загрузки по умолчанию.** Моды получают отчёты и данные, но не меняют
   решение разрешения напрямую. Изменение решения — только через объявленные политики (см. раздел 5).
3. **Объяснимость.** Каждый API-объект, описывающий решение, содержит причину в виде структурированных данных.
4. **Нестабильность до 1.0.** Все типы помечаются как экспериментальные. Бинарная совместимость
   внутри Magma API не гарантируется до 1.0.
5. **Без зависимости от версии Minecraft.** API не импортирует классы игры.

## 2. Пакет и координаты

- Пакет: `io.github.magma.api` (совпадает с Maven group проекта, см. `UPSTREAM.md`).
- Реализовано: `io.github.magma.api`, `io.github.magma.api.event`, `io.github.magma.api.spi`,
  `io.github.magma.api.internal` (не контракт).
- Артефакт `magma-api` — отдельный подпроект `magma-api/`, собирается без зависимостей (см. `ARCHITECTURE.md`, раздел 9).
- Координаты: `io.github.magma:magma-api:0.1.0-SNAPSHOT` (предварительная версия, см. `ROADMAP.md`, этап 6b).
- Локальная публикация: `./gradlew :magma-api:publishToMavenLocal`. Публикация только в Maven Local, секреты не нужны.
- Подключение из Gradle: `mavenLocal()` и `implementation "io.github.magma:magma-api:0.1.0-SNAPSHOT"`.
  Для мода, который работает и без Magma Core, зависимость лучше объявлять как `compileOnly`.
- Состав артефакта: классы `io.github.magma.api.*`, `LICENSE` и `NOTICE` в `META-INF/`; зависимостей нет.
- Пример внешнего потребителя: `tools/consumer-check/`. Проверка подключения ещё не подтверждена в CI (см. `ROADMAP.md`).

Доступ к API — через `Magma` (см. раздел 0). Он работает и без Magma Core и не требует изменений `FabricLoader`.
Проверка доступности: `Magma.isAvailable()`.

## 3. Модуль отчётов (report)

Основной объект, который моды и инструменты читают после разрешения.

```java
// io.github.magma.api.report  (проект, не реализовано)
public interface MagmaLoader {
    static Optional<MagmaLoader> getInstance();          // empty вне Magma Core

    ResolutionReport getResolutionReport();              // доступен после resolve()
    Optional<ModDecision> getDecision(String modId);
    List<String> getAppliedPolicies();
}

public interface ResolutionReport {
    int schemaVersion();                                 // версия формата отчёта, независимая
    List<ModDecision> decisions();                       // по каждому кандидату
    List<OverrideRecord> overrides();                    // применённые переопределения
    Optional<FailureSummary> failure();                  // если решение не найдено
}

public record ModDecision(
        String modId,
        String version,
        Origin origin,
        Outcome outcome,                                 // SELECTED, REJECTED, DISABLED_BY_ENV, ...
        List<Reason> reasons) {}

public record Reason(String code, String message, String relatedModId) {}
```

Отчёт сериализуется в `magma-report.json` (см. `ROADMAP.md`, этап 3). Схема отчёта описывается отдельным
JSON Schema файлом, версия которого меняется независимо от версии загрузчика.

## 4. Модуль метаданных (metadata)

Magma-специфичные поля читаются из `custom` с префиксом `magma:`.

```json
{
  "schemaVersion": 1,
  "id": "example",
  "custom": {
    "magma:api": "0.1",
    "magma:conflicts-reason": {
      "example-other": "несовместимо с режимом X"
    }
  }
}
```

Правила:
- Отсутствие ключа — не ошибка; возвращается `Optional.empty()`.
- Неизвестные ключи `magma:*` игнорируются с предупреждением в отчёте, а не ошибкой.
- Значения читаются через существующий `CustomValue` (`ModMetadata.getCustomValue`). Новых форматов парсинга не вводится.

```java
public interface MagmaModMetadata {
    static Optional<MagmaModMetadata> of(ModContainer mod);
    Optional<String> apiVersion();                       // "magma:api"
    Map<String, String> conflictReasons();               // только описательные, не меняют решение
}
```

Поле `conflictReasons` — пока только текст для отчёта. Оно не превращается в правило, пока не принято
решение по `CONFLICTS` (см. `COMPATIBILITY.md`, раздел 3).

## 5. Модуль политик (policy)

Политика — это явное пользовательское решение, которое меняет результат разрешения. Политики задаются
пользователем, а не модом.

```json
// config/magma_policies.json  (проект)
{
  "policyVersion": 1,
  "policies": [
    {
      "type": "disable-conflict",
      "mod": "example-other",
      "against": "example",
      "reason": "пользователь подтвердил, что конфликт не воспроизводится"
    }
  ]
}
```

Допустимые типы на первом этапе (минимальный набор):
- `disable-conflict` — игнорировать объявленный `CONFLICTS` для конкретной пары;
- `downgrade-depends` — заменить `DEPENDS` на `SUGGESTS` для конкретной пары;
- `pin-version` — зафиксировать версию мода (только если она подходит по зависимостям).

Ограничения:
- Политика не может отключить `BREAKS` и не может ослабить `DEPENDS` без явного указания пары.
- Каждая применённая политика попадает в `ResolutionReport.overrides()` с её текстом.
- Моды не могут регистрировать политики через API. Только пользователь или сборка (modpack) через файл.

Мод может читать политики (`MagmaLoader.getAppliedPolicies()`), но не изменять их.

## 6. Модуль событий (event)

Реализовано. Один общий bus (`Magma.getEventBus()`) и изолированные шины через `MagmaEvents.createBus()`.

```java
MagmaSubscription sub = Magma.getEventBus().subscribe(LoaderReadyEvent.class, e -> { /* ... */ });
MagmaDispatchResult result = Magma.getEventBus().post(event);
sub.cancel();
```

Гарантии (проверены тестами, `DefaultMagmaEventBusTest`):
- порядок вызова — порядок подписки;
- сопоставление по точному классу события;
- исключение слушателя изолируется и попадает в `MagmaDispatchResult.getFailures()`; `Error` пробрасывается;
- снапшот на отправку: подписки во время отправки действуют со следующей отправки;
- отмена во время отправки пропускает ещё не вызванного слушателя;
- вложенность отправок ограничена 16 уровнями (`IllegalStateException`);
- потокобезопасность: `CopyOnWriteArrayList` на класс события.

Встроенное событие на этом этапе — `LoaderReadyEvent`, отправляется загрузчиком после `preLaunch`.

Проверено в настоящем клиенте (этап 5): событие доставлено ровно один раз, подписчик, зарегистрированный до
отправки, его получил, исключение одного слушателя не помешало следующему. Подробности и граница проверки —
`ARCHITECTURE.md`, раздел 9.2.
Entrypoint `magma:resolution` не вводится: мод ещё не может подписаться в момент разрешения (см. раздел 0, пункт 2).

Событие информационное: изменить решение разрешения из обработчика нельзя.

## 7. Что сознательно НЕ входит в API v0

- Изменение состава модов в рантайме (загрузка после `freeze()` запрещена upstream).
- Замена SAT-решателя или подключение внешнего решателя через API.
- Доступ к классам `impl`.
- Регистрация game provider модами.
- Сетевые функции и автообновление.
- Хранение состояния между запусками, кроме файлов в `config/` и отчёта.

## 8. Версионирование

- Версия Magma API: `magma:api` в метаданных мода, `MAJOR.MINOR`.
- v0.x — экспериментальная. Ломающие изменения допускаются с записью в CHANGELOG.
- `magma-api` не является Fabric-модом: у библиотеки нет `fabric.mod.json`, и загрузчик не регистрирует её как мод.
  Поэтому объявлять `magma-api` в `depends` или `suggests` бесполезно: запись никогда не выполнится, а `SUGGESTS`
  будет давать информационную строку при каждом запуске. Мод подключает API как `compileOnly` и проверяет
  `Magma.isAvailable()`. Такой мод работает и без Magma Core: загрузчик не падает без `magma-api` (`COMPATIBILITY.md`, раздел 5.4, S7-1).

## 9. Открытые вопросы

1. Нужен ли отдельный артефакт `magma-api`, или достаточно пакета внутри основного JAR? Отдельный артефакт
   удобнее для compile-only зависимостей.
2. Формат `magma-report.json`: одна версия схемы или отдельная для каждой секции?
3. Принимать ли `disable-conflict` в v0, если `CONFLICTS` сейчас не кодируется в SAT? Сначала нужно решение
   по R5 (`COMPATIBILITY.md`), иначе политика ничего не меняет.
