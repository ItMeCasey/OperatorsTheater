package com.itmecasey.ot.enemy;

import com.itmecasey.ot.OtContent;
import com.itmecasey.ot.faction.Attitude;
import com.itmecasey.ot.faction.Group;
import java.util.ArrayList;
import java.util.EnumSet;
import java.util.List;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/** The bosses of the maps other than the Foreman. What each does is in {@link Kind} and in the few places that ask for it. */
public final class Boss extends Soldier {
    public enum Trait {
        COVERS, FLANKS, GRENADES, DARK, STILL
    }

    public enum Kind {
        JACK("jack", Group.MARLOWES, "jack", new Skill(3, 10, 16, 0, 0), 40, 1, Trait.COVERS),
        RUTH("ruth", Group.MARLOWES, "ruth", new Skill(2.6, 9, 4, 0, 0), 40, 1, Trait.FLANKS),
        DEAN("dean", Group.MARLOWES, "dean", new Skill(1.6, 14, 3, 0, 0), 40, 1, Trait.COVERS),
        VARGA("varga", Group.VARGA, "varga", new Skill(1.8, 9, 8, 0, 0), 50, 1, Trait.COVERS, Trait.GRENADES),
        VARGA_GUARD("varga_guard", Group.VARGA, "wardens", new Skill(1.8, 10, 6, 0, 0), 24, 2, Trait.COVERS, Trait.FLANKS),
        SEXTON("sexton", Group.CHURCH, "sexton", new Skill(2.4, 9, 4, 0, 0), 60, 1, Trait.COVERS, Trait.DARK),
        WIDOW("widow", Group.CHURCH, "widow", new Skill(.7, 24, 2, 0, 0), 30, 1, Trait.STILL, Trait.DARK),
        POWDERMAN("powderman", Group.POWDERMAN, "powderman", new Skill(2.6, 9, 8, 0, 0), 50, 1, Trait.COVERS, Trait.FLANKS, Trait.GRENADES),
        CONDUCTOR("conductor", Group.CONDUCTOR, "conductor", new Skill(1.4, 7, 4, 0, 0), 50, 1, Trait.FLANKS, Trait.DARK);

        public final String id;
        public final int looks;
        final Group group;
        final String voice;
        final Skill skill;
        final int health;
        final Set<Trait> traits;

        Kind(String id, Group group, String voice, Skill skill, int health, int looks, Trait first, Trait... rest) {
            this.id = id;
            this.group = group;
            this.voice = voice;
            this.skill = skill;
            this.health = health;
            this.looks = looks;
            this.traits = EnumSet.of(first, rest);
        }
    }

    private static final int TRAPS = 8;

    public final Kind kind;
    private int fury;
    private boolean called;
    private boolean alone;
    private boolean low;
    private boolean rung;
    private long grenadeAt;
    private final List<BlockPos> traps = new ArrayList<>();
    private boolean laid;

    public Boss(EntityType<? extends Boss> type, Level level, Kind kind) {
        super(type, level);
        this.kind = kind;
    }

    public static AttributeSupplier.Builder attributes(Kind kind) {
        return Fighter.attributes().add(Attributes.MAX_HEALTH, kind.health).add(Attributes.FOLLOW_RANGE, kind.traits.contains(Trait.STILL) ? 128 : 64)
            .add(Attributes.KNOCKBACK_RESISTANCE, kind == Kind.VARGA_GUARD ? 0 : .6);
    }

    @Override
    public Group group() {
        return kind.group;
    }

    /** Each of the Marlowes who fell makes the others quicker and surer. */
    @Override
    public Skill skill() {
        Skill skill = kind.skill;
        return fury == 0 ? skill : new Skill(skill.aim() * (1 - .25 * fury), Math.max(3, skill.react() - 3 * fury), skill.burst() + 3 * fury, 0, 0);
    }

    @Override
    public int looks() {
        return kind.looks;
    }

    @Override
    String speaker() {
        return kind.voice;
    }

    @Override
    String gear() {
        return kind.id;
    }

