package com.itmecasey.ot.compat.jade;

import com.itmecasey.ot.Ids;
import com.itmecasey.ot.enemy.Fighter;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import snownee.jade.api.EntityAccessor;
import snownee.jade.api.IComponentProvider;
import snownee.jade.api.ITooltip;
import snownee.jade.api.IWailaClientRegistration;
import snownee.jade.api.IWailaPlugin;
import snownee.jade.api.WailaPlugin;
import snownee.jade.api.config.IPluginConfig;

/** Jade finds this by its annotation, so nothing here loads without it. */
@WailaPlugin
public class TheaterJadePlugin implements IWailaPlugin {
    private enum Who implements IComponentProvider<EntityAccessor> {
        INSTANCE;

        @Override
        public void appendTooltip(ITooltip tooltip, EntityAccessor accessor, IPluginConfig config) {
            if (accessor.getEntity() instanceof Fighter fighter) {
                tooltip.add(Component.translatable("group.ot." + fighter.group().id()));
            }
        }

        @Override
        public Identifier getUid() {
            return Ids.id("group");
        }
    }

    @Override
    public void registerClient(IWailaClientRegistration registration) {
        registration.registerEntityComponent(Who.INSTANCE, Fighter.class);
    }
}
