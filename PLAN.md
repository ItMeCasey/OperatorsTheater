# Operator's Theater

Raid maps with loot, scavs, bosses and extracts, played against the clock.

- Mod id: `ot`
- First target: NeoForge 26.3, on Barely Core. Other loaders and versions are ported after the first release, when asked.
- License: MIT

# Operator's Theater: design plan

## What it does
Raid maps for the extraction shooter pack. Players deploy from a terminal into a fresh copy of a built map, search for loot, fight scavs, bosses and each other, and must reach an extract before the raid timer ends.

The one thing it must do well: a raid that starts clean, plays tense and ends fairly, on a map that feels hand built.

Mod id `ot`, repository `OperatorsTheater`, public, MIT.

## Content
- **Raid Terminal** block with the map screen: map list, settings, squad, ready, deploy countdown.
- **Raid key**: shows time left and the player's extracts for a few seconds.
- **First map: the abandoned factory**, 320 x 320, 30 minutes, 1 to 10 players, about 20 scavs, one boss. Several buildings, a rail yard, a boiler house, basement tunnels, a fenced yard.
- **Factory blocks:** stained and cracked concrete, brick, corrugated metal, rusted plate, catwalk, grating, ladder, railing, pipes, ducts, broken and whole industrial windows, metal and rolling doors, chain-link fence and barbed wire, pallets, barrels, shelving, machinery, work lights, signs, rails, rubble.
- **Plants:** dead grass, weeds through concrete, ivy, brambles, bare shrubs, dead trees.
- **Loot containers:** crate, weapon crate, toolbox, locker, filing cabinet, jacket, medical case, safe. Opening one takes a moment, then items are searched one by one.
- **Loose loot:** items lying on shelves and floors.
- **Enemies:** scav, raider (better gear and aim), factory boss with two guards.
- **Secure pouches:** items in 2, 4 and 6 slots, crafted or found. Kept on death with their contents. Weapons, armor and other pouches do not fit.
- **Keys** and a **power lever** for extracts and locked rooms.
- **Map editor** for operators: a marker tool and screen, a save command and a test-raid command.

## How it plays
**Maps and copies**
- Each map is its own dimension with its own sky, fog, light and clock. Weather is server-wide in vanilla, so per-map weather is our own code.
- A map is a template: its chunks, a marker file and a settings file. Largest size 2048 x 2048.
- A raid gets a free plot in the map's dimension, far enough from others that nothing is seen or heard across. The dimension's chunk generator fills chunks from the template as they load, so there is no copy to wait for. A plot is used again only after its old chunks are erased, so raids stay near the middle of the dimension and the files do not grow.
- Outside the map's edge is empty and cannot be entered.
- The number of raids running at once is capped by config.

**Settings file per map (datapack JSON):** raid length, player and squad limits, friendly fire and PvP, time of day, weather, spawn groups, extracts, loot tables, scav numbers and waves, boss chance and escort, entry cost or key, late join window.

**Markers:** player spawn (grouped, so squads start apart), extract zone, loot container, loose loot, scav spawn, patrol point, boss spawn, sniper spot, locked door, named area. Each has a chance, a group and conditions. Players never see them.

**Raid flow**
- Terminal, pick map, squad, ready, countdown, deploy. The place left from is remembered, and extracting returns there.
- Extracts: always open; open by chance, marked with a flare or light; needing power or a key; paid vehicle that waits, then takes everyone in it, once per raid.
- Leaving takes a few seconds in the zone; taking damage does not reset it, stepping out does.
- Death: everything but the secure pouch stays on a lootable body. The player goes home.
- Timer at zero: missing in action, the same as death.
- Disconnect: the body stays and can be killed. The player may rejoin until the raid ends, then is missing in action.
- A server stop or crash during a raid ends it and gives players back what they carried in. Gear is saved on deploy for this. Known limit: gear that was handed to somebody who extracted before the stop is then there twice, because its owner gets back all they came with.
- A raid ends when nobody is left in it or the timer runs out.
- Nothing can be placed or mined in a raid. Blocks in `oa:fragile` break.

