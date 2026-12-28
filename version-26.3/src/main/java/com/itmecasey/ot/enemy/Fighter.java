package com.itmecasey.ot.enemy;

import com.itmecasey.ot.OtConfig;
import com.itmecasey.ot.raid.Night;
import com.itmecasey.ot.raid.RaidHost;
import java.util.ArrayList;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.entity.ai.util.LandRandomPos;
import net.minecraft.world.entity.projectile.Projectile;
import net.minecraft.world.entity.projectile.ItemSupplier;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.ItemStackWithSlot;
import net.minecraft.core.registries.BuiltInRegistries;
import com.itmecasey.ot.Ids;
import com.itmecasey.ot.faction.Attitude;
import com.itmecasey.ot.faction.Factions;
import com.itmecasey.ot.faction.Group;
import com.itmecasey.ot.raid.Bodies;
import com.itmecasey.ot.raid.FoundInRaid;
import com.itmecasey.ot.voice.VoiceBook;
import com.itmecasey.ot.voice.Voices;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.DifficultyInstance;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.SpawnGroupData;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.FloatGoal;
import net.minecraft.world.entity.ai.goal.MeleeAttackGoal;
import net.minecraft.world.entity.ai.goal.MoveTowardsRestrictionGoal;
import net.minecraft.world.entity.ai.goal.OpenDoorGoal;
import net.minecraft.world.entity.ai.goal.RandomLookAroundGoal;
import net.minecraft.world.entity.ai.goal.WaterAvoidingRandomStrollGoal;
import net.minecraft.world.entity.decoration.Mannequin;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.npc.InventoryCarrier;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.equipment.Equippable;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.LightLayer;
import net.minecraft.world.level.ServerLevelAccessor;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.level.storage.loot.LootTable;
import net.minecraft.world.level.storage.loot.parameters.LootContextParamSets;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.minecraft.world.phys.Vec3;
import org.jspecify.annotations.Nullable;

/** Somebody with a gun, eyes and a side. What sets the groups apart is their {@link Skill}, their gear table and their voice. */
public abstract class Fighter extends Monster implements InventoryCarrier {
    /**
     * @param aim how far off a shot goes, in degrees
     * @param react ticks before the first shot
     * @param burst the most ticks a trigger is held
     * @param nerve the part of the health below which they run
     * @param panic the chance to run when a friend falls
     */
    public record Skill(double aim, int react, int burst, float nerve, float panic) {
    }

    private static final EntityDataAccessor<Integer> LOOK = SynchedEntityData.defineId(Fighter.class, EntityDataSerializers.INT);
    /** How far they see by day. */
    static final double SIGHT = 48;
    private static final double SIDE = Math.cos(Math.toRadians(75));
    private static final int GRUDGE = 20 * 120;
    private static final long OPENING_SHOT_WINDOW = 20 * 10;
    private static final int RUN = 100;
    private static final int RUN_AGAIN = 600;
    private boolean pendingCorpse;
    private @Nullable List<ItemStackWithSlot> pendingCorpseGear;

    private record OpeningHit(long tick, float floor) {
    }

    private final SimpleContainer inventory = new SimpleContainer(pockets());
    /** Who shot at them or ignored a warning, until when that counts. */
    private final Map<UUID, Long> grudges = new HashMap<>();
    /** Per-player opening-shot safety window so non-boss AI cannot one-tap on the first shot or shotgun blast. */
    private final Map<UUID, OpeningHit> openingHits = new HashMap<>();
    /** Where they last knew somebody to be, once they have no target. */
    @Nullable Vec3 search;
    /** Whether they are on their way around somebody's side. */
    boolean flanking;
    private @Nullable Vec3 runFrom;
    private long runUntil;
    private long ranAt = -RUN_AGAIN;

    protected Fighter(EntityType<? extends Fighter> type, Level level) {
        super(type, level);
        setPersistenceRequired();
        for (EquipmentSlot slot : EquipmentSlot.values()) {
            // more than one: what they carry always falls, as it is
            setDropChance(slot, 2);
        }
    }

