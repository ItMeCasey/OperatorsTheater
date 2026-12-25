"""Writes what the places for loot hold when no loot mod is installed: data/ot/loot_table/loot. Run after changing a list here.

The tables with _armory are used when Operator's Armory is there, the others without it.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "version-26.3/src/main/resources/data/ot/loot_table/loot"


def item(name, weight, low=1, high=1):
    entry = {"type": "minecraft:item", "name": name if ":" in name else f"minecraft:{name}", "weight": weight}
    if (low, high) != (1, 1):
        entry["modifier"] = {"type": "minecraft:set_count", "count": {"type": "minecraft:uniform", "min": low, "max": high}}
    return entry


GOODS = [item("bread", 12, 1, 4), item("cooked_beef", 6, 1, 3), item("baked_potato", 6, 1, 4), item("apple", 6, 1, 3), item("torch", 8, 2, 12), item("string", 6, 1, 6), item("paper", 6, 1, 8),
         item("iron_nugget", 10, 2, 12), item("iron_ingot", 6, 1, 4), item("copper_ingot", 6, 1, 6), item("redstone", 4, 1, 6), item("coal", 6, 1, 6), item("glass_bottle", 4, 1, 2), item("leather", 3, 1, 3)]
TABLES = {
    "general": ([1, 4], GOODS),
    "medical": ([1, 3], [item("paper", 10, 1, 6), item("string", 10, 1, 6), item("white_wool", 6, 1, 3), item("glass_bottle", 8, 1, 3), item("honey_bottle", 4), item("golden_apple", 1), item("glistering_melon_slice", 3, 1, 2)]),
    "valuables": ([1, 3], [item("emerald", 12, 1, 4), item("gold_nugget", 10, 3, 12), item("gold_ingot", 5, 1, 3), item("diamond", 1), item("clock", 3), item("compass", 3), item("map", 3)]),
    "weapons": ([1, 3], [item("arrow", 12, 4, 16), item("gunpowder", 8, 2, 8), item("iron_sword", 2), item("iron_axe", 2), item("crossbow", 2), item("shield", 2), item("iron_helmet", 1), item("iron_chestplate", 1)]),
    "weapons_armory": ([1, 3], [*(item(f"oa:round_{r}", w, low, high) for r, w, low, high in (("9_fmj", 10, 8, 30), ("9_jhp", 5, 8, 24), ("12_buck", 6, 4, 10), ("12_bird", 6, 4, 12), ("357_fmj", 4, 6, 18),
                                                                                                  ("556_fmj", 4, 10, 30), ("762_fmj", 4, 10, 30), ("762x51_fmj", 2, 5, 15))),
                                 *(item(f"oa:{n}", w) for n, w in (("m9c_magazine", 4), ("m9k_magazine", 2), ("zk47_magazine", 2), ("knife_combat", 3), ("knife_push", 2), ("crowbar", 2), ("grenade_frag", 1), ("grenade_smoke_white", 2),
                                                                   ("soft_vest", 1), ("bump_helmet", 1), ("light_rig", 2), ("sling_bag", 2), ("day_pack", 1), ("armor_repair_kit", 1), ("cleaning_kit", 2), ("secure_pouch", 1)))]),
}

OUT.mkdir(parents=True, exist_ok=True)
for name, ((low, high), entries) in TABLES.items():
    table = {"type": "minecraft:chest", "pools": [{"rolls": {"type": "minecraft:uniform", "min": low, "max": high}, "entries": entries}]}
    if name.endswith("_armory"):
        table = {"neoforge:conditions": [{"type": "neoforge:mod_loaded", "modid": "oa"}], **table}
    (OUT / f"{name}.json").write_text(json.dumps(table, indent=1) + "\n", encoding="utf-8", newline="\n")
# what lies about: mostly goods, now and then something better
loose = [{"type": "minecraft:loot_table", "value": "ot:loot/general", "weight": 16}, {"type": "minecraft:loot_table", "value": "ot:loot/valuables", "weight": 1}]
(OUT / "loose.json").write_text(json.dumps({"type": "minecraft:chest", "pools": [{"rolls": 1, "entries": loose}]}, indent=1) + "\n", encoding="utf-8", newline="\n")
print(len(TABLES) + 1, "tables")
