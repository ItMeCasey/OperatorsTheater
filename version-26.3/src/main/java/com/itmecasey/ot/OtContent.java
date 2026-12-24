package com.itmecasey.ot;

import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockBehaviour;

/** Blocks and items. Loading this class makes them, which only works while the registries are open: see {@link Registration}. */
public final class OtContent {
    public static final RaidTerminalBlock TERMINAL = new RaidTerminalBlock(BlockBehaviour.Properties.of().setId(ResourceKey.create(Registries.BLOCK, Ids.id("raid_terminal")))
        .strength(3.5F, 6).sound(SoundType.METAL).requiresCorrectToolForDrops().noOcclusion());

    private OtContent() {
    }
}