    public static AttributeSupplier.Builder attributes() {
        return createMonsterAttributes().add(Attributes.MAX_HEALTH, 20).add(Attributes.MOVEMENT_SPEED, .3).add(Attributes.ATTACK_DAMAGE, 3).add(Attributes.FOLLOW_RANGE, 64);
    }

    public abstract Group group();

    public abstract Skill skill();

    /** How many different looks there are. */
    public abstract int looks();

    public int look() {
        return entityData.get(LOOK);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder data) {
        super.defineSynchedData(data);
        data.define(LOOK, 0);
        data.define(GEAR, (byte) 0);
    }

    private static final EntityDataAccessor<Byte> GEAR = SynchedEntityData.defineId(Fighter.class, EntityDataSerializers.BYTE);
    static final int FLASHLIGHT = 1;
    private static final DustParticleOptions BEAM = new DustParticleOptions(0xFFF4D0, .9F);
    private static final DustParticleOptions DOT = new DustParticleOptions(0xFF2020, .25F);
    static final int LASER = 2;
    static final int AIMING = 4;

    /** Set where Armory lights the world with a flashlight, so that no glow has to stand in for it. */
    public static boolean realLight;

    public boolean flashlight() {
        return isAlive() && (entityData.get(GEAR) & FLASHLIGHT) != 0;
    }

    /** Until when they are on their guard after hearing something. */
    private long alerted;

    boolean alerted() {
        return level().getGameTime() < alerted;
    }

    /** Heard something from too far to go: they turn to it, and on their guard get behind something if it is near at hand. */
    void alert(Vec3 at, boolean cover) {
        if (getTarget() != null || search != null) {
            return;
        }
        getLookControl().setLookAt(at.x, at.y + 1, at.z);
        if (!cover) {
            return;
        }
        alerted = level().getGameTime() + 20L * OtConfig.alertSeconds.get();
        if (moves() && getNavigation().isDone()) {
            for (int i = 0; i < 4; i++) {
                Vec3 near = LandRandomPos.getPos(this, 8, 3);
                if (near != null && level().clip(new ClipContext(near.add(0, 1.5, 0), near.add(at.subtract(near).normalize().scale(12)).add(0, 1.5, 0), ClipContext.Block.COLLIDER,
                    ClipContext.Fluid.NONE, this)).getType() == HitResult.Type.BLOCK) {
                    getNavigation().moveTo(near.x, near.y, near.z, .9);
                    return;
                }
            }
        }
    }

    /** Goes to look where something was heard, and takes its own nearby along. */
    void investigate(Vec3 at) {
        if (!moves() || getTarget() != null || !follows(at, false) || search != null && search.distanceToSqr(at) < 16) {
            return;
        }
        search = at;
        for (Fighter friend : friends(OtConfig.alertOthers.get())) {
            if (friend.moves() && friend.getTarget() == null && friend.search == null && friend.follows(at, false)) {
                friend.search = at;
            }
        }
    }

    /** A flare burning somewhere in sight is worth a look: an infrared one only to night vision. */
    private void watchForFlares() {
        double far = OtConfig.flareNotice.get();
        if (far <= 0 || !moves() || getTarget() != null || search != null) {
            return;
        }
        boolean goggles = NightKit.nightVision(this);
        level().getEntitiesOfClass(Projectile.class, getBoundingBox().inflate(far, far / 2, far), thrown -> thrown instanceof ItemSupplier supplier && flare(supplier.getItem())
            && (goggles || !BuiltInRegistries.ITEM.getKey(supplier.getItem().getItem()).getPath().contains("ir_flare")) && !friend(thrown.getOwner())).stream()
            .filter(thrown -> NightKit.flareLit(level(), thrown.position(), goggles) && hasLineOfSight(thrown)).findFirst().ifPresent(thrown -> investigate(thrown.position()));
    }

