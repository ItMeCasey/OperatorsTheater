package com.itmecasey.ot.client;

import com.itmecasey.ot.Ids;
import com.itmecasey.ot.map.Plots;
import com.itmecasey.ot.raid.ProximityFade;
import java.util.Map;
import net.minecraft.client.Minecraft;
import net.minecraft.client.resources.sounds.AbstractTickableSoundInstance;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.client.resources.sounds.SoundInstance;
import net.minecraft.client.sounds.SoundManager;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.Identifier;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

/** Plays the looping ambient bed for the active raid map, with proximity-faded turbine and water beds on Dam. */
final class MapAmbience {
    private static final Map<String, Identifier> TRACKS = Map.of(
        "downtown", Ids.id("ambience.old_town"),
        "factory", Ids.id("ambience.factory"),
        "harbor", Ids.id("ambience.harbor"),
        "metro", Ids.id("ambience.metro"),
        "old_town", Ids.id("ambience.old_town"),
        "quarry", Ids.id("ambience.quarry")
    );
    private static final Identifier DAM_TURBINE = Ids.id("ambience.dam_turbine");
    private static final Identifier DAM_WATER = Ids.id("ambience.dam_water");

    private static final float VOLUME = 0.5F;
    private static final float DAM_MAX_VOLUME = 0.6F;
    private static final float FADE_PER_TICK = 0.025F;

    // Dam powerhouse turbine centers (map-local coordinates from scripts/dam_map.py, G = 64).
    private static final double[][] DAM_TURBINES = {
        {90.5, 66.0, 258.5},
        {108.5, 66.0, 258.5},
        {126.5, 66.0, 258.5}
    };
    private static final double TURBINE_FULL_RADIUS = 10.0;
    private static final double TURBINE_MAX_DISTANCE = 60.0;

    private static final double WATER_FULL_RADIUS = 4.0;
    private static final double WATER_MAX_DISTANCE = 36.0;
    private static final int WATER_SCAN_INTERVAL = 10;
    private static final int WATER_SCAN_STEP_XZ = 3;
    private static final int WATER_SCAN_MIN_Y = -18;
    private static final int WATER_SCAN_MAX_Y = 10;
    private static final int WATER_SCAN_STEP_Y = 2;

    private static String currentMap = "";
    private static SoundInstance current;
    private static DynamicBedSound damTurbine;
    private static DynamicBedSound damWater;
    private static int waterScanCooldown;
    private static double lastWaterDistance = Double.POSITIVE_INFINITY;

    private MapAmbience() {
    }

    static void tick(Minecraft minecraft) {
        if (minecraft.level == null || minecraft.player == null || !(RaidView.inRaid() || WatchView.watching())) {
            stop(minecraft);
            return;
        }
        String map = activeMap(minecraft);
        if ("dam".equals(map)) {
            tickDam(minecraft);
            return;
        }
        Identifier track = TRACKS.get(map);
        if (track == null) {
            stop(minecraft);
            return;
        }
        SoundManager sounds = minecraft.getSoundManager();
        if (map.equals(currentMap) && current != null && sounds.isActive(current)) {
            return;
        }
        stop(minecraft);
        currentMap = map;
        current = new SimpleSoundInstance(
            track,
            SoundSource.AMBIENT,
            VOLUME,
            1.0F,
            SoundInstance.createUnseededRandom(),
            true,
            0,
            SoundInstance.Attenuation.NONE,
            0.0,
            0.0,
            0.0,
            true
        );
        sounds.play(current);
    }

    private static void tickDam(Minecraft minecraft) {
        SoundManager sounds = minecraft.getSoundManager();
        if (!"dam".equals(currentMap)) {
            stop(minecraft);
            currentMap = "dam";
            waterScanCooldown = 0;
            lastWaterDistance = Double.POSITIVE_INFINITY;
        }
        if (damTurbine == null || !sounds.isActive(damTurbine)) {
            damTurbine = new DynamicBedSound(DAM_TURBINE);
            sounds.play(damTurbine);
        }
        if (damWater == null || !sounds.isActive(damWater)) {
            damWater = new DynamicBedSound(DAM_WATER);
            sounds.play(damWater);
        }

        Vec3 pos = minecraft.player.position();
        int plot = Plots.at(minecraft.player.getBlockX() >> 4, minecraft.player.getBlockZ() >> 4);
        double originX = Plots.mapX(plot) * 16.0;
        double originZ = Plots.mapZ(plot) * 16.0;
        double localX = pos.x - originX;
        double localZ = pos.z - originZ;
        double[] bestTurbine = DAM_TURBINES[0];
        double turbineDist = Double.POSITIVE_INFINITY;
        for (double[] t : DAM_TURBINES) {
            double d = Math.sqrt(Math.pow(localX - t[0], 2) + Math.pow(pos.y - t[1], 2) + Math.pow(localZ - t[2], 2));
            if (d < turbineDist) {
                turbineDist = d;
                bestTurbine = t;
            }
        }
        damTurbine.setPosition(originX + bestTurbine[0], bestTurbine[1], originZ + bestTurbine[2]);
        damTurbine.setTarget(ProximityFade.targetVolume(turbineDist, TURBINE_FULL_RADIUS, TURBINE_MAX_DISTANCE, DAM_MAX_VOLUME));

        if (waterScanCooldown <= 0) {
            waterScanCooldown = WATER_SCAN_INTERVAL;
            lastWaterDistance = findNearestWater(minecraft.level, minecraft.player.blockPosition());
        } else {
            waterScanCooldown--;
        }
        damWater.setTarget(ProximityFade.targetVolume(lastWaterDistance, WATER_FULL_RADIUS, WATER_MAX_DISTANCE, DAM_MAX_VOLUME));
    }

