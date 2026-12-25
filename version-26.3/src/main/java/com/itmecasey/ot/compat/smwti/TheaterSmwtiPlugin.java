package com.itmecasey.ot.compat.smwti;

import com.itmecasey.ot.enemy.Fighter;
import com.itmecasey.smwti.api.CommonRegistration;
import com.itmecasey.smwti.api.ISmwtiPlugin;
import com.itmecasey.smwti.api.SmwtiPlugin;
import net.minecraft.network.chat.Component;

/** Show Me What This Is finds this by its annotation, so nothing here loads without it. */
@SmwtiPlugin
public class TheaterSmwtiPlugin implements ISmwtiPlugin {
    @Override
    public void register(CommonRegistration registration) {
        registration.serverEntity((tooltip, level, entity, detailed) -> {
            if (entity instanceof Fighter fighter) {
                tooltip.add(Component.translatable("group.ot." + fighter.group().id()));
            }
        });
    }
}
