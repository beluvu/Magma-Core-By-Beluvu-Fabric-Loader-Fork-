# Загрузка модов в Magma Core

Описание основано на текущем коде (`FabricLoaderImpl.setup()`, `ModDiscoverer`, `ModResolver`).
Это поведение upstream, которое Magma Core сохраняет на этапе 2. Изменения помечены в разделе 8.

## 1. Обзор фаз

```
Knot.main
  └─ FabricLoaderImpl.load()
       └─ setup()
            1. discover   ModDiscoverer.discoverMods()
            2. resolve    ModResolver.resolve()
            3. dump       dumpModList(), dumpNonFabricMods()
            4. remap      RuntimeModRemapper.remap()      (только dev)
            5. order      Collections.shuffle()            (только dev, можно отключить)
            6. extract    copyToDir() -> .fabric/processedMods
            7. addMod     создание ModContainerImpl
       └─ finishModLoading()
            8. setupLanguageAdapters()
            9. setupMods()   -> ModInitializer / entrypoints
  └─ freeze()
```

Фаза 9 вызывает entrypoints; после `freeze()` новые моды загрузить нельзя (`IllegalStateException`).

## 2. Фаза 1: обнаружение (discovery)

`ModDiscoverer` собирает кандидатов из трёх источников, зарегистрированных в `FabricLoaderImpl.setup()`:

| Finder | Источник | Замечание |
|---|---|---|
| `ClasspathModCandidateFinder` | Classpath (включая dev-окружение) | Группы путей задаются `fabric.classPathGroups` |
| `DirectoryModCandidateFinder` | Каталог `mods/` в игровой директории | В dev включает runtime remapping |
| `ArgumentModCandidateFinder` | Аргументы запуска | Для явно переданных jar/каталогов |

Для каждого найденного пути:
- Каталог читается как мод, если содержит `fabric.mod.json`.
- Jar читается через `ModScanTask`. Вложенные jar (jar-in-jar) извлекаются рекурсивно;
  `jijDedupMap` защищает от повторного чтения одного и того же jar.
- Не-Fabric моды (без `fabric.mod.json`) не загружаются, но перечисляются в `dumpNonFabricMods`.
- Файлы, отключённые для текущей среды (client/server), собираются в `envDisabledMods`. Это нужно для
  смягчения зависимостей в фазе 2.

Отключённые моды: `findDisabledModIds()` читает системное свойство `fabric.debug.disableModIds` (список через запятую).

## 3. Метаданные

`ModMetadataParser` определяет `schemaVersion`:
- Читает поле первым, если оно первое в файле.
- Иначе ищет по всему файлу. Два разных значения — ошибка.
- Если поля нет, схема считается `0`.

Выбор парсера (`readModMetadata`): схема `0` → `V0ModMetadataParser`, схема `1` → `V1ModMetadataParser`
(`LATEST_VERSION = 1`). Схема больше последней поддерживаемой отклоняется с сообщением «newer schema version»;
схема вне диапазона — «Invalid/Unsupported schema version». Оба парсера производят общий `LoaderModMetadata`.

Переопределения (читаются один раз при старте):
- `DependencyOverrides` — файл `config/fabric_loader_dependencies.json`, поле `overrides`.
  Позволяет переопределить зависимости мода без правки его jar.
- `VersionOverrides` — переопределение версии мода для проверки зависимостей.
  Затронутые моды выводятся в лог (`Versions overridden for ...`).

## 4. Фаза 2: разрешение (resolution)

`ModResolver.findCompatibleSet()`:

1. Сортировка кандидатов и группировка по id (`ModPrioSorter`):
   корневые моды выше вложенных, затем id, версия, вложенность, родитель; затем эвристика «новее версия».
2. Смягчение для схем 0 и 1: положительная зависимость на мод, который отключён для среды
   и подходит по версии, становится `SUGGESTS`.
3. Предвыбор встроенных модов (`isBuiltin`). Если id встроенного мода совпадает с другим модом —
   `ModResolutionException`.
4. `ModSolver.solve()` строит SAT-формулу (sat4j) и ищет решение, максимизирующее приоритеты.
   - Жёсткие: `DEPENDS`, `BREAKS`.
   - Мягкие: `RECOMMENDS`, `SUGGESTS` (включаются, если доступны).
   - `CONFLICTS` в формуле не кодируется (см. раздел 7).
   - Таймаут: 60 с, `fabric.debug.resolutionTimeout`.
