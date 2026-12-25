"""Writes what each group carries, data/ot/loot_table/gear/<group>.json, from Operator's Armory's sample builds.

Usage: python scripts/enemy_gear.py [folder of OperatorsArmory]
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARMORY = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parent / "OperatorsArmory"
OUT = ROOT / "version-26.3/src/main/resources/data/ot/loot_table/gear"
BUILDS = json.loads((ARMORY / "common/src/main/resources/data/oa/gun_builds.json").read_text(encoding="utf-8"))["builds"]
# what Strays have: build, how often, rounds in the magazine, a round in the chamber, round, what else is carried (magazine and how many, or loose rounds)
GUNS = [("r6", 5, 6, False, "round_357_light", ("round_357_light", 6, 18)), ("m9c", 6, 17, True, "round_9_fmj", ("m9c_magazine", 1, 2)), ("g12_field", 6, 5, True, "round_12_bird", ("round_12_bird", 6, 14)),
        ("g12_field", 2, 5, True, "round_12_buck4", ("round_12_buck4", 4, 10)), ("zk47", 3, 30, True, "round_762_fmj", ("zk47_magazine", 0, 2))]
# how worn the guns are, from 0 to 1
WORN = (.35, .5, .65)
WARDEN_GUNS = [("zk47", 10, 30, True, "round_762_fmj", ("zk47_magazine", 2, 3)), ("m9k", 4, 30, True, "round_9_fmj", ("m9k_magazine", 2, 3)), ("g12_tactical", 2, 7, True, "round_12_buck", ("round_12_buck", 12, 20)),
               ("ap30", 2, 10, True, "round_762x51_fmj", ("ap30_magazine", 1, 2))]
KEPT = (.02, .08, .15)
CROW_GUNS = [("iw4_rails", 8, 30, True, "round_556_fmj", ("iw4_magazine", 2, 3)), ("iw4_breacher", 3, 60, True, "round_556_fmj", ("iw4_magazine", 1, 2)), ("m9k_modern", 3, 30, True, "round_9_hot", ("m9k_magazine", 2, 3)),
             ("zk47_modern", 3, 30, True, "round_762_fmj", ("zk47_magazine", 2, 3)), ("ap30_hunter", 2, 5, True, "round_762x51_fmj", ("ap30_magazine_short", 2, 3)), ("iw60_modern", 1, 100, True, "round_556_fmj", ("iw60_box", 0, 1))]
SIZES = {"iw4_magazine": 30, "ap30_magazine_short": 5, "iw60_box": 100, "m9c_magazine": 17, "zk47_magazine": 30, "m9k_magazine": 30, "ap30_magazine": 10}


def item(name, low=1, high=1, components=None):
    entry = {"type": "minecraft:item", "name": name}
    modifiers = []
    if (low, high) != (1, 1):
        modifiers.append({"type": "minecraft:set_count", "count": {"type": "minecraft:uniform", "min": low, "max": high}})
    if components:
        modifiers.append({"type": "minecraft:set_components", "components": components})
    if modifiers:
        entry["modifier"] = modifiers if len(modifiers) > 1 else modifiers[0]
    return entry


def pool(*entries, rolls=1):
    return {"rolls": rolls, "entries": list(entries)}


def kit(build, rounds, chambered, round_, more, wear, full=2 / 3):
    tree = BUILDS[build]
    state = {"rounds": [{"round": f"oa:{round_}", "count": rounds}], "wear": wear} | ({"chamber": f"oa:{round_}"} if chambered else {})
    name, low, high = more
    if name in SIZES:
        # magazines do not stack, so each is a roll of its own
        spare = pool(item(f"oa:{name}", components={"oa:rounds": [{"round": f"oa:{round_}", "count": round(SIZES[name] * full)}]}), rolls={"type": "minecraft:uniform", "min": low, "max": high})
    else:
        spare = pool(item(f"oa:{name}", low, high))
    return {"type": "minecraft:gift", "pools": [pool(item(tree["part"], components={"oa:parts": tree["parts"], "oa:state": state})), spare]}


def armor(part, wear, parts=None, pattern="woodland"):
    return item(f"oa:{part}", components={"oa:pattern": pattern, "oa:wear": wear} | ({"oa:parts": {place: {"part": f"oa:{p}"} for place, p in parts.items()}} if parts else {}))


def pockets():
    return [pool({"type": "minecraft:empty", "weight": 5}, item("minecraft:bread") | {"weight": 3}, item("minecraft:baked_potato", 1, 2) | {"weight": 3}, item("minecraft:rotten_flesh") | {"weight": 1}),
            pool({"type": "minecraft:empty", "weight": 6}, item("minecraft:emerald") | {"weight": 2}, item("minecraft:iron_nugget", 2, 7) | {"weight": 3})]


def quiet_kits():
    guns = [("iw4", 6, 30, "round_556_ap", "iw4_magazine"), ("zk47_modern", 3, 30, "round_762_ap", "zk47_magazine"), ("ap30_quiet", 2, 10, "round_762x51_ap", "ap30_magazine"), ("iw60_heavy", 1, 100, "round_556_ap", "iw60_box")]
    return [{"type": "minecraft:loot_table", "weight": often, "value": kit(build, rounds, True, round_, (mag, 2, 3), wear, 1)} for build, often, rounds, round_, mag in guns for wear in KEPT]


def write(name, table):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps(table, indent=2) + "\n", encoding="utf-8", newline="\n")


kits = [{"type": "minecraft:loot_table", "weight": often, "value": kit(build, rounds, chambered, round_, more, wear)} for build, often, rounds, chambered, round_, more in GUNS for wear in WORN]
write("strays", {"neoforge:conditions": [{"type": "neoforge:mod_loaded", "modid": "oa"}], "type": "minecraft:gift", "pools": [pool(*kits), *pockets()]})
write("strays_without_guns", {"type": "minecraft:gift", "pools": [pool(item("minecraft:iron_axe") | {"weight": 2}, item("minecraft:iron_shovel") | {"weight": 1}, item("minecraft:stone_axe") | {"weight": 2}), *pockets()]})

kits = [{"type": "minecraft:loot_table", "weight": often, "value": kit(build, rounds, chambered, round_, more, wear, 1)} for build, often, rounds, chambered, round_, more in WARDEN_GUNS for wear in KEPT]
helmets = [armor("ballistic_helmet", wear, parts) | {"weight": often} for wear in (.05, .15, .3) for often, parts in ((6, None), (3, {"ears": "ear_protection"}), (1, {"visor": "visor", "ears": "ear_protection"}))]
vests = [armor("patrol_armored_rig", wear, {"front": "plate_steel", "back": "plate_steel"}) | {"weight": 5} for wear in (.05, .15, .3)] + [armor("soft_vest", wear) | {"weight": 3} for wear in (.05, .15, .3)]
food = [pool({"type": "minecraft:empty", "weight": 4}, item("minecraft:bread", 1, 2) | {"weight": 3}, item("minecraft:cooked_beef") | {"weight": 2}), pool({"type": "minecraft:empty", "weight": 5}, item("minecraft:emerald", 1, 3) | {"weight": 3}, item("minecraft:gold_nugget", 2, 6) | {"weight": 2})]
write("wardens", {"neoforge:conditions": [{"type": "neoforge:mod_loaded", "modid": "oa"}], "type": "minecraft:gift", "pools": [pool(*kits), pool(*helmets), pool(*vests), *food]})
write("wardens_without_guns", {"type": "minecraft:gift", "pools": [pool(item("minecraft:iron_sword") | {"weight": 2}, item("minecraft:iron_axe") | {"weight": 1}), *food]})

NOTHING = {"type": "minecraft:empty"}
kits = [{"type": "minecraft:loot_table", "weight": often, "value": kit(build, rounds, chambered, round_, more, wear, 1)} for build, often, rounds, chambered, round_, more in CROW_GUNS for wear in KEPT]
helmets = [armor(part, wear, {"ears": "ear_protection"}, "gray") | {"weight": often} for wear in (.05, .2) for part, often in (("bump_helmet", 4), ("ballistic_helmet", 3))] + [NOTHING | {"weight": 4}]
vests = [armor("plate_carrier", wear, {"front": plate, "back": plate}, "gray") | {"weight": often} for wear in (.05, .15, .3) for plate, often in (("plate_poly", 4), ("plate_ceramic", 2))]
trousers = [armor("combat_trousers", .1, {"knees": "knee_guards"}, "gray") | {"weight": 1}, NOTHING | {"weight": 1}]


def cloth(part, *patterns):
    return [item(f"oa:{part}", components={"oa:pattern": pattern}) for pattern in patterns]


taken = [pool(item("minecraft:emerald", 1, 4) | {"weight": 3}, item("minecraft:gold_ingot", 1, 3) | {"weight": 3}, item("minecraft:iron_ingot", 2, 6) | {"weight": 3}, item("minecraft:diamond") | {"weight": 1}, item("minecraft:clock") | {"weight": 1}, rolls={"type": "minecraft:uniform", "min": 1, "max": 3}),
         pool(NOTHING | {"weight": 3}, item("minecraft:cooked_beef", 1, 2) | {"weight": 3}, item("minecraft:golden_carrot", 1, 3) | {"weight": 1})]
write("crows", {"neoforge:conditions": [{"type": "neoforge:mod_loaded", "modid": "oa"}], "type": "minecraft:gift", "pools": [pool(*kits), pool(*helmets), pool(*vests), pool(*trousers), pool(*cloth("shemagh", "black")),
      pool(*cloth("field_rucksack", "gray", "black"), *cloth("assault_pack", "gray", "urban")), pool(item("oa:grenade_frag", 1, 2) | {"weight": 4}, NOTHING | {"weight": 1}), *taken]})
write("crows_without_guns", {"type": "minecraft:gift", "pools": [pool(item("minecraft:iron_axe")), *taken]})

heavy = armor("heavy_helmet", .05, {"visor": "face_shield", "ears": "ear_protection"}, "black")
carrier = armor("plate_carrier", .05, {"front": "plate_ceramic_heavy", "back": "plate_ceramic_heavy"}, "black")
write("black_guard", {"neoforge:conditions": [{"type": "neoforge:mod_loaded", "modid": "oa"}], "type": "minecraft:gift", "pools": [pool(*quiet_kits()), pool(heavy), pool(carrier),
      pool(armor("combat_trousers", .05, {"knees": "knee_guards"}, "black")), pool(*cloth("balaclava", "black")), pool(*cloth("tactical_gloves", "black")), pool(*cloth("assault_pack", "black")),
      pool(item("oa:grenade_frag", 1, 2)), *taken]})
write("black_guard_without_guns", {"type": "minecraft:gift", "pools": [pool(item("minecraft:netherite_axe")), *taken]})

helmets_guard = [armor("ballistic_helmet", wear) for wear in (.15, .3)]
# Shift's End: the only thing that gets through the metal doors. Players are in adventure mode, so it has to say what it may break.
SHIFTS_END = {"minecraft:custom_name": {"translate": "gear.ot.shifts_end", "italic": False}, "minecraft:can_break": {"blocks": "#ot:metal_doors"},
              "minecraft:tool": {"rules": [{"blocks": "#ot:metal_doors", "speed": 12, "correct_for_drops": True}]}}
boss_helmet = armor("heavy_helmet", .15, {"visor": "face_shield", "ears": "ear_protection"}, "urban")
boss_carrier = armor("plate_carrier", .15, {"front": "plate_ceramic_heavy", "back": "plate_ceramic_heavy"}, "urban")
write("foreman", {"neoforge:conditions": [{"type": "neoforge:mod_loaded", "modid": "oa"}], "type": "minecraft:gift", "pools": [pool(item("oa:sledgehammer", components=SHIFTS_END)), pool(boss_helmet),
      pool(boss_carrier), pool(armor("combat_trousers", .1, {"knees": "knee_guards"}, "urban")), *taken]})
write("foreman_without_guns", {"type": "minecraft:gift", "pools": [pool(item("minecraft:iron_axe", components=SHIFTS_END)), pool(item("minecraft:iron_chestplate")), pool(item("minecraft:iron_helmet")), *taken]})
kits = [{"type": "minecraft:loot_table", "weight": often, "value": kit(build, rounds, chambered, round_, more, wear, 1)} for build, often, rounds, chambered, round_, more in WARDEN_GUNS if build in ("zk47", "g12_tactical") for wear in KEPT]
write("foreman_guards", {"neoforge:conditions": [{"type": "neoforge:mod_loaded", "modid": "oa"}], "type": "minecraft:gift", "pools": [pool(*kits), pool(*helmets_guard), pool(armor("soft_vest", .15)), *food]})
write("foreman_guards_without_guns", {"type": "minecraft:gift", "pools": [pool(item("minecraft:iron_axe")), *food]})


def named(key, lore=None):
    return {"minecraft:custom_name": {"translate": f"gear.ot.{key}", "italic": False}} | ({"minecraft:lore": [{"translate": lore}]} if lore else {})


def gun(build, rounds, round_, mag, wear=.05, name=None, lore=None, spares=(2, 3)):
    table = kit(build, rounds, True, round_, (mag, *spares), wear, 1)
    if name:
        entry = table["pools"][0]["entries"][0]
        set_components = entry["modifier"][-1] if isinstance(entry["modifier"], list) else entry["modifier"]
        set_components["components"] |= named(name, lore)
    return {"type": "minecraft:loot_table", "value": table}


def plated(part, pattern, plate, name=None):
    entry = armor(part, .05, {"front": plate, "back": plate}, pattern)
    if name:
        entry["modifier"]["components"] |= named(name)
    return entry


def boss(name, *pools):
    write(name, {"neoforge:conditions": [{"type": "neoforge:mod_loaded", "modid": "oa"}], "type": "minecraft:gift", "pools": list(pools)})
    write(name + "_without_guns", {"type": "minecraft:gift", "pools": [pool(item("minecraft:iron_sword")), pool(item("minecraft:iron_chestplate")), *taken]})


def helmet(pattern):
    return pool(armor("heavy_helmet", .05, {"visor": "face_shield", "ears": "ear_protection"}, pattern))


MARLOWE = "item.ot.marlowe.engraving"
boss("jack", pool(gun("iw60", 100, "round_556_fmj", "iw60_box", name="marlowe_jack", lore=MARLOWE, spares=(1, 2))), pool(plated("plate_carrier", "olive", "plate_ceramic")), *taken)
boss("ruth", pool(gun("g12_tactical", 7, "round_12_buck", "round_12_buck", name="marlowe_ruth", lore=MARLOWE, spares=(14, 20))), pool(plated("plate_carrier", "navy", "plate_ceramic")), *taken)
boss("dean", pool(gun("ap30_hunter", 5, "round_762x51_fmj", "ap30_magazine_short", name="marlowe_dean", lore=MARLOWE)), pool(plated("plate_carrier", "tan", "plate_poly")), *taken)
boss("varga", pool(gun("iw4_rails", 30, "round_556_ap", "iw4_magazine")), helmet("black"), pool(plated("plate_carrier", "white", "plate_ceramic_heavy", "colonels_plate")),
     pool(item("oa:grenade_frag", 1, 2)), *taken)
boss("varga_guard", pool(gun("ap30_hunter", 5, "round_762x51_ap", "ap30_magazine_short", wear=.1)), pool(*helmets_guard), pool(plated("plate_carrier", "olive", "plate_ceramic")), *food)
boss("sexton", pool(gun("g12_tactical", 7, "round_12_buck", "round_12_buck", spares=(14, 20))), pool(item("oa:entrenching_shovel", components=named("gravedigger") | {"minecraft:enchantments": {"ot:stun": 1}})),
     helmet("black"), pool(plated("plate_carrier", "black", "plate_ceramic_heavy")), *taken)
boss("widow", pool(gun("ap30_hunter", 5, "round_762x51_match", "ap30_magazine_short", name="vigil", spares=(3, 4))), pool(armor("soft_vest", .1, None, "black")), *taken)
boss("powderman", pool(gun("zk47", 30, "round_762_fmj", "zk47_magazine")), pool(item("oa:assault_rig", components={"oa:pattern": "tan"} | named("short_fuse"))), helmet("tan"),
     pool(plated("plate_carrier", "tan", "plate_ceramic")), pool(item("oa:grenade_frag", 5, 7)), *taken)
boss("conductor", pool(gun("m9c_full", 17, "round_9_ap", "m9c_magazine", name="last_train", spares=(3, 4))), pool(armor("ballistic_helmet", .05, {"mount": "night_vision"}, "black")),
     pool(plated("plate_carrier", "black", "plate_ceramic")), *taken)

# Snipers: a long rifle, a soft vest and little else
write("hunters", {"neoforge:conditions": [{"type": "neoforge:mod_loaded", "modid": "oa"}], "type": "minecraft:gift", "pools": [
      pool(*[{"type": "minecraft:loot_table", "value": kit(build, 5, True, "round_762x51_fmj", ("ap30_magazine_short", 2, 3), wear, 1)} for build in ("ap30_hunter", "ap30_quiet") for wear in KEPT]),
      pool(armor("soft_vest", .15, None, "woodland")), *taken]})
write("hunters_without_guns", {"type": "minecraft:gift", "pools": [pool(item("minecraft:iron_axe")), *taken]})

