# Magma API: руководство по использованию

Все примеры проверены: компилировались против `magma-api` с `--release 8` и запускались в двух режимах
(без загрузчика и с установленным провайдером). Интеграция в полный загрузчик (`fabric.mod.json` +
`preLaunch`) описана ниже, но в этом окружении **не запускалась** (полная сборка невозможна, см. `ROADMAP.md`).

## 1. Подключение

Зависимость на `magma-api` нужна только для компиляции. Мод должен работать и без Magma Core.

```groovy
// build.gradle мода (пример, артефакт пока не опубликован во внешний репозиторий)
dependencies {
	compileOnly "io.github.magma:magma-api:0.20.1-magma.1"
}
```

Пока артефакт не опубликован, его можно собрать локально: `./gradlew :magma-api:publishToMavenLocal`.

В `fabric.mod.json` мода можно объявить зависимость как необязательную:

```json
"suggests": { "magma-api": "*" }
```

## 2. Проверка, что мы на Magma Core

Всегда сначала проверяйте доступность. Без проверки методы, требующие загрузчика, бросают исключение.

```java
import io.github.magma.api.Magma;

if (Magma.isAvailable()) {
	// работаем с возможностями Magma Core
} else {
	// Fabric Loader или обычный JVM: деградируем
}
```

| Метод | На Magma Core | Без Magma Core |
|---|---|---|
| `Magma.isAvailable()` | `true` | `false` |
| `Magma.getModInfo(id)` | информация или `empty` | `empty` |
| `Magma.getMods()` | список загруженных модов | пустой список |
| `Magma.getEnvironment()` | окружение | `IllegalStateException` |
| `Magma.getLogger(name)` | пишет в лог загрузчика | пишет в `java.util.logging` |
| `Magma.getEventBus()` | работает | работает |

## 3. Информация о модах

```java
import java.util.Optional;

import io.github.magma.api.Magma;
import io.github.magma.api.MagmaModInfo;

Optional<MagmaModInfo> info = Magma.getModInfo("example");
info.ifPresent(i -> System.out.println(i.getName() + " " + i.getVersion()));

for (MagmaModInfo mod : Magma.getMods()) {
	System.out.println(mod); // формат: id@version
}
```

`MagmaModInfo` неизменяемый. Равенство определяется парой `id` и `version`.

## 4. Окружение

```java
import io.github.magma.api.Magma;
import io.github.magma.api.MagmaEnvironment;

if (Magma.isAvailable()) {
	MagmaEnvironment env = Magma.getEnvironment();

	if (env.getType() == MagmaEnvironment.Type.CLIENT) {
		// клиентская сторона
	}

	if (env.isDevelopment()) {
		// запуск из среды разработки
	}

	System.out.println("loader " + env.getLoaderVersion() + " at " + env.getGameDirectory());
}
```

`MagmaEnvironment.Type` — собственный enum Magma, а не `net.fabricmc.api.EnvType`. Мод, которому нужны
именно Fabric-типы, использует Fabric API как раньше.

## 5. Логирование

```java
import io.github.magma.api.Magma;
import io.github.magma.api.MagmaLogger;

MagmaLogger log = Magma.getLogger("example");

log.info("started with %d listener(s)", 1);
log.warn("config value %s is deprecated", "old-key");
log.error("failed to load %s", "resource");
log.error("unexpected failure", new IllegalStateException("details"));
```

Сообщения форматируются через `String.format`. Если аргументов нет, строка выводится как есть, поэтому
символ `%` в тексте без аргументов безопасен.

## 6. События

### 6.1 Подписка и отправка

```java
import io.github.magma.api.Magma;
import io.github.magma.api.MagmaDispatchResult;
import io.github.magma.api.MagmaEvent;
import io.github.magma.api.MagmaSubscription;

final class SpawnEvent implements MagmaEvent {
	final String world;

	SpawnEvent(String world) {
		this.world = world;
	}
}

MagmaSubscription sub = Magma.getEventBus().subscribe(SpawnEvent.class, e ->
		System.out.println("spawn in " + e.world));

MagmaDispatchResult result = Magma.getEventBus().post(new SpawnEvent("overworld"));
System.out.println(result.getDelivered() + " delivered, " + result.getFailures().size() + " failed");

sub.cancel(); // снять подписку; повторный вызов безопасен
```

Правила, которые стоит знать:
- Слушатели вызываются в порядке подписки.
- События сопоставляются по **точному классу**. Слушатель `BaseEvent` не получит `DerivedEvent`.
- Исключение слушателя не останавливает остальных. Оно попадает в `getFailures()` и пишется в лог.
- `Error` (например, `AssertionError`) не перехватывается и пробрасывается наружу.
- Подписка, сделанная во время отправки, начнёт работать со следующей отправки.
- Отмена во время отправки пропускает слушателя, если он ещё не был вызван.
- Вложенная отправка допустима, но глубина ограничена 16 уровнями. Глубже — `IllegalStateException`.

### 6.2 Изолированная шина

Для тестов или компонентов, которые не должны получать чужие события:

```java
import io.github.magma.api.MagmaEventBus;
import io.github.magma.api.MagmaEvents;

MagmaEventBus isolated = MagmaEvents.createBus();
```

### 6.3 Встроенное событие `LoaderReadyEvent`

Загрузчик отправляет `LoaderReadyEvent` один раз: после всех `preLaunch`-точек и до запуска игры.
Событие содержит снимок загруженных модов.

Чтобы его получить, подпишитесь в `preLaunch`. Подписка позже не сработает: событие уже отправлено.

```java
import net.fabricmc.loader.api.entrypoint.PreLaunchEntrypoint;

import io.github.magma.api.Magma;
import io.github.magma.api.event.LoaderReadyEvent;

public final class ExampleModInit implements PreLaunchEntrypoint {
	@Override
	public void onPreLaunch() {
		Magma.getEventBus().subscribe(LoaderReadyEvent.class, e ->
				System.out.println("loaded mods: " + e.getMods()));
	}
}
```

Регистрация в `fabric.mod.json`:

```json
"entrypoints": {
	"preLaunch": [ "com.example.ExampleModInit" ]
}
```

Не используйте `preLaunch` для событий, которые должны прийти раньше: до `preLaunch` мод ещё не выполняет
свой код, и такие события пока не отправляются.

## 7. Полный пример: мод с проверкой и деградацией

```java
import io.github.magma.api.Magma;
import io.github.magma.api.MagmaLogger;

public final class ExampleMod {
	private static final MagmaLogger LOG = Magma.getLogger("example");

	public static void setup() {
		if (!Magma.isAvailable()) {
			LOG.info("Magma Core not found; running without extended features");
			return;
		}

		Magma.getModInfo("other-mod").ifPresent(other ->
				LOG.info("found %s@%s", other.getId(), other.getVersion()));
	}
}
```

## 8. Чего API пока не умеет

- Отчёт о разрешении зависимостей (`ResolutionReport`) и политики пользователя: это этап 3 и 5 (`ROADMAP.md`).
- Изменение состава модов во время работы: загрузка после `freeze()` запрещена upstream.
- Доступ к внутренним классам `net.fabricmc.loader.impl.*`: они не являются контрактом.
- Событие «ресурсы загружены» или любые события Minecraft: нет безопасной точки интеграции, поэтому не добавлены.
