package com.itmecasey.ot.voice;

import com.itmecasey.barelycore.api.event.BarelyCoreEvents;
import com.itmecasey.barelycore.api.registration.BarelyCoreRegistrations;
import com.itmecasey.barelycore.api.registration.BarelyCoreRegistrations.Entry;
import com.itmecasey.ot.Ids;
import com.itmecasey.ot.ModInfo;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.WeakHashMap;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.protocol.game.ClientboundStopSoundPacket;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;

/** Lets the enemies and bosses speak. The lines are in {@link VoiceBook}. */
public final class Voices {
    /** Heard even in the middle of another line. */
    private static final Set<String> URGENT = Set.of("grenade", "death", "pain");
    /** Not words, so others nearby can do the same. */
    private static final Set<String> CRIES = Set.of("death", "pain");
    /** For this long, nobody of the same group this close says the same thing. */
    private static final int ECHO_TICKS = 50;
    private static final int ECHO_BLOCKS = 32;
    private static final Map<String, SoundEvent> SOUNDS = new LinkedHashMap<>();
    private static final Map<LivingEntity, Talk> TALKING = new WeakHashMap<>();
    private static final List<Said> SAID = new ArrayList<>();

    private record Talk(String sound, int range, long until) {
    }

    private record Said(ServerLevel level, Vec3 at, String what, long time) {
    }

    private Voices() {
    }

    public static void init() {
        for (VoiceBook.Clip clip : VoiceBook.all()) {
            SOUNDS.put(clip.sound(), SoundEvent.createFixedRangeEvent(Ids.id(clip.sound()), clip.range()));
        }
        BarelyCoreRegistrations.registerAll(Registries.SOUND_EVENT, SOUNDS.entrySet().stream().map(sound -> new Entry<SoundEvent>(ModInfo.ID, sound.getKey(), key -> sound.getValue())).toList());
        BarelyCoreEvents.serverStopping(server -> {
            TALKING.clear();
            SAID.clear();
        });
    }

    /**
     * Says a line, unless this one is still talking or somebody of the group nearby just said the same.
     *
     * @param speaker the group or boss, such as "wardens" or "foreman"
     * @param line what happened, such as "spot"
     * @return whether anything was said
     */
    public static boolean say(LivingEntity who, String speaker, String line) {
        List<VoiceBook.Clip> clips = VoiceBook.clips(speaker, who.getUUID(), line);
        if (!(who.level() instanceof ServerLevel level) || clips.isEmpty()) {
            return false;
        }
        long now = level.getGameTime();
        Talk last = TALKING.get(who);
        boolean talking = last != null && now < last.until;
        if (talking && (!URGENT.contains(line) || line.equals("pain") && last.sound.contains(".pain_"))) {
            return false;
        }
        String what = speaker + " " + line;
        SAID.removeIf(said -> said.level == level && now - said.time >= ECHO_TICKS);
        if (!CRIES.contains(line) && SAID.stream().anyMatch(said -> said.level == level && said.what.equals(what) && said.at.closerThan(who.position(), ECHO_BLOCKS))) {
            return false;
        }
        if (talking) {
            ClientboundStopSoundPacket stop = new ClientboundStopSoundPacket(Ids.id(last.sound), SoundSource.VOICE);
            level.players().stream().filter(player -> player.closerThan(who, last.range + 16)).forEach(player -> player.connection.send(stop));
        }
        List<VoiceBook.Clip> fresh = clips.stream().filter(clip -> last == null || !clip.sound().equals(last.sound)).toList();
        List<VoiceBook.Clip> from = fresh.isEmpty() ? clips : fresh;
        VoiceBook.Clip clip = from.get(level.getRandom().nextInt(from.size()));
        float pitch = VoiceBook.pitch(speaker, who.getUUID());
        if (who.isDeadOrDying()) {
            // a sound tied to a body stops when the body is gone
            level.playSound(null, who.getX(), who.getEyeY(), who.getZ(), SOUNDS.get(clip.sound()), SoundSource.VOICE, 1, pitch);
        } else {
            level.playSound(null, who, SOUNDS.get(clip.sound()), SoundSource.VOICE, 1, pitch);
        }
        TALKING.put(who, new Talk(clip.sound(), clip.range(), now + (long) Math.ceil(clip.ticks() / pitch)));
        SAID.add(new Said(level, who.position(), what, now));
        return true;
    }
}
