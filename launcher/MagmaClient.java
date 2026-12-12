// SPDX-License-Identifier: Apache-2.0
package io.github.magma.launch;

import java.io.IOException;
import java.io.InputStream;
import java.util.Properties;
import net.fabricmc.loader.impl.launch.knot.KnotClient;

/** Validates the selected distribution before Knot starts scanning mods or remapping the game. */
public final class MagmaClient {
    private MagmaClient() { }

    public static void main(String[] args) throws IOException, ClassNotFoundException {
        String game = System.getProperty("magma.minecraft", "");
        Properties versions = new Properties();
        try (InputStream input = MagmaClient.class.getResourceAsStream("/magma-versions.properties")) {
            if (input == null) throw new IOException("Missing Magma Core version table");
            versions.load(input);
        }
        String profile = versions.getProperty(game);
        if (profile == null) throw new IllegalArgumentException("Unsupported Magma Core game version: " + game);
        String[] parts = profile.split(",");
        int required = Integer.parseInt(parts[0]);
        if (Runtime.version().feature() < required) {
            throw new IllegalStateException("Minecraft " + game + " requires Java " + required + " or newer");
        }
        ClassLoader loader = MagmaClient.class.getClassLoader();
        boolean mappings = loader.getResource("mappings/mappings.tiny") != null;
        if (mappings != parts[1].equals("intermediary")) {
            throw new IllegalStateException("Incorrect mappings for Minecraft " + game + " (expected " + parts[1] + ")");
        }
        for (String name : new String[] {"io.github.magma.api.Magma", "org.objectweb.asm.ClassReader",
                "org.spongepowered.asm.mixin.Mixin", "net.fabricmc.loader.impl.launch.knot.KnotClient"}) {
            Class.forName(name, false, loader);
        }
        System.out.println("[Magma Core] 0.20.1-magma.2 / Minecraft " + game + " / Java "
                + Runtime.version().feature() + " / " + parts[1]);
        if (!Boolean.getBoolean("magma.checkOnly")) KnotClient.main(args);
    }
}