**Enemies:** human mobs using Operator's Armory guns, magazines and armor. They patrol, hear shots, search, take cover, reload, call others and drop what they carry. Aim gets worse with distance, movement and darkness. The boss has a fixed area, his own gear and a spawn chance.

**Loot:** loot tables per container kind and per area, with a chance per spot, rolled once per raid. Never refilled during a raid.

**Building the maps:** Claude builds each map with scripts (terrain, buildings, detail, markers). Casey changes it in the game with the editor and saves. Once Casey has saved a map, the saved template is the master: scripts only patch named areas and never rebuild over those changes.

## First iteration
The whole raid loop on NeoForge 26.3, in this order:
1. Dimension, template saving, fresh copies and cleanup, proven with a gray test map.
2. Terminal, squads, deploy, timer, extracts, death, pouch, disconnect and crash handling.
3. Marker editor, settings file, loot containers and loose loot.
4. Factory blocks and plants, then the factory map.
5. Scavs, raiders and the boss.
6. Recipes, config, BEI/JEI/REI/EMI, SMWTI or Jade, ModJS, then the KubeJS bridge.

## Map settings file

`data/<namespace>/raid_settings/<map>.json`, next to the map's `raid_map/<map>.zip`. A map without one is not listed at the terminal. X and Z count from the map's lowest corner, Y is the real height.

| Key | Meaning | Default |
|---|---|---|
| `minutes` | length of a raid | required |
| `squads`, `squad_size` | how many squads fit, and how big they may be | 1, 4 |
| `players` | most players in one raid, all squads together | no limit |
| `countdown` | seconds a ready squad waits for others | 15 |
| `pvp`, `friendly_fire` | may squads hurt each other, may squad mates | true, true |
| `spawns` | `pos`, `yaw`; each squad gets its own while there are enough | required |
| `extracts` | `id`, corners `from` and `to`, `seconds` to stand in it (7), and optionally `chance` (open only in some raids, marked by smoke), `lever` (must be on), `key` (item carried and kept), `price` (`item`, `count`: use the item inside, then it leaves once with everybody in it) | required |

Names are the language keys `raid_map.<namespace>.<map>` and `raid_map.<namespace>.<map>.way.<id>`. If no extract would be open in a raid, the first one is.

In the map's dimension file, the generator's `"surround": true` repeats the map's outermost chunks around it, so that nobody sees the edge of the world.

## The factory
Built by script; `python scripts/factory_map.py` writes `raid_map/factory.zip` and `raid_settings/factory.json`, and stops if a player could not walk to every building, spawn, extract and the power switch. `--picture` draws it from above to `build/factory_map.png`. `scripts/mapkit.py` holds what the next maps can use too. `scripts/surfaces.py` and `scripts/factory.py` make the blocks' textures and models.

- **North:** rail yard with wagons, a platform and an engine shed; the tracks leave through tunnels in both hills.
- **Middle:** boiler house and chimney, main hall with a walkway and foreman's rooms, a bridge to the three-floor office, the tank farm.
- **South:** workers' quarters, warehouse, container yard, main gate with a guard house.
- **Below:** tunnels between the boiler house, hall, office, warehouse and container yard, with a cellar, a shelter and a pump room.

| Extract | Where | Needs |
|---|---|---|
| Rail Tunnel | east end of the tracks | nothing |
| Storm Drain | west end of the tunnels | nothing |
| Wall Breach | west wall | open in half of the raids |
| Main Gate | south | power, switched on in the boiler house |
| Van | south road | 5 emeralds, until there is raid money |

## Room for many servers
Asked for by Casey, 2026-12-24: leave space for cross-server joins, so that a network can handle thousands of players. One server can never hold that many, so it grows by adding servers. The first version runs everything on one server; the parts below are kept apart from the start so the network version adds to the code instead of rewriting it.