5. При неудаче `ResultAnalyzer` формирует объяснение и предложение исправления:
   добавить, удалить или заменить моды. Это выводится в лог и в окно ошибки.

Ошибка решения завершает запуск через `FormattedException` с ключом `exception.incompatible`.

## 5. Фазы 4–7: подготовка к запуску

- **Remap (4).** Выполняется только когда `remapRegularMods` (dev) и задано `fabric.remapClasspathFile`.
  Иначе выводится предупреждение, что ремаппинг отключён. Результат пишется в `.fabric/processedMods`.
- **Shuffle (5).** В dev порядок модов перемешивается, чтобы выявлять зависимость от порядка.
  Отключается `fabric.debug.disableModShuffle`. Для отладки `fabric.debug.loadLate` переносит моды в конец.
- **Extract (6).** Моды без пути на диске (например, вложенные) копируются в `.fabric/processedMods`.
- **addMod (7).** Создаётся `ModContainerImpl`. Встроенные моды пропускают извлечение.

Каталог кэша: `<gameDir>/.fabric/` (`CACHE_DIR_NAME`), обработанные моды в `processedMods`,
временные файлы в `tmp`.

## 6. Фазы 8–9: инициализация

- `setupLanguageAdapters()` регистрирует языковые адаптеры (например, Java по умолчанию через
  `DefaultLanguageAdapter`). Мод может задать другой адаптер в метаданных.
- `setupMods()` вызывает entrypoints. Порядок — порядок `modCandidates` после решения.
- Entrypoints хранятся в `EntrypointStorage`. Два типа записей: `NewEntry` (с адаптером) и `OldEntry`
  (устаревший путь, с `RETURN_NULL` при отсутствующем суперклассе).
- Ключи: `main`, `client`, `server`, `preLaunch`, а также пользовательские ключи мода.
- Ошибка в одном моде при инициализации (`RuntimeException`) прерывает запуск и указывает мод и его origin.

## 7. Что известно о поведении (проверено по коду)

| Наблюдение | Где | Последствие |
|---|---|---|
| `CONFLICTS` не кодируется в SAT | `ModSolver`, ветка `case CONFLICTS` с `TODO` | Мод с конфликтом может быть выбран; конфликт видно только при провале решения |
| В dev порядок модов случайный | `Collections.shuffle` | Воспроизводимость требует `fabric.debug.disableModShuffle` |
| Не-Fabric моды не загружаются | `ModDiscoverer.nonFabricMods` | Они только перечисляются в логе |
| Таймаут SAT — ошибка | `ModResolver` ловит `TimeoutException` как `ModResolutionException` | Нет частичного результата; это точка улучшения (раздел 8) |
| `freeze()` необратим | `FabricLoaderImpl` | Поздняя загрузка модов невозможна |

## 8. Точки изменения в Magma Core

Все изменения этого раздела — план, не реализация. Ни одно не меняет поведение без явного решения.

1. **Отчёт о разрешении.** `magma-report.json` в игровом каталоге: выбранные, отброшенные моды
   с причинами, применённые переопределения. Источник данных уже есть в `ResultAnalyzer` и `Explanation`.
   Изменение формата вывода, не решения.
2. **Кодирование `CONFLICTS`.** Требует отдельного решения, так как изменит результат разрешения
   для существующих модов. Сначала — только предупреждение в отчёте, затем — опциональное жёсткое
   правило через политику.
3. **Политика пользователя.** Расширение `fabric_loader_dependencies.json` (см. `ARCHITECTURE.md`, раздел 6).
4. **Частичный результат при таймауте.** Вместо падения — отчёт и предложение отключить мод.
5. **Детерминированный порядок в dev.** Опция, включающая фиксированный порядок по умолчанию.

## 9. Инварианты, которые нельзя нарушить

- Один вызов `load()`; `freeze()` необратим.
- Все моды проходят одно и то же разрешение.
- Порядок `modCandidates` после решения — порядок инициализации. Его изменение влияет на совместимость.
- Пакеты `net.fabricmc.*` и поведение `KnotClassDelegate` сохраняются.