    /** At night some have a flashlight, some a laser; which ones is always the same for one of them. */
    private void equipNight() {
        Night night = RaidHost.night(level(), position());
        int gear = 0;
        if (night != null) {
            goggles(night.goggles(group().id()));
            throwFlare();
        }
        // whoever has goggles works with light that only goggles show
        if (night != null && !NightKit.nightVision(this) && !NightKit.thermal(this)) {
            long bits = getUUID().getLeastSignificantBits();
            gear = (Math.floorMod(bits, 1000) < night.flashlights() * OtConfig.nightFlashlights.get() * 1000 ? FLASHLIGHT : 0) | (Math.floorMod(bits >>> 20, 1000) < night.lasers() * OtConfig.nightLasers.get() * 1000 ? LASER : 0)
                | (getTarget() != null ? AIMING : 0);
        }
        entityData.set(GEAR, (byte) gear);
    }

    /** Once a night is on them, some get goggles down, lootable with the rest they wear; which ones is always the same for one of them. */
    private void goggles(Night.Goggles share) {
        if (!(level() instanceof ServerLevel level) || NightKit.nightVision(this) || NightKit.thermal(this)) {
            return;
        }
        boolean tough = group().ordinal() >= Group.FOREMAN.ordinal() || group() == Group.BLACK_GUARD;
        int roll = Math.floorMod(getUUID().getLeastSignificantBits() >>> 40, 1000);
        double thermal = 1000 * share.thermal() * OtConfig.nightGoggles.get();
        double either = thermal + 1000 * share.nightVision() * OtConfig.nightGoggles.get();
        if (roll >= either) {
            return;
        }
        List<ItemStack> helmet = roll < thermal ? night(level, tough ? "thermal_tough" : "thermal") : List.of();
        if (helmet.isEmpty()) {
            helmet = night(level, tough ? "night_vision_tough" : "night_vision");
        }
        if (!helmet.isEmpty()) {
            setItemSlot(EquipmentSlot.HEAD, helmet.getFirst());
            setDropChance(EquipmentSlot.HEAD, 2);
            // what comes with the goggles, such as flares, goes into their pockets
            helmet.stream().skip(1).forEach(inventory::addItem);
        }
    }

    private List<ItemStack> night(ServerLevel level, String table) {
        return level.getServer().reloadableRegistries().getLootTable(ResourceKey.create(Registries.LOOT_TABLE, Ids.id("gear/night/" + table)))
            .getRandomItems(new LootParams.Builder(level).withParameter(LootContextParams.ORIGIN, position()).withParameter(LootContextParams.THIS_ENTITY, this).create(LootContextParamSets.GIFT));
    }

    private static boolean flare(ItemStack stack) {
        return BuiltInRegistries.ITEM.getKey(stack.getItem()).getPath().contains("flare");
    }

    /** One who has a flare throws it after somebody they have lost sight of. */
    private void throwFlare() {
        LivingEntity target = getTarget();
        if (target == null || random.nextInt(8) > 0 || getSensing().hasLineOfSight(target)) {
            return;
        }
        inventory.getItems().stream().filter(Fighter::flare).findFirst()
            .ifPresent(stack -> Arms.toss(this, stack, target.position().subtract(position()).normalize().scale(.8).add(0, .4, 0)));
    }

