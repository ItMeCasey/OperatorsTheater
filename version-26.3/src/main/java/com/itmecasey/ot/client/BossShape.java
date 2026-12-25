package com.itmecasey.ot.client;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.itmecasey.ot.Ids;
import com.mojang.logging.LogUtils;
import java.io.IOException;
import java.io.Reader;
import java.util.Optional;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.model.geom.PartPose;
import net.minecraft.client.model.geom.builders.CubeDeformation;
import net.minecraft.client.model.geom.builders.CubeListBuilder;
import net.minecraft.client.model.geom.builders.LayerDefinition;
import net.minecraft.client.model.geom.builders.MeshDefinition;
import net.minecraft.client.model.player.PlayerModel;
import net.minecraft.server.packs.resources.Resource;
import net.minecraft.server.packs.resources.ResourceManager;
import org.jspecify.annotations.Nullable;

/**
 * A player's shape with the boxes of one boss standing off it: hats, hoods, coats and the like. They are in assets/ot/boss_parts/&lt;name&gt;.json,
 * written by scripts/boss_looks.py together with the texture, which is 64 by 256 for them.
 */
final class BossShape {
    private BossShape() {
    }

    /** Null for everybody who has no boxes of their own. */
    static @Nullable ModelPart read(ResourceManager resources, String name) {
        Optional<Resource> file = resources.getResource(Ids.id("boss_parts/" + name + ".json"));
        if (file.isEmpty()) {
            return null;
        }
        try (Reader reader = file.get().openAsReader()) {
            JsonObject shape = JsonParser.parseReader(reader).getAsJsonObject();
            MeshDefinition mesh = PlayerModel.createMesh(CubeDeformation.NONE, shape.get("slim").getAsBoolean());
            int number = 0;
            for (JsonElement element : shape.getAsJsonArray("boxes")) {
                JsonObject box = element.getAsJsonObject();
                JsonArray at = box.getAsJsonArray("at");
                JsonArray size = box.getAsJsonArray("size");
                JsonArray uv = box.getAsJsonArray("uv");
                mesh.getRoot().getChild(box.get("bone").getAsString()).addOrReplaceChild("ot_" + number++,
                    CubeListBuilder.create().texOffs(uv.get(0).getAsInt(), uv.get(1).getAsInt()).addBox(at.get(0).getAsFloat(), at.get(1).getAsFloat(),
                        at.get(2).getAsFloat(), size.get(0).getAsFloat(), size.get(1).getAsFloat(), size.get(2).getAsFloat()),
                    PartPose.ZERO);
            }
            return LayerDefinition.create(mesh, 64, 256).bakeRoot();
        } catch (IOException | RuntimeException e) {
            LogUtils.getLogger().warn("The shape of {} cannot be read: {}", name, e.toString());
            return null;
        }
    }
}
