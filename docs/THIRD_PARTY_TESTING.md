# Тестирование сторонних модов (этап 8a)

Все версии ниже закреплены в `minecraft/minecraft-test/build.gradle` и проверены в CI. Совместимость заявляется
только для модов из таблицы «Прошли проверку».

## Окружение

| Параметр | Значение |
|---|---|
| Minecraft | 1.20.2 (`minecraft-test`) |
| Fabric API | 0.89.3+1.20.2 (закреплён в `build.gradle`) |
| Java (клиент) | 25 (`client_test`, `upstream_compare`) |
| Java (сборка и unit-тесты) | 21 и 25 (`build`) |
| Upstream Fabric Loader | `cb9523bc29ef775c50b6aef5e43bc56927cd8e67` (база форка) |

## Прошли проверку

| Мод | Версия | Лицензия (источник) | Minecraft-диапазон (`fabric.mod.json`) | Категория |
|---|---|---|---|---|
| Mod Menu (`com.terraformersmc:modmenu`) | 7.2.2 | MIT (страница репозитория и `fabric.mod.json`) | `>=1.19.4-` | обычный мод с зависимостями от Fabric API (4 модуля) и `fabricloader` |
| fabric-language-kotlin (`net.fabricmc:fabric-language-kotlin`) | 1.10.20+kotlin.1.9.24 | Apache-2.0 (страница репозитория и `fabric.mod.json`) | не указан; `fabricloader >=0.14.24` | мод со встроенными библиотеками (11 вложенных jar Kotlin) |

Проверки для каждого мода (`ThirdPartyCheck`, строка лога `THIRD_PARTY: <id>@<версия> PASSED`):
- мод загружен под своим id;
- версия совпадает с закреплённой;
- лицензия совпадает с ожидаемой;
- все перечисленные зависимости загружены;
- зарегистрирован ожидаемый entrypoint (`modmenu` у Mod Menu).

Дополнительно: `tools/check-third-party.sh` требует строку PASSED для каждого мода и падает при
`NoClassDefFoundError`, `Incompatible mods found` или `Could not execute entrypoint` в логе.

## Сравнение с upstream Fabric Loader

Job `upstream_compare` запускает тот же клиент на upstream `cb9523b` с теми же модами и тем же проверочным
классом (он использует только API Fabric Loader). `tools/compare-upstream.sh` сравнивает списки модов из блока
`Loading N mods:` обоих логов.

Результат CI (run `47642499160`, коммит `e053c46`):
- Magma Core: 106 модов, Upstream: 106 модов, наборы идентичны (`MOD_SETS_IDENTICAL`).
- Оба загрузчика: `THIRD_PARTY ... PASSED` для обоих модов.

## Найдено по ходу

- `fabric-language-kotlin` встраивает 11 библиотек Kotlin как вложенные моды (`|--` в списке). Поэтому в
  `Loading N mods` их 13 добавочных записей: 93 + Mod Menu + fabric-language-kotlin + 11 вложенных = 106.
  Magma Core видит тот же набор (`Magma.getMods()`), расхождения нет.

## Не проверено (и не заявляется)

- **Cloth Config:** не включён. Лицензия не подтверждена (страница `LICENSE.md` не прочитана). Требование проекта:
  не включать моды с неясными условиями распространения.
- **Категория «mixin»:** не покрыта сторонним модом. Mixin в клиенте работает через Fabric API и тестовый мод.
  Lithium и Sodium не включены: LGPL-3.0, по решению владельца проекта mixin-мод не добавляется.
- **Категория «optional-зависимости»:** не покрыта. Ни один из двух модов не объявляет optional-зависимостей,
  которые можно было бы проверить.
- **Minecraft 26.2 и серверное окружение:** не проверялись (это отдельные этапы).
- **Dev-запуск `runClient`:** не проверялся; проверки выполнены только в production-запуске клиента.
- **Количество сторонних модов:** два. Это не корпус, а два мода с конкретными сценариями.
