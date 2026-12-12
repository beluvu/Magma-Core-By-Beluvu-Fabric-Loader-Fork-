# Magma Core 0.20.1-magma.2

Клиентская сборка Beluvu для 22 стабильных выпусков Minecraft с 1.20.2 по 26.3. Один JAR хранит исходный загрузчик из [0.20.1-magma.1](https://github.com/beluvu/Magma-Core-By-Beluvu-Fabric-Loader-Fork-/releases/tag/v0.20.1-magma.1) и дополнительную точку входа MagmaClient. Идентификатор Fabric внутри загрузчика сохранён для проверки зависимостей.

| Версии | Java | Таблицы имён |
| --- | --- | --- |
| 1.20.2–1.20.4 | 17 | Intermediary |
| 1.20.5–1.21.11 | 21 | Intermediary |
| 26.1–26.3 | 25 | Официальные имена |

Для сборки нужны Python 3, JDK 17+ и стандартный magma-core-0.20.1.jar из релиза magma.1. Запусти из корня репозитория

    python launcher/build_profiles.py magma-core-0.20.1.jar dist

Скрипт сверяет SHA-256 исходного JAR и создаёт в dist новый JAR, matrix.json и 22 клиентских профиля. При обновлении дистрибутива перенеси их в agent/magma лаунчера и сверь контрольную сумму в beluvu/magma.py. Версии Java взяты из манифеста Mojang, список библиотек и параметры JVM из Fabric Meta для 0.20.1. Поле mapping добавлено только для тех версий, которые используют Intermediary.

В режиме `-Dmagma.checkOnly=true` новая точка входа проверяет Java, наличие таблиц имён и доступность Magma API, Knot, ASM и Mixin. Проверка не запускает клиент. Совместимость с конкретными модами требует отдельного теста в игре.
