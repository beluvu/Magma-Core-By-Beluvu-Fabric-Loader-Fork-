# Dependency system

Статус: этап 4, реализация диагностики. Решения подтверждены владельцем проекта. Семантика SAT, `LATEST_VERSION` и формат метаданных не менялись.

Основано на чтении кода в `src/main/java/net/fabricmc/loader/impl/discovery/` и `.../impl/metadata/`, а также на тестах `ModResolverTest`.

## 1. Карта механизмов

| Механизм | Где | Что делает |
|---|---|---|
| Виды зависимостей | `api/metadata/ModDependency.java` (`Kind`) | 5 видов с флагами `positive` и `soft` |
| Ключи метаданных v1 | `impl/metadata/V1ModMetadataParser.java` | `depends`, `recommends`, `suggests`, `conflicts` → `CONFLICTS`, `breaks` → `BREAKS` |
| Ключи метаданных v0 | `impl/metadata/V0ModMetadataParser.java` | `requires` → `DEPENDS`, `conflicts` → `BREAKS` |
| Overrides зависимостей | `impl/metadata/DependencyOverrides.java` | ключ = имя вида (`Kind.parse`), операции REPLACE/ADD/REMOVE |
| Предварительная обработка | `ModResolver.findCompatibleSet` | для схемы < 2: положительная зависимость на мод, отключённый в этой среде, понижается до `SUGGESTS` |
| Предвыбор и builtin | `ModResolver.findCompatibleSet` | builtin-мод фиксируется; коллизия id с builtin → исключение |
| Кодирование в SAT | `ModSolver.setupSolver` → `generatePreselectConstraints`, `generateMainConstraints` | см. раздел 2 |
| Целевая функция | `ModSolver` | веса: greedy-моды отрицательные, optional-моды положительные, `AddModVar` положительные |
| Диагностика при провале | `ModSolver.solve` → `computeFailureCausesOptional`, `computeFix` | минимальные изменения набора (добавить/заменить/удалить) |
| Текст ошибок | `ResultAnalyzer.gatherErrors` | зависимости, которые участвовали в провале (`DEPENDS`, `BREAKS`) |
| Диагностика провала | `ResultAnalyzer.gatherSoftDiagnostics` | **новое**: `CONFLICTS`, `RECOMMENDS`, `SUGGESTS` при провале |
| Предупреждения успеха | `ResultAnalyzer.gatherWarnings` | `RECOMMENDS` и `CONFLICTS` при успешном разрешении |
| Информация успеха | `ResultAnalyzer.gatherSuggestions` | **новое**: `SUGGESTS` при успешном разрешении, уровень info |

## 2. Как работает кодирование

Для каждого вида зависимости `mod → dep` SAT-модель строит такие ограничения (только для обычного решения):

| Вид | Тип | Кодирование | Влияние на SAT |
|---|---|---|---|
| `DEPENDS` | жёсткий положительный | `mod → OR(подходящие версии dep)`; если подходящих нет, `mod = false` | есть |
| `RECOMMENDS` | мягкий положительный | `mod → OR(подходящие ∪ OptionalDepVar)` с весом; подходящие отфильтрованы до `IF_RECOMMENDED` и раньше | есть (мягкое, через вес) |
| `SUGGESTS` | мягкий положительный | **не кодируется**: в `switch` нет ветки, попадает в `default` | **нет** |
| `BREAKS` | жёсткий отрицательный | `mod → NOT(подходящие версии)` | есть |
| `CONFLICTS` | мягкий отрицательный | **не кодируется** (`case CONFLICTS`, ветка пустая) | **нет** |

Дополнительно:

- Уже выбранные моды (`uniqueSelectedMods`, builtin) проверяются в `generatePreselectConstraints`. `BREAKS` ставится как `setFalse`, `DEPENDS` как clause.
- Один мод на id: при нескольких вариантах `atMost(1)`. Корневой мод с `ALWAYS` форсируется `setTrue` или clause.
- Циклы `DEPENDS` разрешаются без спецкода через импликации. Покрыто `testCircular`.

## 3. Решения (подтверждены)