    @Override
    double leash() {
        return kind == Kind.SEXTON || kind == Kind.CONDUCTOR ? 200 : 60;
    }

    @Override
    boolean follows(Vec3 at, boolean hunted) {
        return !kind.traits.contains(Trait.STILL) && super.follows(at, hunted);
    }

    @Override
    boolean moves() {
        return !kind.traits.contains(Trait.STILL);
    }

    @Override
    double sight() {
        return kind.traits.contains(Trait.STILL) ? 96 : super.sight();
    }

    @Override
    boolean covers() {
        return kind.traits.contains(Trait.COVERS);
    }

    @Override
    boolean flanks() {
        return kind.traits.contains(Trait.FLANKS);
    }

    @Override
    boolean seesInDark() {
        return kind.traits.contains(Trait.DARK);
    }

    @Override
    boolean throwsGrenades() {
        return kind.traits.contains(Trait.GRENADES) && level().getGameTime() >= grenadeAt;
    }

    @Override
    void threw() {
        grenadeAt = level().getGameTime() + (kind == Kind.POWDERMAN ? 80 : 300);
    }

    @Override
    protected int pockets() {
        return 18;
    }

    @Override
    public boolean say(String line) {
        if (line.equals("spot") && kind == Kind.WIDOW && !rung) {
            ring();
        }
        return super.say(line.equals("fire") ? "fight" : line.equals("lost") && kind == Kind.CONDUCTOR ? "hidden" : line);
    }

    @Override
    String downLine(Fighter friend) {
        if (kind == Kind.VARGA) {
            return "man_dies";
        }
        return friend instanceof Boss boss && boss.kind != Kind.VARGA_GUARD ? boss.kind.id + "_dies" : "down";
    }

    /** The bell tells the one below where to go. */
    private void ring() {
        rung = true;
        level().playSound(null, blockPosition(), SoundEvents.BELL_BLOCK, SoundSource.HOSTILE, 8, .7F);
        LivingEntity seen = getTarget();
        for (Fighter friend : friends(256)) {
            if (seen != null && friend.getTarget() == null) {
                friend.search = seen.position();
                friend.say("bell");
            }
        }
    }

    @Override
    public void die(DamageSource source) {
        if (kind.group == Group.MARLOWES && !dead && !isRemoved()) {
            for (Fighter friend : friends(96)) {
                ((Boss) friend).fury++;
            }
        }
        super.die(source);
    }

    @Override
    public boolean hurtServer(ServerLevel level, DamageSource source, float amount) {
        boolean hurt = super.hurtServer(level, source, amount);
        if (hurt && isAlive()) {
            if (kind == Kind.POWDERMAN && !low && getHealth() < getMaxHealth() * .3F) {
                low = true;
                say("low_health");
            }
            if (kind == Kind.WIDOW && source.getEntity() != null && distanceTo(source.getEntity()) < 12) {
                say("found");
            }
        }
        return hurt;
    }

    @Override
    protected void customServerAiStep(ServerLevel level) {
        super.customServerAiStep(level);
        switch (kind) {
            case VARGA -> command(level);
            case POWDERMAN -> traps(level);
            case CONDUCTOR -> stalk(level);
            default -> {
            }
        }
    }

    /** Badly hurt, the Colonel calls three more, once. */
    private void command(ServerLevel level) {
        if (!called && getTarget() != null && getHealth() < getMaxHealth() * .6F) {
            called = true;
            say("calls_help");
            reinforce(level, 3);
        } else if (called && !alone && tickCount % 40 == 0 && friends(96).isEmpty()) {
            alone = true;
            say("nobody_left");
        }
    }

