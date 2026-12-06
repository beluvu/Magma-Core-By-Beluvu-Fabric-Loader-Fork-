# Архитектура Magma Core

Документ описывает архитектуру Magma Core на базе аудита кода Fabric Loader (база `cb9523b`,
версия upstream `0.20.1`). Ссылки на файлы относятся к текущему коду ветки `magma/stage2-architecture`.

Статус: проектный документ этапа 2. Код Magma-специфичной функциональности на этом этапе не пишется.

## 1. Цели архитектуры

1. Сохранить совместимость с существующими Fabric-модами (см. `COMPATIBILITY.md`).
2. Вынести Magma-специфичную логику за явные точки расширения, а не в общий код.
3. Сделать решения о загрузке объяснимыми: каждое включение, исключение или конфликт должно сопровождаться
   отчётом, пригодным для пользователя и для разработчика мода.
4. Не зависеть от версии Minecraft на уровне ядра: всё version-specific остаётся в слое игрового провайдера.

## 2. Слои системы

Загрузка делится на слои снизу вверх. Слой может знать только о слоях ниже себя.

| Слой | Ключевые классы | Роль |
|---|---|---|
| Launch | `loader/impl/launch/knot/Knot`, `KnotClassLoader`, `KnotClassDelegate`, `FabricMixinBootstrap`, `FabricLauncherBase` | Точка входа JVM, изолированный загрузчик классов, инициализация Mixin, мост к launcher |
| Game provider | `loader/impl/game/GameProvider`, `GameProviderHelper`, `LibClassifier`, `game/minecraft/*`, `game/minecraft/patch/*` | Знает, какая игра запускается: находит jar, версию, библиотеки, применяет патчи |
| Discovery | `loader/impl/discovery/ModDiscoverer`, `*ModCandidateFinder`, `ModCandidateImpl`, `BuiltinMetadataWrapper` | Находит кандидатов модов: classpath, каталог `mods/`, аргументы запуска, jar-in-jar |
| Metadata | `loader/impl/metadata/ModMetadataParser`, `V0ModMetadataParser`, `V1ModMetadataParser`, `DependencyOverrides`, `VersionOverrides` | Читает `fabric.mod.json` схем 0 и 1 (`LATEST_VERSION = 1`) и применяет пользовательские переопределения |
| Resolution | `loader/impl/discovery/ModResolver`, `ModSolver`, `ModPrioSorter`, `ResultAnalyzer`, `Explanation` | Выбирает совместимое подмножество модов через SAT-решатель (sat4j) |
| Runtime | `loader/impl/FabricLoaderImpl`, `ModContainerImpl`, `entrypoint/EntrypointStorage`, `ObjectShareImpl`, `LazyMappingResolver` | Загружает моды, вызывает entrypoints, хранит состояние |
| Public API | `loader/api/*`, `api/*` (пакеты `net.fabricmc.loader.api`, `net.fabricmc.api`) | Интерфейсы, которые используют моды |
| Legacy compat | `src/main/legacyJava/net/fabricmc/loader/{launch,language,api}` | Старые пакеты, на которые ещё ссылаются моды; сохраняются |
| Magma API | `magma-api/` (`io.github.magma.api`), мост `net/fabricmc/loader/impl/magma/MagmaBridge.java` | Отдельный модуль без зависимостей; мост связывает его с `FabricLoaderImpl` (этап 3) |

Вспомогательные подсистемы:
- `loader/impl/launch/knot/MixinServiceKnot` и `util/mappings/*`: интеграция Mixin и маппингов.
- `loader/impl/transformer/*`: удаление классов, не нужных данной среде (client/server).
- `loader/impl/gui/*`: Swing-окно ошибок и статусов, используется при сбоях загрузки.
- `loader/impl/lib/gson/JsonReader`: вендорённый парсер JSON, используется в метаданных.

## 3. Внешние зависимости и их роль

| Компонент | Роль | Стратегия для Magma |
|---|---|---|
| Sponge Mixin | Модификация байткода, обязательна для модов | Не меняем. Версия фиксируется через `mixin_version` |
| Tiny Remapper | Ремаппинг модов в dev-среде | Не меняем на этапе 2 |
| Class Tweaker | Access wideners | Не меняем |
| Mapping IO | Чтение маппингов | Не меняем |
| sat4j | SAT-решатель разрешения зависимостей | Сохраняем как основу, см. раздел 6 |
| ASM | Работа с байткодом | Версия зафиксирована в `gradle.properties` |