1. **`CONFLICTS` остаётся мягкой диагностикой.** Не добавляется в SAT как жёсткое ограничение. Семантика Fabric не меняется.
2. **Диагностика `CONFLICTS` и `RECOMMENDS` при провале разрешения** разрешена. Результат SAT-решения не меняется, добавляется только текст сообщения.
3. **`SUGGESTS` показываются как информационные рекомендации.** Не влияют на выбор модов или на успех загрузки.
4. **`LATEST_VERSION` остаётся равным 1.** Новая схема метаданных не вводится.

## 4. Что реализовано

### Провал разрешения

`ModResolver` добавляет к тексту ошибки блок `gatherSoftDiagnostics`. Блок выводится **только если есть что сообщить**. Иначе текст совпадает с прежним, что проверено регрессионным тестом.

Правила, по которым запись попадает в блок:

- `CONFLICTS`: выводится, если хотя бы один кандидат попадает в диапазон конфликта. Пара `mod conflicts with dep` показывает версии, которые реально конфликтуют. Непопадающие версии не выводятся.
- `RECOMMENDS` и `SUGGESTS`: выводятся, если ни один кандидат не удовлетворяет требованию. Причина (`missing`, `mismatch`, `envDisabled`) определяется так же, как в существующей диагностике.
- Кандидаты берутся из выбранных модов и из оставшихся кандидатов. Порядок детерминированный: сортировка по `ID_VERSION_COMPARATOR`.

Блок начинается с заголовка `resolution.diagnostics.header`:

> Additional dependency information (these entries do not block loading and did not cause this failure by themselves):

### Успешное разрешение

`gatherSuggestions` пишет в лог уровня info непринятые `SUGGESTS` (отсутствующие или не подходящие по версии). Выбор модов не меняется, предупреждения не появляются.

### Локализация

Новые ключи добавлены в базовый `Messages.properties`:

- `resolution.diagnostics.header`
- `resolution.suggests.envDisabled`, `.missing`, `.mismatch`, `.invalid`

Остальные локали получают эти строки через цепочку fallback `ResourceBundle` (ja_JP, ko_KR и т.д. → базовый файл). Переводы не добавлялись, потому что их нельзя проверить здесь. Существующие ключи и их формат не менялись. Апострофы в ключах с аргументами удвоены (`can''t`).

## 5. Тесты

Существующие тесты разрешения (`ModResolverTest`, 11 тестов до этапа 4):

- JiJ: `testIncompatibleJiJNotLoaded`, `testIncompatibleJiJFailure`, `testMultiVersionJiJ`, `testJiJOverrides`, `testOptionalJiJChangingModList`;
- дубликаты и override: `testDuplicateRootMods`, `testRootOverrides`, `testDuplicateRootModsOfDiffVers`, `testDuplicateRootModsOfDiffVersLowestCompat`, `testProvidedOverride`;
- зависимости: `testCircular` (цикл `DEPENDS`); `BREAKS` в `testMultiVersionJiJ` и `testDuplicateRootModsOfDiffVersLowestCompat`.

Добавлено на этапе 4, запуск через CI:

**Коммит `f737a84` (аудит):**

- `testConflictsDoesNotBlockLoading`: `CONFLICTS` не блокирует загрузку обеих сторон (требование 5);
- `testMultipleConflictsDoNotBlockLoading`: несколько `CONFLICTS` не блокируют загрузку;
- `testBreaksBlocksLoadingWhenOnlyMatchingVersionPresent`: `BREAKS` с диапазоном при единственной подходящей версии даёт провал (регрессия `BREAKS`);
- `testDependsVersionMismatchThrows`: `DEPENDS >=2.0.0` при установленной `1.0.0` даёт провал (регрессия `DEPENDS`);
- `testMissingDependencyThrows`: отсутствующая обязательная зависимость даёт провал (регрессия `DEPENDS`);
- `testConflictsAndBreaksOnSamePairDiffer`: на одной паре `CONFLICTS` загружает обе стороны, `BREAKS` даёт провал.

**Этот коммит (диагностика):**