    /** What is seen of a flashlight or a laser is drawn by each client for itself. */
    @Override
    public void tick() {
        super.tick();
        if (!level().isClientSide()) {
            Hearing.EARS.add(this);
            if ((tickCount + getId()) % 10 == 0) {
                equipNight();
                watchForFlares();
            }
            return;
        }
        int gear = entityData.get(GEAR);
        if (gear == 0 || (tickCount + getId()) % 2 != 0 || !isAlive()) {
            return;
        }
        Vec3 from = getEyePosition().add(0, -.25, 0);
        Vec3 way = Vec3.directionFromRotation(getXRot(), getYHeadRot());
        Vec3 end = level().clip(new ClipContext(from, from.add(way.scale(24)), ClipContext.Block.VISUAL, ClipContext.Fluid.NONE, this)).getLocation();
        if ((gear & FLASHLIGHT) != 0) {
            Vec3 lens = from.add(way.scale(.8));
            Vec3 spot = end.subtract(way.scale(.1));
            level().addParticle(ParticleTypes.END_ROD, lens.x, lens.y, lens.z, 0, 0, 0);
            for (int i = 0; i < (realLight ? 0 : 3); i++) {
                level().addParticle(BEAM, spot.x + random.nextGaussian() * .3, spot.y + random.nextGaussian() * .3, spot.z + random.nextGaussian() * .3, 0, 0, 0);
            }
        }
        if ((gear & LASER) != 0 && (gear & AIMING) != 0) {
            double length = end.distanceTo(from);
            for (double along = 1; along < length; along += .5) {
                Vec3 at = from.add(way.scale(along));
                level().addParticle(DOT, at.x, at.y, at.z, 0, 0, 0);
            }
        }
    }

    @Override
    protected void registerGoals() {
        goalSelector.addGoal(0, new FloatGoal(this));
        goalSelector.addGoal(1, new OpenDoorGoal(this, false));
        goalSelector.addGoal(1, new RunGoal(this));
        goalSelector.addGoal(2, new FightGoal(this));
        goalSelector.addGoal(3, new MeleeAttackGoal(this, 1.15, false) {
            @Override
            public boolean canUse() {
                return !Arms.ready(Fighter.this) && inReach() && super.canUse();
            }

            @Override
            public boolean canContinueToUse() {
                return !Arms.ready(Fighter.this) && inReach() && super.canContinueToUse();
            }

            /** Whoever holds a spot only strikes at what comes to them. */
            private boolean inReach() {
                return moves() || getTarget() != null && distanceToSqr(getTarget()) < 9;
            }
        });
        goalSelector.addGoal(4, new WarnGoal(this));
        goalSelector.addGoal(5, new SearchGoal(this));
        idleGoals();
        targetSelector.addGoal(1, new LookoutGoal(this));
    }

    /** What they do while nothing happens. */
    protected void idleGoals() {
        goalSelector.addGoal(6, new MoveTowardsRestrictionGoal(this, .8));
        goalSelector.addGoal(6, new WaterAvoidingRandomStrollGoal(this, .6, .002F));
        goalSelector.addGoal(7, new RandomLookAroundGoal(this));
    }

    /** Whether they go behind something between bursts instead of standing in the open. */
    boolean covers() {
        return false;
    }

    /** Whether one of them goes around while the others keep somebody busy. */
    boolean flanks() {
        return false;
    }

    /** Whether they would throw a grenade now, if they have one. */
    boolean throwsGrenades() {
        return false;
    }

    void threw() {
    }

    /** How many stacks they can carry. Asked before anything of theirs is set. */
    protected int pockets() {
        return 12;
    }

    /** Whether they would go that far to look for somebody. */
    boolean follows(Vec3 at, boolean hunted) {
        return true;
    }

    @Override
    public SimpleContainer getInventory() {
        return inventory;
    }

    /** Whose voice and gear they have. */
    String speaker() {
        return group().id();
    }

    /** Which table their gear is from. */
    String gear() {
        return speaker();
    }

    /** How far they see by day. */
    double sight() {
        return SIGHT;
    }

    /** False for somebody who never leaves their spot. */
    boolean moves() {
        return true;
    }

    /** Whether the dark is no hindrance to their eyes. */
    boolean seesInDark() {
        return false;
    }

    /** What they call out when this friend falls. */
    String downLine(Fighter friend) {
        return "down";
    }

    public boolean say(String line) {
        return Voices.say(this, speaker(), line);
    }

    // who is who

    /** Somebody of the same group. */
    public boolean friend(@Nullable Object other) {
        return other instanceof Fighter fighter && fighter.group() == group();
    }

