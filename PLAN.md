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
- **Loot containers:** made in Operator's Exchange; Theater marks where they can be.
- **Loose loot:** items lying on shelves and floors.
- **Enemies:** scav, raider (better gear and aim), factory boss with two guards.
- **Secure containers:** Operator's Armory's Secure Pouch, Case and Container (2, 4 and 6 slots), kept on death with their contents. Theater does not make its own. The worn rig, backpack and secure container are player attachments of `oa` (`com.itmecasey.oa.item.Carry`), not part of the vanilla inventory, so the gear vault and the death rule must handle them too: rig and backpack are lost with what is in them, the secure container stays. Names: `Carry.all(body)`, `Carry.get(body, place)`, `Carry.set(body, place, stack)` with `Carry.RIG`, `Carry.BACK`, `Carry.SECURE`; a stack holds its contents, and a changed one is put back with `set`. Armory drops rig and backpack through `LivingDropsEvent`. Clothing is separate, in `Wardrobe`. This waits until the Armory version with them is on the Maven.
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
- Death: everything, the worn rig and backpack included, stays on a lootable body; only the secure container goes home with the player.
- Timer at zero: missing in action, the same as death.
- Disconnect: the body stays with its gear, health and, with Infirmary, limbs and bleeding, and can be killed and then looted. Its chunk is kept running so that leaving stops no bleeding. The player may rejoin until the raid ends and keeps what the body took; after the body was killed they get the death report; after the raid ended they are missing in action. The report of one who was away is kept only while the server runs.
- In one's own world (singleplayer, or the host of a LAN game) quitting, closing or crashing in a raid is missing in action when the world is opened again, since no raid can go on without the game. On a dedicated server a stop or crash still gives the gear back.
- Escape in a raid offers only Return to Raid, Settings (the game's own options) and Leave Raid, which is missing in action at once, with no body left. The raid does not pause.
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
Built by script; `python scripts/factory_map.py` writes `raid_map/factory.zip` and `raid_settings/factory.json`, and stops if a player could not walk to every building, spawn, extract and the power switch. `--picture` draws it from above to `build/factory_map.png`. `scripts/mapkit.py` holds what the next maps can use too. `scripts/surfaces.py` and `scripts/blocks.py` make the blocks' textures and models.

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
| Van | south road | 5 emeralds; 300 scrip with Operator's Exchange |

## The other maps
Asked for by Casey, 2026-12-24: five more, not all square, some with water, with places that force players and scavs together. Each has its own script (`scripts/harbor_map.py` and so on) on top of `scripts/parts.py`.

| Map | Size | Minutes | Players | Divided by | Ways across |
|---|---|---|---|---|---|
| Harbor | 512 x 256 | 40 | 12 | a canal | swing bridge, lock gate, the train on the railway bridge, tunnel under the water, swimming |
| Dam | 256 x 480 | 40 | 12 | a drop of 40 blocks | cliff road, stairs inside the dam, cliff stairs |
| | | | | the river below | gallery in the dam, cliff stairs, footbridge, road bridge, swimming |
| Old Town | 368 x 352 | 35 | 12 | a river | old bridge, main bridge, weir, tunnel from church to market, swimming |
| Quarry | 272 x 432 | 35 | 10 | the pit | haul roads, conveyor gallery, mine |
| | | | | the pond in it | two causeways, over the rim, swimming |
| Metro | 512 x 112 | 25 | 8 | west tunnels | train, flooded tunnel, service corridor |
| | | | | east tunnels | rockfall, checkpoint, cable corridor |

Every map has five extracts: at least two that are always open, one paid van or boat, one that needs the power switched on, and one that is open in half of the raids.

Not everything is open or lit (Casey, 2026-12-24). Every one of the five has places that are tight, dark or both: ducts one block wide, cellars cut up by walls, broken lamps in the ship's aft holds, the train, the rockfall, the cable corridor and the sewer, and a crawlway beside the quarry's mine. None of them adds a way across that is not in the table; the quarry's crawlway counts as part of the mine.

One railway joins four of the six (Casey, 2026-12-24): Factory, Harbor, Dam and Quarry. On each it comes out of a tunnel at one edge and leaves through one at the other, with dead engines and wagons along it (`railway`, `boxcar` and `engine` in `parts.py`). In the harbor a train fills the bridge over the canal, so the way across is through its dark wagons; at the dam the river has taken the middle of the bridge. The tunnels end at shut gates and lead nowhere; only the factory's is an extract.

Seven wrecks stand around on all six maps, most of them on the roads: burnt car, abandoned car, pickup, delivery van, army truck, fuel tanker and forklift. A wreck is one block type in many parts (`VehicleBlock`); `MapBlocks.java` holds its size and outline and `scripts/vehicles.py` its model, and the asset script complains when the two do not match.

An army was here and left (Casey, 2026-12-25). Its wrecks are a battle tank, an eight-wheeled troop carrier, a scout car, a field gun and a helicopter whose tail broke off. `army` in `parts.py` sets them out as scenes on level open ground: checkpoint, camp, gun position, tank, troop carrier and crash site. Each map lists the scenes it wants per area; one that finds no room is left out and the map script says so. The crash site has a tight version for maps with little open ground. Metro has no crash site; there the army held the line below ground, with a `roadblock` in both halls, on the platforms, in the tunnels, at the depot gate and on both streets.

All vehicles are painted by `scripts/weather.py`: every pixel is colored by where it lies on the vehicle, so camouflage, mud, rust, soot and worn edges run on from part to part. `VEHICLES` in `vehicles.py` holds the settings of each. All block pictures of the mod together fit into 4096 x 4096, which is why a vehicle's is 512 wide. Finished pictures are kept in `build/painted` and only made again when a vehicle or the painter changes. The result is plain model JSON for every loader.

The ground is not flat (Casey, 2026-12-24). `relief` in `parts.py` lifts open ground into hills after everything is built: a building goes up as a whole, roads climb in half steps, and water, rails and pits stay where they are. Whatever is placed before it is written for flat ground at the usual height.

What fills the maps, all asked for by Casey on 2026-12-24, comes from `parts.py`:
- **Clutter** (`mess`): trash, firewood, tires, barrels, plastic fluid totes, building material and old furniture, in groups along walls and singly.
- **Buildings**: trusses and catwalks under the roofs of tall halls (`rafters`), scaffolds, and furniture by room: kitchens, bedrooms, offices, stores.
- **Conex boxes** (`container`, `conexes`): some shut, some open with goods, some lived in, some stacked.
- **Lights**: street lamps, floodlights on masts, caged wall lamps, lamps under the trusses and red emergency lights. About half are broken, and in a place marked with `dark` all of them are.
- **Power poles** (`power_run`) with wires that sag and here and there have come down.
- **Fences** (`fence`, `yards`): chain link on steel posts with barbed or razor wire, precast concrete, sheet metal, boards, brick walls and hedges. No vanilla fence is used. Every yard has at least two ways in.
- **Plants**: trees with brown and green leaves, pines, bushes, stumps, fallen trunks and ten kinds of ground plants.

Outside the playable area there is a landscape 176 blocks wide on every side (`scripts/outskirts.py`): roads and water go on where the map ends, then come hills, woods, houses, halls, flats, chimneys, pylons and, off the harbor, ships. It is a second file, `raid_scenery/<map>.zip`, with a hole where the map is. Players are still pushed back at the map's edge. Build a map first and its scenery after it, because the scenery reads the edge of the finished map.

A map is only written when its script finds that:
- every start, extract, switch and building can be reached, and nobody can get stuck anywhere,
- no water would run off,
- the two sides of every divide meet only at the listed crossings, even for somebody who swims, climbs over railings or drops 22 blocks, and each crossing alone is enough.

## Where loot can be
Asked for by Casey, 2026-12-24: the loot itself is made in its own mod (Operator's Exchange), so Theater only has places for it. The container blocks, their contents and searching them are made there too. `scripts/loot.py` finds them on the finished map and writes `raid_loot/<map>.json`; the game reads it as `LootSpots.all()`, and the self test checks every spot in a raid.

- **Containers** have a kind, a place, a position and a direction. On free ground: toolbox, supply crate, weapon crate, ammo box, medical case, safe, duffel bag, suitcase, briefcase, cash register, jacket (hangs on a wall) and stash (under leaves beside a bush or a tree). With `"block": true` it is furniture or a wreck that is already there: filing cabinet, locker, drawers, wardrobe, fridge, electrical cabinet, trash, trunk of a car.
- **Loose loot** has a place and a position on a floor, table, desk, shelf, crate or counter.
- **Places** are named as in Operator's Exchange: house, shop, office, barracks, bank, bunker, server_room, manor, checkpoint. Theater adds industrial, outdoors and crash_site. Crash sites and checkpoints outdoors come from the army's scenes.
- A spot can always be reached, and a container on the floor never shuts a way. What is in them is up to the loot tables.
- Not all are filled (Casey, 2026-12-24). Spots belong to areas: a house, one floor of a larger building, or a square of open ground 48 blocks wide. `"areas"` in the file has a least and a most for each, at most 8 containers and 10 loose things (3 and 4 in a single house or small shop) and never more than half of its spots. Each raid draws a number between the two and that many spots by chance (`LootSpots.pick`, kept in `Raid.loot`).
- The loot mod gets them through `RaidLoot.onPlace(placer)`, registered while mods load. The placer is called with the level, the raid's UUID, the map, and the drawn containers and loose places of one chunk, in level positions, as soon as that chunk is loaded and once per raid. Nothing has to be cleaned up: the copy of the map is thrown away when the raid ends.

Without Operator's Exchange, `SimpleLoot` fills the places itself: a barrel at each free spot and items on the floor at loose spots, from the tables `scripts/simple_loot.py` writes. Furniture spots stay furniture.

Other mods learn of raids through `RaidEvents`: started, ended, extracted, died.

A player deploys once their start chunk has loaded, a few ticks after the raid opens; until then they keep their gear and are not in the vault.

**Raid map** (key M): `scripts/overview.py` draws each map from above out of its map file, Metro once for each floor; the server says where the copy and the ways out are. Run it again after a map is rebuilt.

**After a raid** the player gets a report: on a body, where bullets hit them, each with damage (or stopped by armor), weapon, round, distance and attacker; who killed them and with what; and time, kills, shots, hits, accuracy, headshot hits, damage dealt and taken, distance walked, containers and bodies searched, loot picked up, skill XP, tasks progressed, and on extraction the items gained and their value. During play nothing shows where a hit came from.

**Watching:** a player who dies while squad mates are alive watches them through their eyes (arrow keys change, Backspace stops) and gets the report afterwards. Nobody else can be watched and the camera cannot be moved. What a watcher sees has no held gun and none of the mate's HUD.

**Weather and ambience** come from `raid_mood/<map>.json`: weighted weather, one drawn per raid and shown to its players only, and sounds of the game heard now and then from around them.

**Load test:** `OT_LOAD=cap python scripts/server_check.py` fills raids up to `maxPlayersInRaids` and prints the tick times; a number instead of `cap` opens that many full raids. 12 full raids with 128 players took 89.8 ms a tick.

**Most players in raids:** `maxPlayersInRaids` in `ot-common.toml`, 20. Squads beyond it wait, and the terminal says Raids Full.

**Locked rooms:** each map has a vault (safes) and a store (gear), a small strongroom with a `locked_door` that only its key opens; once opened it stays unlocked for the raid. Each key lies somewhere on the map in half the raids. Their loot spots are in areas without limits, so every raid fills them.

**Marker Tool** (creative, operators, in a map's workshop): use on air to choose what it places, on a block to place it, sneaking to remove it. The changes are kept in the world folder, `ot/markers/<namespace>/<map>.json`, and replace the datapack's for that map; `/ot map unmark <map>` discards them.

**Raid world:** the world type Raid (`level-type=ot:raid`) makes an empty world with the player in a sealed room with the raid terminal, in adventure mode, until the Safehouse replaces the room (`RaidStart`). Other mods ask `com.itmecasey.ot.RaidWorld.is(server)`, or `current()` on either side. Operator's Armory's inventory lock is on there. No block outline is drawn there. A world made otherwise is not converted.

**Raid time:** raids have their own clock (`ot:raid`), not the world's day. A map is entered at one of two times shown on the terminal: one loops 06:00 to 18:00, the other is twelve hours later. It passes at `raidClockMinutesPerMinute` (7). Each raid's sky is sent to its own players. Night is 18:00 to 06:00; what it changes is in `data/<namespace>/raid_night/`. Some then wear Operator's Armory goggles, by faction: Strays rarely, the Black Guard and bosses most often (`loot_table/gear/night/`), which drop with their gear. Other mods ask `com.itmecasey.ot.api.Theater.raidNight(player)` and `raidTime(player)`.

**Weather:** each raid has its own. It starts with what the terminal forecasts and is drawn again every four to nine minutes. The kinds are `data/<namespace>/raid_weather/`, how often each comes on a map is its `raid_mood` file. Arc Effects, when installed, gives the clouds and lightning. Fog, rain, snow and dust cut how far enemies see and their shouts carry, out of doors only; lightning lights everything for a moment. Rain and thunder also cover noise.

**Drops on the screen:** rain collects and runs down the view, only at the edges with something over the eyes; dries under a roof. In the config.

**Hearing:** shots, blasts, steps (by surface, louder sprinting, none crouched), doors, glass and flares reach enemies at real distances (a block is a meter): near they come and fight, farther they turn alert and take cover, a few looking, farthest they only face it. Indoors, underground, rain and thunder cut range. Players too far for the sound itself hear it late, quiet and dull. All in the config.

**Settings:** `ot-common.toml`, also on a config screen in game. Besides faction, raid-count, insurance, scav and AI operator settings it has factors (1 keeps the data's numbers) on raids, enemies, night, weather, skills and Safehouse times. Tables stay datapack JSON.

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

## Squads, insurance, scav runs, AI operators
Asked for by Casey, 2026-12-25.

- **Squads** form at the terminal. In a raid nobody shows a name tag; squad mates are listed with their health or whether they are down, away or out, and each is marked on screen through darkness and walls.
- **Insurance** covers everything carried that does not stack, for one raid (`insureItemScrip` 200 with Exchange, else `insureItemEmeralds` 2 each). What still lies on the owner's body when the raid ends, or was on them when they went missing, can be claimed at the terminal after `insuranceReturnMinutes` (10). A mod with traders sells it instead through `com.itmecasey.ot.api.Insurance`. Not covered: a server killed mid-raid loses the cover of those who had died in it.
- **Scav runs:** alone, at once, on the picked map, with a kit from `gear/scav_run`, every `scavRunCooldownMinutes` (20). The player's own gear stays in the vault; on extraction the carried goods are added to it.
- **AI operators** (`aiOperators`, at most 6 a raid, only with PvP): squads of one to three at starts no player took, gear from `gear/operators`. They walk between loot places, shoot anybody outside their squad, take from bodies and after 40 to 80 percent of the raid make for an open way out.

## Later
- Cross-server raids: shared raid finder, shared vault, signed tickets, transfers.
- Private hideout dimension with stash space.
- More maps: forest and logging camp, coastal town, military base.
- Traders, tasks.
- 26.4 and other loaders, together with Operator's Armory.

## Dependencies
- Required: Barely Core, Operator's Armory, Arc Effects.
- Optional: BEI, JEI, REI, EMI, SMWTI, Jade, ModJS, KubeJS.
- Operator's Armory lets mobs fire through `MobGuns`, which is not released yet. Until it is, Theater finds it by name (`enemy/Arms.java`), and without it Strays carry axes and shovels. `OT_TEST_MODS` gives `scripts/server_check.py` the jars to test with.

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
- Q: Scav runs? A: Later; asked for on 2026-12-25 and built.
- Q: Guide book? A: No.
- Q: Secure pouch? A: An item to craft or find, in sizes.
- Q: Disconnect in a raid? A: Body stays, can rejoin.
- Q: First playable version? A: One full raid loop.
- Q: Many servers? A: Include space for cross-server joins, in case somebody wants to handle thousands of players (Casey, 2026-12-24).

## Compatibility (required for the first release)

- [x] BEI, JEI, REI, EMI (BEI, JEI, and REI plugins implemented: `TheaterBeiPlugin`, `TheaterJeiPlugin`, `TheaterReiPlugin`; EMI has no NeoForge 26.3 build)
- [x] SMWTI or Jade, or "adds no blocks or entities" (SMWTI and Jade plugins implemented: `TheaterSmwtiPlugin`, `TheaterJadePlugin`)
- [x] ModJS global, then the KubeJS bridge and datapack JSON (`ModJsBridge`, `KubeJsBridge`, `OtApi`, `OtApiTest` implemented)