- `testFailureReportsConflictingMod`: при провале `CONFLICTS` попадает в диагностику и называет обе стороны;
- `testFailureDoesNotReportNonMatchingConflict`: `CONFLICTS` с диапазоном, не попадающим в версию, не выводится;
- `testFailureReportsUnmetRecommendation`: нерешённый `RECOMMENDS` выводится при провале;
- `testFailureReportsUnmetSuggestion`: нерешённый `SUGGESTS` выводится при провале;
- `testDependsFailureMessageUnchangedWithoutSoftDeps`: регрессия `DEPENDS`: без мягких зависимостей блок не добавляется;
- `testSuggestsDoesNotChangeSolution`: `SUGGESTS` на отсутствующий мод и на мод с несовпадающей версией не меняют набор (требование 6).

## 6. Ограничения

1. **Диагностика при провале строится по кандидатам, а не по итоговому набору.** Мод может быть кандидатом, но не попасть в набор. Формулировки «конфликтует» и «присутствует» означают «доступен среди кандидатов».
2. **Тексты проверяются по английской локали.** Тест `testFailureDoesNotReportNonMatchingConflict` и остальные сравнивают с текстом из `Localization`, поэтому на JVM с другой локалью по умолчанию часть ожиданий может расходиться. CI работает в en-локали.
3. **Переводы новых ключей** отсутствуют, в других локалях выводится английский текст.
4. **`SUGGESTS` могут быть понижены из `DEPENDS`** для схемы < 2 (`ModResolver`, предварительная обработка). В диагностике такая зависимость выглядит как рекомендация. Это согласуется с текущим поведением загрузки.
5. **`computeFix` не проверяет предложенный набор повторно** (`TODO` в `ModSolver`). Это не меняется на этом этапе.
6. **Схема метаданных:** `LATEST_VERSION = 1`. Условие `getSchemaVersion() >= 2` в `ModResolver` никогда не выполняется.
7. Для `SUGGESTS` при успешном разрешении добавлен только лог уровня info. В UI или в отдельном файле это не выводится.

## 7. Отдельно: `CONFLICTS` и `BREAKS`

| | `BREAKS` | `CONFLICTS` |
|---|---|---|
| Источник в метаданных | v1 `breaks`; v0 `conflicts` | v1 `conflicts` |
| Флаги `Kind` | `positive=false`, `soft=false` | `positive=false`, `soft=true` |
| В SAT | да, жёсткое отрицательное | нет |
| При нарушении | разрешение не проходит, если конфликт неизбежен | предупреждение при успехе; диагностика при провале |
| Текст | `resolution.breaks.*` | `resolution.conflicts.*`: «While this won't prevent you from starting the game» |

Фактическая разница: `BREAKS` означает «эта пара не работает», `CONFLICTS` означает «эта пара может работать плохо, но запуск не блокируется». v0 `conflicts` при разборе становится `BREAKS`, то есть жёстким. Это совпадает с историческим смыслом v0.

## 8. Приоритеты и правила выбора (текущие)

- Корневые моды с `ALWAYS` загружаются обязательно.
- Greedy-моды (`ALWAYS`, `IF_POSSIBLE`) предпочитаются optional-модам.
- Среди вариантов одного id выбирается мод с более высоким приоритетом, который задаёт `ModPrioSorter`.
- Optional-моды (`IF_RECOMMENDED` и позже) включаются только в обычном решении и только если это не нарушает ограничения.
- Варианты `AddModVar` (предложения добавить мод) имеют положительный вес, то есть добавление штрафуется.

## 9. Циклические и невозможные решения

- Цикл `DEPENDS` разрешается естественно (`testCircular`).
- Невозможное решение (например, корневой мод требует отсутствующую зависимость) даёт `ModResolutionException`. Текст строит `ResultAnalyzer`, предложение по исправлению строит `computeFix`, мягкая диагностика добавляется в конец.
- Временной лимит решателя: `DEBUG_RESOLUTION_TIMEOUT`, по умолчанию 60 с. При превышении выбрасывается `ModResolutionException("Solving failed")`.