    /** What they think of somebody, null for whoever does not matter to them. */
    public @Nullable Attitude attitude(LivingEntity other) {
        // the others leave the snipers be, and the snipers them
        if (other == this || friend(other) || other instanceof Hunter || this instanceof Hunter && other instanceof Fighter || !other.isAlive() || !(level() instanceof ServerLevel level)) {
            return null;
        }
        if (other instanceof Player player && (player.isCreative() || player.isSpectator())) {
            return null;
        }
        UUID player = other instanceof ServerPlayer one ? one.getUUID() : other instanceof Mannequin && Bodies.of(other) instanceof Bodies.Body body && body.alive() ? body.owner() : null;
        Attitude found = player != null ? Factions.attitude(level.getServer(), group(), player) : other instanceof Fighter ? Attitude.HOSTILE : null;
        Long until = grudges.get(player == null ? other.getUUID() : player);
        return until != null && level.getGameTime() < until && found != Attitude.HUNTED ? Attitude.HOSTILE : found;
    }

    /** From now on they shoot at this one, whoever it is. */
    public void provoke(LivingEntity by) {
        if (by == this || friend(by) || by instanceof Player player && (player.isCreative() || player.isSpectator())) {
            return;
        }
        UUID id = Bodies.of(by) instanceof Bodies.Body body ? body.owner() : by.getUUID();
        grudges.put(id, level().getGameTime() + GRUDGE);
        LivingEntity target = getTarget();
        if (target == null || distanceToSqr(by) < distanceToSqr(target)) {
            setTarget(by);
        }
    }

    /** Whether they notice somebody: in front of them, near enough for the light, and nothing in between. */
    public boolean notices(LivingEntity other) {
        double distance = distanceTo(other);
        if (other == getTarget()) {
            return distance < sight() * OtConfig.enemySight.get() * 1.35 && getSensing().hasLineOfSight(other);
        }
        Night night = RaidHost.night(level(), position());
        boolean goggles = night != null && NightKit.nightVision(this);
        // warmth shows in any light, crouched or not
        boolean warm = night != null && NightKit.thermal(this) && !NightKit.thermalHidden(other);
        // an infrared light or laser is a beacon to whoever wears night vision
        boolean beam = goggles && NightKit.infraredLight(other);
        boolean flare = night != null && NightKit.flareLit(level(), other.position(), goggles);
        int light = seesInDark() || goggles || warm || flare ? 15 : night == null ? level().getMaxLocalRawBrightness(other.blockPosition())
            : Math.max(level().getBrightness(LightLayer.BLOCK, other.blockPosition()), level().getBrightness(LightLayer.SKY, other.blockPosition()) - night.darkness());
        if (night != null && (entityData.get(GEAR) & FLASHLIGHT) != 0 && distance < night.reach()
            && other.getEyePosition().subtract(getEyePosition()).normalize().dot(Vec3.directionFromRotation(0, getYHeadRot())) > .8) {
            light = 15;
        }
        // weather and lightning only reach somebody under the open sky
        boolean open = level().canSeeSky(BlockPos.containing(other.getEyePosition()));
        if (open && RaidHost.flash(level(), position())) {
            light = 15;
        }
        double weather = open ? Math.max(.05, 1 - (1 - RaidHost.sky(level(), position()).sight()) * OtConfig.weatherSight.get()) : 1;
        double far = weather * sight() * OtConfig.enemySight.get() * (alerted() ? 1.25 : 1) * (night == null || seesInDark() || goggles || warm ? 1 : night.sight() * OtConfig.nightSight.get()) * (beam ? 1.5 : 1) * (light < 4 ? .3 : light < 8 ? .6 : 1) * (other.isCrouching() && !warm ? .6 : 1) * (other.isInvisible() && !warm ? .1 : 1)
            * (other instanceof ServerPlayer watched ? com.itmecasey.ot.progress.Progress.seen(watched) : 1);
        if (distance > far) {
            return false;
        }
        Vec3 way = other.getEyePosition().subtract(getEyePosition()).normalize();
        boolean close = distance < (other.isCrouching() ? 2 : 4);
        return (close || way.dot(Vec3.directionFromRotation(0, getYHeadRot())) > SIDE) && getSensing().hasLineOfSight(other);
    }

