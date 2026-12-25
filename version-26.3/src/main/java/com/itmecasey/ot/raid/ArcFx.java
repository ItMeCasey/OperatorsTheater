package com.itmecasey.ot.raid;

import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import com.mojang.logging.LogUtils;
import java.lang.reflect.Method;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.LightningBolt;
import net.minecraft.world.phys.Vec3;

/** Lightning: Arc Effects' strike and flash, looked up by name, or else the game's own harmless bolt. */
final class ArcFx {
    private ArcFx() {
    }

    static void strike(ServerLevel level, Vec3 sky, Vec3 ground) {
        if (BarelyCoreMods.isLoaded("arceffects")) {
            try {
                Class<?> anchor = Class.forName("com.itmecasey.arceffects.api.Anchor");
                Method at = anchor.getMethod("at", Vec3.class);
                Object effect = Class.forName("com.itmecasey.arceffects.api.ArcEffects").getMethod("preset", String.class).invoke(null, "lightning_strike");
                Class<?> builder = effect.getClass();
                builder.getMethod("from", anchor).invoke(effect, at.invoke(null, sky));
                builder.getMethod("to", anchor).invoke(effect, at.invoke(null, ground));
                builder.getMethod("life", int.class).invoke(effect, 10);
                builder.getMethod("light", float.class).invoke(effect, 24F);
                builder.getMethod("play", ServerLevel.class).invoke(effect, level);
                return;
            } catch (ReflectiveOperationException e) {
                LogUtils.getLogger().warn("This Arc Effects has no lightning to call: {}", e.toString());
            }
        }
        LightningBolt bolt = EntityTypes.LIGHTNING_BOLT.create(level, EntitySpawnReason.EVENT);
        if (bolt != null) {
            bolt.setVisualOnly(true);
            bolt.snapTo(ground.x, ground.y, ground.z);
            level.addFreshEntity(bolt);
        }
    }

    /** The whole view goes white for a moment. */
    static void flash(ServerPlayer player, float strength) {
        if (!BarelyCoreMods.isLoaded("arceffects")) {
            return;
        }
        try {
            Class.forName("com.itmecasey.arceffects.api.ScreenEffects").getMethod("flash", ServerPlayer.class, int.class, float.class, int.class)
                .invoke(null, player, 0xDDE6FF, strength, 8);
        } catch (ReflectiveOperationException e) {
            LogUtils.getLogger().warn("This Arc Effects cannot flash a screen: {}", e.toString());
        }
    }
}