    /** They come from places no player can see. */
    private void reinforce(ServerLevel level, int count) {
        LivingEntity enemy = getTarget();
        for (int tries = 0; tries < 200 && count > 0; tries++) {
            double angle = random.nextDouble() * Math.PI * 2;
            double far = 12 + random.nextInt(18);
            Vec3 at = Vec3.atBottomCenterOf(blockPosition().offset((int) (Math.cos(angle) * far), random.nextInt(3) - 1, (int) (Math.sin(angle) * far)));
            if (!level.isLoaded(BlockPos.containing(at))) {
                continue;
            }
            Boss guard = OtContent.VARGA_GUARD.create(level, EntitySpawnReason.EVENT);
            guard.snapTo(at.x, at.y, at.z, 0, 0);
            if (!level.noCollision(guard) || level.noCollision(guard.getBoundingBox().move(0, -.1, 0)) || level.players().stream().anyMatch(player -> sees(player, at))) {
                continue;
            }
            guard.finalizeSpawn(level, level.getCurrentDifficultyAt(guard.blockPosition()), EntitySpawnReason.EVENT, null);
            guard.join(squad(), List.of());
            guard.setHomeTo(blockPosition(), 24);
            level.addFreshEntity(guard);
            guard.search = enemy == null ? position() : enemy.position();
            count--;
        }
    }

    private static boolean sees(ServerPlayer player, Vec3 at) {
        return player.level().clip(new ClipContext(player.getEyePosition(), at.add(0, 1.5, 0), ClipContext.Block.VISUAL, ClipContext.Fluid.NONE, player)).getType() == HitResult.Type.MISS;
    }

    /** Wires across the floor around where the Powderman began. Whoever walks into one sets off a charge. */
    private void traps(ServerLevel level) {
        if (!laid) {
            laid = true;
            for (int tries = 0; tries < 300 && traps.size() < TRAPS; tries++) {
                BlockPos at = blockPosition().offset(random.nextInt(33) - 16, random.nextInt(5) - 2, random.nextInt(33) - 16);
                if (level.isLoaded(at) && at.distSqr(blockPosition()) > 16 && level.getBlockState(at).isAir() && level.getBlockState(at.below()).isSolidRender()) {
                    level.setBlockAndUpdate(at, Blocks.TRIPWIRE.defaultBlockState());
                    traps.add(at);
                }
            }
        }
        if (tickCount % 4 != 0) {
            return;
        }
        for (ServerPlayer player : level.players()) {
            BlockPos at = player.blockPosition();
            if (!player.isCreative() && !player.isSpectator() && traps.remove(at)) {
                level.removeBlock(at, false);
                level.explode(this, at.getX() + .5, at.getY() + .2, at.getZ() + .5, 2.5F, Level.ExplosionInteraction.NONE);
                say("trap_set_off");
            }
        }
    }

    /** The click of his ticket punch comes first, and he does not wait to be found. */
    private void stalk(ServerLevel level) {
        if (tickCount % 120 != 0) {
            return;
        }
        ServerPlayer near = (ServerPlayer) level.getNearestPlayer(getX(), getY(), getZ(), 48, player -> !player.isSpectator() && !((net.minecraft.world.entity.player.Player) player).isCreative());
        if (near == null || attitude(near) == Attitude.WARY) {
            return;
        }
        level.playSound(null, blockPosition(), SoundEvents.LEVER_CLICK, SoundSource.HOSTILE, 2.5F, 1.8F);
        if (getTarget() == null) {
            search = near.position();
            say(level.getMaxLocalRawBrightness(near.blockPosition()) >= 8 ? "light" : "near");
        }
    }

    @Override
    protected void addAdditionalSaveData(ValueOutput output) {
        super.addAdditionalSaveData(output);
        output.putInt("fury", fury);
        output.putBoolean("called", called);
        output.putBoolean("laid", laid);
        output.store("traps", BlockPos.CODEC.listOf(), traps);
    }

    @Override
    protected void readAdditionalSaveData(ValueInput input) {
        super.readAdditionalSaveData(input);
        fury = input.getIntOr("fury", 0);
        called = input.getBooleanOr("called", false);
        laid = input.getBooleanOr("laid", false);
        traps.clear();
        traps.addAll(input.read("traps", BlockPos.CODEC.listOf()).orElse(List.of()));
    }
}