    /** Tells friends nearby where somebody is. */
    void call(LivingEntity target, double radius) {
        // a shout carries less far in weather, out of doors
        double carries = level().canSeeSky(BlockPos.containing(getEyePosition())) ? Math.max(0, 1 - (1 - RaidHost.sky(level(), position()).hearing()) * OtConfig.weatherHearing.get()) : 1;
        for (Fighter friend : friends(radius * carries)) {
            if (friend.getTarget() == null && friend.follows(target.position(), attitude(target) == Attitude.HUNTED)) {
                friend.search = target.position();
            }
        }
    }

    List<Fighter> friends(double radius) {
        return level().getEntitiesOfClass(Fighter.class, getBoundingBox().inflate(radius, radius / 2, radius), other -> other != this && other.isAlive() && friend(other));
    }

    // fear

    /** Runs from a place for a few seconds. */
    void run(Vec3 from) {
        runFrom = from;
        runUntil = level().getGameTime() + RUN;
        ranAt = level().getGameTime();
    }

    @Nullable Vec3 runningFrom() {
        return level().getGameTime() < runUntil ? runFrom : null;
    }

    private boolean mayRun() {
        return level().getGameTime() - ranAt >= RUN_AGAIN;
    }

    @Override
    public boolean hurtServer(ServerLevel level, DamageSource source, float amount) {
        // what a sniper sends past somebody does not hurt them
        if (source.getEntity() instanceof Hunter && !(this instanceof Hunter)) {
            return false;
        }
        boolean hurt = super.hurtServer(level, source, amount);
        if (hurt && isAlive()) {
            LivingEntity by = source.getEntity() instanceof LivingEntity one ? one : null;
            if (by != null) {
                provoke(by);
            }
            if (getHealth() < getMaxHealth() * skill().nerve() && mayRun()) {
                say("retreat");
                run(by == null ? position() : by.position());
            } else if (getRandom().nextInt(4) > 0 || !say("hurt")) {
                say("pain");
            }
        }
        return hurt;
    }

    @Override
    public void die(DamageSource source) {
        boolean first = !isRemoved() && !dead;
        super.die(source);
        // another mod may have called the death off
        if (first && dead && level() instanceof ServerLevel) {
            say("death");
            for (Fighter friend : friends(24)) {
                friend.fell(this, source.getEntity());
            }
            // keep the entity alive during DeathAnim (SETTLE_TICKS), then swap to a Mannequin corpse in tickDeath()
        }
    }

    @Override
    protected void tickDeath() {
        super.tickDeath();
        if (pendingCorpse && deathTime >= (int) DeathAnim.SETTLE_TICKS && level() instanceof ServerLevel server) {
            spawnCorpse(server);
            discard();
        }
    }

    @Override
    public void remove(RemovalReason reason) {
        if (pendingCorpse && level() instanceof ServerLevel server && (reason == RemovalReason.KILLED || reason == RemovalReason.DISCARDED)) {
            spawnCorpse(server);
        }
        super.remove(reason);
    }

    private void spawnCorpse(ServerLevel server) {
        if (!pendingCorpse) {
            return;
        }
        pendingCorpse = false;
        List<ItemStackWithSlot> gear = pendingCorpseGear == null ? List.of() : pendingCorpseGear;
        pendingCorpseGear = null;
        String kind = BuiltInRegistries.ENTITY_TYPE.getKey(getType()).getPath();
        Bodies.fallen(server, this, getType().getDescriptionId(), Ids.id("entity/" + kind + "/" + (look() + 1)), gear);
    }

    private void fell(Fighter friend, @Nullable Object by) {
        if (!getSensing().hasLineOfSight(friend)) {
            return;
        }
        Vec3 at = by instanceof LivingEntity one ? one.position() : friend.position();
        if (getTarget() == null && follows(at, false)) {
            search = at;
        }
        if (mayRun() && random.nextFloat() < skill().panic()) {
            say("retreat");
            run(by instanceof LivingEntity one ? one.position() : friend.position());
        } else {
            say(downLine(friend));
        }
    }