- **Two jobs.** A *home* is where players live and use the terminal. A *raid host* runs raid copies. One server does both by default; on a network, many raid hosts serve the homes.
- **Raids are named by a UUID,** never by a player, a plot or a server. Built: `PlotBook` and `RaidPlots`.
- **The terminal asks for a raid, it does not open one.** A request (map, squad, player ids) goes to a raid finder, which answers with a ticket: raid, host address, players, expiry. On one server the finder is local.
- **Moving players** uses what vanilla has: the transfer packet sends a player to another address and a cookie goes with them. A cookie holds at most 5 KB, so it carries only a signed ticket, never gear. Raid hosts must accept transfers in their server settings.
- **Gear has one owner at a time.** Everything a player carries into a raid is put in a vault under the raid's UUID and taken out once, by the raid host; what they come home with goes back the same way. On one server the vault is a file in the world. This is also what gives gear back after a crash, and what stops copies of items.
- **Raid results** (extracted, died, missing) are a record the home reads when the player returns, so it does not matter whether the home was running when the raid ended.
- **Every server needs the same maps.** A ticket names the map file's checksum, and a host with another version refuses it.
- Not decided: what the servers share the finder and vault through (a database is the likely answer). That is chosen when the network version is built.

## Later
- Cross-server raids: shared raid finder, shared vault, signed tickets, transfers.
- Private hideout dimension with stash space.
- Scav runs with random gear.
- More maps: forest and logging camp, coastal town, military base.
- Traders, insurance, tasks.
- 26.4 and other loaders, together with Operator's Armory.

## Dependencies
- Required: Barely Core, Operator's Armory, Arc Effects.
- Optional: BEI, JEI, REI, EMI, SMWTI, Jade, ModJS, KubeJS.
- Operator's Armory needs a change first: its bullets only accept a player as the shooter (`Bullets.fire` takes a `ServerPlayer`). Letting mobs fire is done in Armory and released there before scavs are built.

## Look
- Blocks and props follow the Operator's Armory models: detailed box models, muted industrial colors, square corners, no glow or hazard bands from the Arc series.
- Factory: overcast, light fog, rust, brick and concrete, weeds breaking through.
- Arc Effects for extract flares, sparks, steam and fires.
- Sounds: real CC0 recordings first, picked by Casey.

## Questions asked
- Q: Public or private repository? A: Public.
- Q: Which Minecraft version? A: 26.3 only for now.
- Q: Should each map be its own dimension, and how do raids use it? A: Yes; a fresh copy per raid.
- Q: How do players get into a raid? A: Raid terminal block.
- Q: What does it build on? A: Operator's Armory and Arc Effects.
- Q: What is lost on death? A: All but a secure pouch.
- Q: Who fights? A: Set per map.
- Q: What are scavs and bosses? A: New human enemies with guns.
- Q: Who builds the maps? A: Claude does it all and Casey makes changes.
- Q: First map? A: Abandoned factory, 320 x 320, 30 minutes.
- Q: Largest map? A: 2048 x 2048.
- Q: Can players change the map in a raid? A: Only breakable things.
- Q: Name? A: Operator's Theater.
- Q: Timer at zero? A: Missing in action.
- Q: Extracts? A: Always open, sometimes open, power or key, paid vehicle.
- Q: Where do players live between raids? A: The normal world for now; a private hideout later.
- Q: Raid HUD? A: On a key press.
- Q: Loot spots? A: Containers and loose items.
- Q: Scav runs? A: Later.
- Q: Guide book? A: No.
- Q: Secure pouch? A: An item to craft or find, in sizes.
- Q: Disconnect in a raid? A: Body stays, can rejoin.
- Q: First playable version? A: One full raid loop.
- Q: Many servers? A: Include space for cross-server joins, in case somebody wants to handle thousands of players (Casey, 2026-12-24).

## Compatibility (required for the first release)

- [ ] BEI, JEI, REI, EMI (whatever this Minecraft version and loader has), or "adds no items, blocks, fluids or recipes"
- [ ] SMWTI or Jade, or "adds no blocks or entities"
- [ ] ModJS global, then the KubeJS bridge and datapack JSON
