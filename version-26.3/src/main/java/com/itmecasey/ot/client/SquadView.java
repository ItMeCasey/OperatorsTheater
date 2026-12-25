package com.itmecasey.ot.client;

import com.itmecasey.barelycore.api.client.Canvas;
import com.itmecasey.ot.raid.SquadPayload;
import com.itmecasey.ot.raid.SquadPayload.Mate;
import com.itmecasey.ot.raid.SquadPayload.State;
import java.util.List;
import java.util.Locale;
import net.minecraft.client.Minecraft;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;

/** The squad in a raid: a list of who is how, and a mark over each of them that the dark and walls do not hide. */
public final class SquadView {
    private static final int WIDTH = 110;
    private static final int LINE = 14;
    private static final int WHITE = 0xFFF2F2EE;
    private static final int MUTED = 0xFFB4B8B0;
    private static final int GREEN = 0xFF9BD17A;
    private static final int AMBER = 0xFFE8B45A;
    private static final int RED = 0xFFE0634A;
    private static final int BACK = 0xB4101210;

    private static List<Mate> mates = List.of();

    private SquadView() {
    }

    static void update(SquadPayload payload) {
        mates = payload.mates();
    }

    static void clear() {
        mates = List.of();
    }

    static void draw(Canvas canvas, float partialTick) {
        Minecraft minecraft = Minecraft.getInstance();
        if (mates.isEmpty() || minecraft.player == null) {
            return;
        }
        for (Mate mate : mates) {
            if (mate.state() != State.OUT) {
                mark(canvas, minecraft, mate, partialTick);
            }
        }
        int y = 8;
        for (Mate mate : mates) {
            canvas.fill(8, y, 8 + WIDTH, y + LINE, BACK);
            canvas.text(Component.literal(mate.name()), 12, y + 3, mate.state() == State.HERE ? WHITE : MUTED);
            if (mate.state() == State.HERE) {
                canvas.fill(8, y + LINE - 2, 8 + Math.round(WIDTH * mate.health()), y + LINE, mate.health() > 0.35f ? GREEN : RED);
            } else {
                Component state = Component.translatable("gui.ot.squad." + mate.state().name().toLowerCase(Locale.ROOT));
                canvas.text(state, 4 + WIDTH - canvas.textWidth(state), y + 3, color(mate.state()));
            }
            y += LINE + 2;
        }
    }

    private static int color(State state) {
        return state == State.DOWN ? RED : state == State.AWAY ? AMBER : GREEN;
    }

    private static void mark(Canvas canvas, Minecraft minecraft, Mate mate, float partialTick) {
        Player near = mate.state() == State.HERE ? minecraft.level.getPlayerByUUID(mate.id()) : null;
        Vec3 at = near != null ? near.getPosition(partialTick).add(0, near.getBbHeight() + 0.4, 0)
            : new Vec3(mate.x() + 0.5, mate.y() + (mate.state() == State.DOWN ? 0.8 : 2.2), mate.z() + 0.5);
        Vec3 eye = minecraft.player.getEyePosition(partialTick);
        // behind the back there is nothing to mark
        if (at.subtract(eye).dot(minecraft.player.getViewVector(partialTick)) <= 0) {
            return;
        }
        Vec3 screen = minecraft.gameRenderer.projectPointToScreen(at);
        if (Math.abs(screen.x) > 1 || Math.abs(screen.y) > 1) {
            return;
        }
        int x = (int) ((screen.x + 1) / 2 * canvas.raw().guiWidth());
        int y = (int) ((1 - screen.y) / 2 * canvas.raw().guiHeight());
        int color = mate.state() == State.HERE ? GREEN : color(mate.state());
        canvas.fill(x - 2, y - 2, x + 3, y + 3, BACK);
        canvas.fill(x - 1, y - 1, x + 2, y + 2, color);
        Component name = Component.literal(mate.name() + " " + (int) at.distanceTo(eye) + " m");
        canvas.text(name, x - canvas.textWidth(name) / 2, y - 12, color);
    }
}