    @Override
    public boolean killedEntity(ServerLevel level, LivingEntity entity, DamageSource source) {
        if (isAlive()) {
            say("kill");
        }
        return super.killedEntity(level, entity, source);
    }

    /** True for non-boss AI shooters whose opening shot/blast against a player must never be lethal. */
    public boolean openingShotProtected() {
        return !(this instanceof Boss) && !(this instanceof Foreman) && !(this instanceof Hunter);
    }

    /** Caps the opening hit (and any same-tick shotgun pellets) from a non-boss fighter against a player so first-shot one-taps are impossible. */
    public float capOpeningShot(ServerPlayer player, float amount) {
        if (!openingShotProtected() || amount <= 0.0F) {
            return amount;
        }
        long now = level().getGameTime();
        UUID id = player.getUUID();
        OpeningHit prev = openingHits.get(id);
        if (prev == null || now - prev.tick() > OPENING_SHOT_WINDOW) {
            float hp = player.getHealth();
            float maxOpening = Math.max(2.0F, player.getMaxHealth() * 0.35F);
            float floor = Math.max(hp - maxOpening, hp > 6.0F ? 6.0F : 1.0F);
            openingHits.put(id, new OpeningHit(now, floor));
            return Math.min(amount, Math.max(0.0F, hp - floor));
        }
        if (now == prev.tick()) {
            // Multiple pellets (e.g. buckshot) landing on the same opening tick share the same HP floor.
            return Math.min(amount, Math.max(0.0F, player.getHealth() - prev.floor()));
        }
        openingHits.put(id, new OpeningHit(now, 0.0F));
        return amount;
    }

    @Override
    protected void customServerAiStep(ServerLevel level) {
        super.customServerAiStep(level);
        if (tickCount % 1200 == 0) {
            long now = level.getGameTime();
            grudges.values().removeIf(until -> until < now);
            openingHits.values().removeIf(hit -> now - hit.tick() > OPENING_SHOT_WINDOW);
        }
        if (getTarget() == null && search == null && random.nextInt(1800) == 0 && level.getNearestPlayer(this, 32) != null) {
            say("idle");
        }
    }

    // gear

    // overriding is what NeoForge asks for; only calling it from outside is deprecated
    @SuppressWarnings("deprecation")
    @Override
    public @Nullable SpawnGroupData finalizeSpawn(ServerLevelAccessor level, DifficultyInstance difficulty, EntitySpawnReason reason, @Nullable SpawnGroupData data) {
        entityData.set(LOOK, random.nextInt(looks()));
        equip(level.getLevel());
        return super.finalizeSpawn(level, difficulty, reason, data);
    }

    /** The first gun of the group's table goes into the hands, else the first item; armor is worn and the rest is carried. */
    private void equip(ServerLevel level) {
        ResourceKey<LootTable> table = ResourceKey.create(Registries.LOOT_TABLE, Ids.id("gear/" + gear() + (Arms.there() ? "" : "_without_guns")));
        List<ItemStack> gear = level.getServer().reloadableRegistries().getLootTable(table)
            .getRandomItems(new LootParams.Builder(level).withParameter(LootContextParams.ORIGIN, position()).withParameter(LootContextParams.THIS_ENTITY, this).create(LootContextParamSets.GIFT));
        ItemStack held = gear.stream().filter(Arms::isGun).findFirst().orElse(gear.isEmpty() ? ItemStack.EMPTY : gear.getFirst());
        // whatever they started with counts as found by whoever takes it
        gear.forEach(FoundInRaid::mark);
        inventory.clearContent();
        Arms.strip(this);
        EquipmentSlot.VALUES.stream().filter(EquipmentSlot::isArmor).forEach(slot -> setItemSlot(slot, ItemStack.EMPTY));
        setItemSlot(EquipmentSlot.MAINHAND, held);
        long wearSeed = getUUID().getMostSignificantBits() ^ getUUID().getLeastSignificantBits();
        String factionId = gear();
        if (!held.isEmpty()) {
            Arms.applyWear(held, GearWear.roll(factionId, wearSeed));
        }
        int itemIndex = 1;
        for (ItemStack item : gear) {
            Equippable worn = item.get(DataComponents.EQUIPPABLE);
            if (item != held && worn != null && worn.slot().isArmor() && getItemBySlot(worn.slot()).isEmpty()) {
                Arms.applyWear(item, GearWear.roll(factionId, wearSeed ^ (itemIndex++ * 0x9E3779B97F4A7C15L)));
                setItemSlot(worn.slot(), item);
            } else if (item != held && Arms.wear(this, item)) {
                continue;
            } else if (item != held) {
                inventory.addItem(item);
            }
        }
    }

