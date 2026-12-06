/*
 * Copyright (c) the Magma Core contributors
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *     http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */

package net.fabricmc.loader.impl.magma;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.lang.reflect.Method;

import org.junit.jupiter.api.Assertions;
import org.junit.jupiter.api.Test;

/**
 * Regression test for stage 7: Fabric Loader must keep starting when the Magma API is absent from the classpath.
 * Before the fix, the bridge's Magma references failed with NoClassDefFoundError in FabricLoaderImpl.load().
 */
public class MagmaIntegrationTest {
	@Test
	public void loaderStartsWithoutMagmaApi() throws Exception {
		ClassLoader withoutMagma = new WithoutMagmaClassLoader(MagmaIntegrationTest.class.getClassLoader());

		// Precondition: the Magma API really is invisible to this loader.
		Assertions.assertThrows(ClassNotFoundException.class,
				() -> withoutMagma.loadClass("io.github.magma.api.Magma"));

		Class<?> integration = Class.forName(MagmaIntegration.class.getName(), true, withoutMagma);
		Assertions.assertNotSame(MagmaIntegration.class, integration);

		// Neither call may throw; the bridge reports that it is not installed.
		Method install = integration.getMethod("installBridge");
		Assertions.assertEquals(Boolean.FALSE, install.invoke(null));

		Method fire = integration.getMethod("fireLoaderReady");
		fire.invoke(null);
	}

	/**
	 * Loads the Magma bridge classes from their bytes and hides every {@code io.github.magma} class, which is
	 * what happens when the API jar is not on the classpath.
	 */
	private static final class WithoutMagmaClassLoader extends ClassLoader {
		WithoutMagmaClassLoader(ClassLoader parent) {
			super(parent);
		}

		@Override
		protected synchronized Class<?> loadClass(String name, boolean resolve) throws ClassNotFoundException {
			if (name.startsWith("io.github.magma.")) {
				throw new ClassNotFoundException(name);
			}

			if (name.startsWith("net.fabricmc.loader.impl.magma.")) {
				synchronized (getClassLoadingLock(name)) {
					Class<?> loaded = findLoadedClass(name);

					if (loaded == null) {
						loaded = define(name);
					}

					return loaded;
				}
			}

			return super.loadClass(name, resolve);
		}

		private Class<?> define(String name) throws ClassNotFoundException {
			String resource = name.replace('.', '/') + ".class";

			try (InputStream in = getParent().getResourceAsStream(resource)) {
				if (in == null) throw new ClassNotFoundException(name);

				ByteArrayOutputStream out = new ByteArrayOutputStream();
				byte[] buf = new byte[4096];
				int read;

				while ((read = in.read(buf)) != -1) {
					out.write(buf, 0, read);
				}

				byte[] bytes = out.toByteArray();
				return defineClass(name, bytes, 0, bytes.length);
			} catch (IOException e) {
				throw new ClassNotFoundException(name, e);
			}
		}
	}
}