    private static double findNearestWater(Level level, BlockPos origin) {
        int radius = (int) WATER_MAX_DISTANCE;
        double bestSq = WATER_MAX_DISTANCE * WATER_MAX_DISTANCE;
        BlockPos.MutableBlockPos cursor = new BlockPos.MutableBlockPos();
        int ox = origin.getX();
        int oy = origin.getY();
        int oz = origin.getZ();
        for (int dx = -radius; dx <= radius; dx += WATER_SCAN_STEP_XZ) {
            int dxSq = dx * dx;
            if (dxSq >= bestSq) {
                continue;
            }
            int x = ox + dx;
            for (int dz = -radius; dz <= radius; dz += WATER_SCAN_STEP_XZ) {
                int xzSq = dxSq + dz * dz;
                if (xzSq >= bestSq) {
                    continue;
                }
                int z = oz + dz;
                cursor.set(x, oy, z);
                if (!level.hasChunkAt(cursor)) {
                    continue;
                }
                for (int dy = WATER_SCAN_MIN_Y; dy <= WATER_SCAN_MAX_Y; dy += WATER_SCAN_STEP_Y) {
                    int distSq = xzSq + dy * dy;
                    if (distSq >= bestSq) {
                        continue;
                    }
                    cursor.setY(oy + dy);
                    if (level.getFluidState(cursor).is(FluidTags.WATER)) {
                        bestSq = distSq;
                    }
                }
            }
        }
        return bestSq < WATER_MAX_DISTANCE * WATER_MAX_DISTANCE ? Math.sqrt(bestSq) : Double.POSITIVE_INFINITY;
    }

    static void clear() {
        stop(Minecraft.getInstance());
    }

    private static String activeMap(Minecraft minecraft) {
        String raidMap = RaidView.currentMap();
        if (!raidMap.isEmpty()) {
            return Identifier.parse(raidMap).getPath();
        }
        return minecraft.level.dimension().identifier().getPath();
    }

    private static void stop(Minecraft minecraft) {
        SoundManager sounds = minecraft.getSoundManager();
        if (current != null) {
            sounds.stop(current);
            current = null;
        }
        if (damTurbine != null) {
            damTurbine.stopNow();
            sounds.stop(damTurbine);
            damTurbine = null;
        }
        if (damWater != null) {
            damWater.stopNow();
            sounds.stop(damWater);
            damWater = null;
        }
        waterScanCooldown = 0;
        lastWaterDistance = Double.POSITIVE_INFINITY;
        currentMap = "";
    }

    /** Looping non-directional ambient bed whose volume ramps smoothly toward a target each tick. */
    private static final class DynamicBedSound extends AbstractTickableSoundInstance {
        private float targetVolume;

        private DynamicBedSound(Identifier sound) {
            super(SoundEvent.createVariableRangeEvent(sound), SoundSource.AMBIENT, SoundInstance.createUnseededRandom());
            this.looping = true;
            this.delay = 0;
            this.volume = 0.0F;
            this.pitch = 1.0F;
            this.attenuation = SoundInstance.Attenuation.NONE;
            this.relative = true;
            this.x = 0.0;
            this.y = 0.0;
            this.z = 0.0;
        }

        void setTarget(float target) {
            this.targetVolume = target;
        }

        void setPosition(double wx, double wy, double wz) {
            this.x = wx;
            this.y = wy;
            this.z = wz;
            this.relative = false;
            this.attenuation = SoundInstance.Attenuation.LINEAR;
        }

        void stopNow() {
            this.stop();
        }

        @Override
        public boolean canStartSilent() {
            return true;
        }

        @Override
        public void tick() {
            this.volume = ProximityFade.smoothStep(this.volume, this.targetVolume, FADE_PER_TICK);
        }
    }
}
