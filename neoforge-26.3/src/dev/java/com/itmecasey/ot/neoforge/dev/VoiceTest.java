package com.itmecasey.ot.neoforge.dev;

import com.itmecasey.ot.Ids;
import com.itmecasey.ot.OtContent;
import com.itmecasey.ot.enemy.Warden;
import com.itmecasey.ot.voice.VoiceBook;
import com.itmecasey.ot.voice.Voices;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.LivingEntity;
import net.neoforged.neoforge.common.NeoForge; // core-bypass: the test listens to the game's own sounds
import net.neoforged.neoforge.event.PlayLevelSoundEvent; // core-bypass: the test listens to the game's own sounds

/** Who speaks, and who holds their tongue. */
final class VoiceTest {
    private static final List<String> HEARD = new ArrayList<>();
    private static long start;

    private VoiceTest() {
    }

    static void plan(ServerLevel level) {
        SelfTest.check("every voice clip is a registered sound with its range", VoiceBook.all().stream().allMatch(clip ->
            BuiltInRegistries.SOUND_EVENT.getOptional(Ids.id(clip.sound())).filter(sound -> sound.getRange(1) == clip.range()).isPresent()));
        NeoForge.EVENT_BUS.addListener(PlayLevelSoundEvent.AtEntity.class, event -> hear(event, "body"));
        NeoForge.EVENT_BUS.addListener(PlayLevelSoundEvent.AtPosition.class, event -> hear(event, "place"));
        LivingEntity one = soldier(level, 0);
        LivingEntity two = soldier(level, 5);
        LivingEntity far = soldier(level, 500);
        LivingEntity boss = soldier(level, 8);
        HEARD.clear();
        SelfTest.check("a Warden calls out", Voices.say(one, "wardens", "spot") && HEARD.size() == 1 && HEARD.getFirst().startsWith("body voice.wardens_"));
        SelfTest.check("he finishes his line first", !Voices.say(one, "wardens", "reload"));
        SelfTest.check("his neighbor does not repeat it", !Voices.say(two, "wardens", "spot"));
        SelfTest.check("his neighbor says something else", Voices.say(two, "wardens", "fire"));
        SelfTest.check("a Warden far away says it too", Voices.say(far, "wardens", "spot"));
        SelfTest.check("a grenade interrupts", Voices.say(one, "wardens", "grenade"));
        SelfTest.check("the boss answers in one voice", Voices.say(boss, "foreman", "spot") && HEARD.getLast().equals("body voice.foreman.spot_1 1.0"));
        SelfTest.check("a hit interrupts a line", Voices.say(two, "wardens", "pain") && HEARD.getLast().contains(".pain_"));
        SelfTest.check("but not the last cry", !Voices.say(two, "wardens", "pain"));
        SelfTest.check("others nearby cry out too", Voices.say(one, "wardens", "pain"));
        Warden real = OtContent.WARDEN.create(level, EntitySpawnReason.COMMAND);
        real.snapTo(700, 1, 0);
        level.addFreshEntity(real);
        int quiet = HEARD.size();
        real.hurtServer(level, level.damageSources().generic(), 1);
        SelfTest.check("a Warden who is hit cries out or says so: " + HEARD.getLast(), HEARD.size() == quiet + 1 && HEARD.getLast().matches("body voice.wardens_\\d\\.(pain|hurt)_.*"));
        real.hurtServer(level, level.damageSources().genericKill(), 1000);
        SelfTest.check("and dies with a sound: " + HEARD.getLast(), HEARD.size() == quiet + 2 && HEARD.getLast().matches("place voice.wardens_\\d\\.death_.*"));
        boss.setHealth(0);
        SelfTest.check("last words stay where they fell", Voices.say(boss, "foreman", "death") && HEARD.getLast().equals("place voice.foreman.death_1 1.0"));
        int before = HEARD.size();
        SelfTest.check("the Black Guard is silent", !Voices.say(far, "black_guard", "spot") && HEARD.size() == before);
        SelfTest.check("a line nobody wrote is silent", !Voices.say(soldier(level, 900), "wardens", "sing") && HEARD.size() == before);
        start = level.getGameTime();
        SelfTest.then("the Wardens finished talking", () -> level.getGameTime() > start + 100, () -> {
            String last = HEARD.getFirst();
            HEARD.clear();
            Voices.say(one, "wardens", "grenade");
            SelfTest.check("he speaks again, at the same pitch", HEARD.size() == 1 && HEARD.getFirst().endsWith(last.substring(last.lastIndexOf(' '))));
        });
    }

    private static void hear(PlayLevelSoundEvent event, String from) {
        String sound = event.getSound() == null ? "" : event.getSound().value().location().getPath();
        if (event.getSource() == SoundSource.VOICE && sound.startsWith("voice.")) {
            HEARD.add(from + " " + sound + " " + event.getNewPitch());
        }
    }

    private static LivingEntity soldier(ServerLevel level, double x) {
        LivingEntity soldier = EntityTypes.ZOMBIE.create(level, EntitySpawnReason.COMMAND);
        soldier.snapTo(x, 1, 0);
        return soldier;
    }
}