    /** A body keeps everything, also where the game rule for drops of mobs is off. */
    @Override
    protected boolean shouldDropLoot(ServerLevel level) {
        return true;
    }

    /** Nothing falls to the ground: it all stays on their body, armor where a player wears it so that it is seen. */
    @Override
    protected void dropCustomDeathLoot(ServerLevel level, DamageSource source, boolean byPlayer) {
        List<ItemStackWithSlot> gear = new ArrayList<>();
        Inventory.EQUIPMENT_SLOT_MAPPING.int2ObjectEntrySet().forEach(e -> {
            if (e.getValue().isArmor() && !getItemBySlot(e.getValue()).isEmpty()) {
                gear.add(new ItemStackWithSlot(e.getIntKey(), getItemBySlot(e.getValue()).copy()));
            }
        });
        List<ItemStack> carried = new ArrayList<>(List.of(getMainHandItem().copy(), getOffhandItem().copy()));
        carried.addAll(inventory.removeAllItems());
        carried.addAll(Arms.strip(this));
        int slot = 0;
        for (ItemStack item : carried) {
            if (!item.isEmpty()) {
                // the slots of worn armor stay theirs
                slot = slot == Inventory.INVENTORY_SIZE ? Inventory.INVENTORY_SIZE + 5 : slot;
                gear.add(new ItemStackWithSlot(slot++, item));
            }
        }
        EquipmentSlot.VALUES.forEach(equipment -> setItemSlot(equipment, ItemStack.EMPTY));
        pendingCorpseGear = gear;
        pendingCorpse = true;
    }

    // the rest

    @Override
    protected void addAdditionalSaveData(ValueOutput output) {
        super.addAdditionalSaveData(output);
        writeInventoryToTag(output);
        output.putInt("look", look());
    }

    @Override
    protected void readAdditionalSaveData(ValueInput input) {
        super.readAdditionalSaveData(input);
        readInventoryFromTag(input);
        entityData.set(LOOK, input.getIntOr("look", 0));
    }

    /** They like the light no less than the dark. */
    @Override
    public float getWalkTargetValue(BlockPos pos, LevelReader level) {
        return 0;
    }

    @Override
    protected void playStepSound(BlockPos pos, net.minecraft.world.level.block.state.BlockState state) {
        if (state.getFluidState().isEmpty()) {
            var soundType = state.getSoundType(level(), pos, this);
            playSound(soundType.getStepSound(), soundType.getVolume() * 0.65F + 0.25F, soundType.getPitch() * (0.94F + getRandom().nextFloat() * 0.12F));
        }
    }

    @Override
    protected @Nullable SoundEvent getHurtSound(DamageSource source) {
        return cries("pain") ? null : SoundEvents.PLAYER_HURT;
    }

    @Override
    protected @Nullable SoundEvent getDeathSound() {
        return cries("death") ? null : SoundEvents.PLAYER_DEATH;
    }

    /** Whether their voice has it. The others make the sounds of a player. */
    private boolean cries(String line) {
        return !VoiceBook.clips(speaker(), getUUID(), line).isEmpty();
    }
}