Упрощение: Magma не вводит новых библиотек без отдельного решения, фиксируемого в `ROADMAP.md`.

## 4. Жизненный цикл загрузки (кратко)

Подробно: `MOD_LOADING.md`.

```
Knot.main -> FabricLoaderImpl.load()
  -> setup()
       discover   (ModDiscoverer + CandidateFinders)
       resolve    (ModResolver -> ModSolver/SAT)
       remap      (только dev: RuntimeModRemapper)
       extract    (вложенные jar -> .fabric/processedMods)
       addMod     (ModContainerImpl)
  -> finishModLoading()
       setupLanguageAdapters()
       setupMods()        -> ModInitializer, entrypoints
  -> freeze()
```

Ключевые инварианты:
- `FabricLoaderImpl.load()` нельзя вызвать дважды или после `freeze()`.
- Все моды проходят через один и тот же `ModResolver.resolve`: исключений для «особых» модов нет,
  кроме встроенных (`isBuiltin()`), которые предзаполняют выбор.

## 5. Точки расширения Magma Core

Таблица определяет места, где Magma может добавлять функциональность без изменения поведения Fabric.

| Точка | Где | Что можно сделать | Риск |
|---|---|---|---|
| Candidate finder | `ModDiscoverer.addCandidateFinder` | Добавить источники модов (например, Magma-каталог) | Низкий: поиск не меняет решение |
| Метаданные | `ModMetadataParser` (ветвление по `schemaVersion`) | Новый блок, например `magma` в `custom`, или отдельный файл `magma.mod.json` | Низкий при условии игнорирования неизвестного |
| Переопределения | `DependencyOverrides`, `VersionOverrides` | Расширить формат через поле `overrides` с версией схемы | Средний: пользовательский файл |
| Resolution report | `ResultAnalyzer`, `Explanation` | Структурированный JSON-отчёт вместо строк лога | Низкий: только вывод |
| Entrypoints | `EntrypointStorage` | Новые ключи entrypoint для Magma-модов | Средний: требует отдельной ветки обработки |
| Lifecycle hooks | `FabricLoaderImpl.finishModLoading`, `setupMods` | Дополнительные события после загрузки | Средний |
| Service registry | `ObjectShareImpl` | Оформить как API регистрации сервисов | Низкий |
| Game provider | `GameProvider` | Поддержка новых версий игры через отдельный провайдер | Высокий: зависит от версии MC |

Что НЕ является точкой расширения на этом этапе:
- Классы `net.fabricmc.*` в `loader/api` и `api/`: мод, скомпилированный под Fabric, ссылается на них напрямую.
- Логика SAT-кодирования в `ModSolver`: изменения меняют результат разрешения для всех модов.
- `KnotClassDelegate`: изоляция классов влияет на безопасность и на поведение модов.

## 6. Управление зависимостями и конфликтами

### 6.1 Текущая модель (upstream)

- Пять видов связей (`ModDependency.Kind`): `DEPENDS`, `RECOMMENDS`, `SUGGESTS`, `CONFLICTS`, `BREAKS`.
  Положительные связи: `DEPENDS`, `RECOMMENDS`, `SUGGESTS`. Мягкие (`isSoft`): `RECOMMENDS`, `SUGGESTS`, `CONFLICTS`. Жёсткая негативная связь: `BREAKS` (`positive=false`, `soft=false`).
- Версии описываются предикатами (`VersionPredicate`, `VersionInterval`, `SemanticVersion`).
- `ModPrioSorter` задаёт порядок кандидатов: корневые моды, затем id, версия, вложенность, родитель,
  затем лучшее усилие по «самым новым» парам id:version. Порядок используется как приоритет SAT.
- `ModSolver` строит SAT-формулу. Жёсткие ограничения: `DEPENDS` (положительная связь) и `BREAKS`
  (негативная жёсткая связь). Мягкие связи (`RECOMMENDS`, `SUGGESTS`) кодируются с весами по приоритету.
  `CONFLICTS` в кодировании **не учитывается**: в `ModSolver` ветка помечена `TODO: soft negative dep?`
  и пуста. Конфликт проверяется только в `ResultAnalyzer` для объяснения уже проваленного решения.
  Таймаут 60 с (`fabric.debug.resolutionTimeout`).
- При ошибке `ResultAnalyzer` формирует объяснение: непосредственная причина, полная причина и предлагаемое
  исправление (добавить, удалить или заменить моды).
