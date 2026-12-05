# Дизайн Magma API

Проектный документ. Ни один из перечисленных ниже классов на этом этапе не реализован.
Цель: дать модам Magma-специфичные возможности, не меняя поведение Fabric API и не расширяя
`net.fabricmc.*`.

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
- Подпакеты: `io.github.magma.api.report`, `io.github.magma.api.policy`, `io.github.magma.api.metadata`,
  `io.github.magma.api.event`.
- Артефакт API отдельный (`magma-api`), чтобы мод мог зависеть только от него. Для compile-only зависимости
  достаточно API-артефакта; реализация поставляется загрузчиком.

Точки входа не добавляются в `FabricLoader`. Доступ идёт через `MagmaLoader.getInstance()`,
который возвращает `Optional.empty()` в обычном Fabric Loader. Так мод может проверить наличие.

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

Один тип события, без общей шины.

```java
public interface ResolutionListener {
    default void onResolved(ResolutionReport report) {}  // после resolve(), до addMod()
}
```

Регистрация через entrypoint `magma:resolution` (новый ключ). Ключ объявляется в `fabric.mod.json` в `entrypoints`.
Обработка такая же, как у обычных entrypoints (`EntrypointStorage`), поэтому существующий механизм не меняется.

Событие только информационное. Изменить решение в обработчике нельзя.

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
- Мод, требующий `magma:api`, должен объявить зависимость `magma-api` с диапазоном версий.
  Если загрузчик не Magma Core, зависимость на `magma-api` не выполняется, и мод должен сам проверить
  `MagmaLoader.getInstance()`. Поэтому такие моды объявляют `magma-api` как `SUGGESTS`, а не `DEPENDS`.

## 9. Открытые вопросы

1. Нужен ли отдельный артефакт `magma-api`, или достаточно пакета внутри основного JAR? Отдельный артефакт
   удобнее для compile-only зависимостей.
2. Формат `magma-report.json`: одна версия схемы или отдельная для каждой секции?
3. Принимать ли `disable-conflict` в v0, если `CONFLICTS` сейчас не кодируется в SAT? Сначала нужно решение
   по R5 (`COMPATIBILITY.md`), иначе политика ничего не меняет.