- Встроенные моды (`isBuiltin`) предзаполняют выбор; конфликт id с встроенным модом — ошибка.
- Для схем 0 и 1 действует смягчение: зависимость на мод, отключённый для текущей среды, превращается
  в `SUGGESTS`. Это компенсирует старые метаданные.

### 6.2 Целевая архитектура Magma

Принцип: решение остаётся за SAT-решателем, а Magma добавляет объяснимость и управляемые исключения.

Компоненты:
1. **Resolution report (`magma-report.json`).** Сериализация `ResultAnalyzer`/`Explanation`
   в структурированный документ с полями: кандидаты, выбранные моды, отброшенные моды с причиной,
   применённые переопределения, предложенное исправление. Пишется в игровой каталог при каждом запуске.
2. **Policy слой.** Пользовательский файл политики (расширение `fabric_loader_dependencies.json`)
   может: отключить конкретный `CONFLICTS`/`BREAKS` с явным указанием причины, заменить `DEPENDS` на
   `SUGGESTS`, зафиксировать версию. Каждое применённое правило попадает в отчёт.
3. **Реестр известных конфликтов (опционально, позже).** Данные, а не код: список пар модов с
   диапазонами версий и ссылкой на источник. Используется только для подсказок пользователю, а не для
   изменения решения. Автоматическое применение таких правил запрещено без явного согласия пользователя.
4. **Таймаут и деградация.** При таймауте SAT Magma выводит отчёт о частичном решении и предлагает
   отключить мод, а не падает без объяснения.

Ограничения:
- Любое изменение решения, не предусмотренное метаданными мода, должно быть видно в отчёте.
- Новые правила не могут ослаблять жёсткие `DEPENDS` без явного пользовательского действия.
- Существующие переопределения upstream (`fabric_loader_dependencies.json`) поддерживаются без изменений.

## 7. Что сохраняется без изменений

- Пакеты `net.fabricmc.*` и все публичные классы в `loader/api`, `api`, `legacyJava`.
- Формат `fabric.mod.json` схем 0 и 1 и механизм `schemaVersion`. Файлы с более новой схемой отклоняются с понятной ошибкой.
- Механизм entrypoints (`main`, `client`, `server`, `preLaunch`) и их порядок.
- Механизм изоляции классов (`KnotClassLoader`, `KnotClassDelegate`).
- Лицензия Apache 2.0, копирайты и заголовки в исходниках.

## 8. Открытые архитектурные вопросы

1. Нужен ли отдельный `magma.mod.json` или расширение `fabric.mod.json` через `custom`? См. `COMPATIBILITY.md`.
2. Когда Magma меняет имя версии в `fabric.mod.json` (сейчас `0.20.1`)? Это влияет на проверки модов.
3. Поддерживать ли Minecraft 26.2 как отдельный game provider или через существующий? Не проверено.
4. Оставляем ли Swing GUI в Magma? Он не влияет на совместимость, но требует решения по безопасности.

## 9. Magma API и точки интеграции (этап 3)

Модуль `magma-api` — отдельный Gradle-подпроект (Java 8, без зависимостей). Загрузчик подключает его
через `implementation project(':magma-api')` и включает его классы в итоговый jar (`fatJar`), как уже
сделано для `:minecraft`.

Точки интеграции в существующем коде — ровно три, все аддитивные:

| Место | Изменение | Почему безопасно |
|---|---|---|
| `FabricLoaderImpl.load()` | вызов `MagmaBridge.install()` в начале | установка идемпотентна; ничего не меняет в discovery и resolution |
| `Knot`, после успешного `preLaunch` | вызов `MagmaBridge.fireLoaderReady()` | выполняется только при успешном `preLaunch`; ошибки слушателей изолированы шиной |
| `build.gradle`, `settings.gradle` | подпроект и зависимость | новый модуль, существующие задачи не меняются |

Мост (`MagmaBridge`) не хранит состояние: каждый запрос читает `FabricLoaderImpl` в момент вызова.
Логика загрузки модов, SAT-решение, изоляция классов и пакеты `net.fabricmc.*` не изменены.

Особенности лицензирования: `magma-api` — новый код с собственным заголовком (`magma-api/HEADER`), он не
приписан FabricMC. `MagmaBridge` тоже новый и исключён из проверки заголовка `HEADER` корня (см. `build.gradle`).
