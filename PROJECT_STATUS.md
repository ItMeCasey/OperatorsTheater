# Project Status
<!-- status-format: 1 -->
Updated: 2026-12-26
Summary: Raid maps with loot, scavs, bosses and extracts, played against the clock.
Spend: ElevenLabs credits (voice lines)

## Foundation
- [x] Repository, pinned scaffold and Command Center entry (w:1)

## First iteration
- [x] Map dimensions, saved maps, a fresh copy for every raid and its cleanup, server self test passed across a restart (w:5)
- [~] Workshop commands: make, visit, save and reset a map; visit and save used in a client, make and reset not yet (w:2)
- [x] Raid terminal, squads and deploy; the lobby hands a ticket to the raid host, which can later be on another server (w:4)
- [x] Raid timer, four kinds of extract, death, missing in action, disconnect, self test passed and one raid run in a client (w:5)
- [~] Gear vault: gear saved on deploy and given back when a raid is cut short; the test drops raids from memory, a killed server is not tested, and gear handed to somebody who extracted before a crash can exist twice (w:3)
- [~] Gear vault and death rule cover the rig, backpack and secure container of Operator's Armory; compiled, not yet run in a game (w:2)
- [~] Marker editor and map settings file: Marker Tool written and compiled, not yet used in a game (w:4)
- [x] Places for loot on all six maps: containers of 20 kinds and loose things, a random number per area in each raid, self test passed (w:3)
- [x] A hook that hands a raid's drawn places to the loot mod, self test passed (w:2)
- [~] Without a loot mod, barrels and things on the floor at the drawn places, with vanilla goods or Armory's gear (w:2)
- [~] Events for other mods: raid started, ended, extracted, died (w:1)
- [~] The paid way out costs Operator's Exchange's scrip when it is installed, 5 emeralds without (w:1)
- [~] Deploying and pulling a lever's state no longer stall the server while a chunk loads (w:2)
- [ ] Operator's Exchange puts its containers and loot there; they are made in that mod (w:2)
- [x] What the army left: tank, troop carrier, scout car, field gun, crashed helicopter and gear, in checkpoints, camps, gun positions and crash sites, and roadblocks all along the metro, self test passed and seen in a client (w:4)
- [x] Realistic vehicles: shapes and weathered paint of all wrecks, seen in a client (w:3)
- [x] Blocks for the maps: 223 with plants, seven wrecks, furniture, lights, fences, Conex boxes, barrels and power poles, seen in a client (w:5)
- [~] Factory map, 320 x 320: buildings, tunnels, spawns and five extracts done, a raid on it passes the self test and it was seen in a client; loot and enemy spots come with those steps (w:5)
- [~] Harbor, Dam, Old Town, Quarry and Metro: built with proven chokepoints, water, tight and dark places, hills, clutter, a railway through three of them and the factory, and a landscape outside each map's edge, a raid on each passes the self test and all were seen in a client; loot and enemy spots come with those steps (w:5)
- [~] Operator's Armory lets mobs fire its guns (`MobGuns`): built and self tested there, not released (w:2)
- [x] Factions, AI groups and a boss for each map planned with Casey in FACTIONS.md (w:1)
- [x] Voice lines for all groups and bosses: 375 clips approved by Casey, plus pain and death sounds for Strays, Wardens and Crows, in the mod with subtitles, and the code that speaks them passes the self test; the enemies that use it come with their own step (w:3)
- [~] Player factions: stored per player, set by an operator with `/ot faction`, and the AI reacts to the whole squad; picking one on joining and the price to change are missing (w:3)
- [x] Strays: six looks, worn Armory guns, voices, their fighting, fear and reactions, bands of them in raids on all six maps, and others who come for the fallen; self tested with and without Armory and seen in a client (w:3)
- [x] Wardens: uniform and Armory armor, squads that guard or walk a round at the good loot, their reactions, and relief for the fallen, on all six maps; self tested with Armory and seen in a client (w:3)
- [x] Crows: look and Armory gear with packs, squads that go for loot, flanking, grenades, taking from the dead, and relief, on all six maps; self tested with Armory and seen in a client (w:3)
- [~] Black Guard: look and gear, late arrival with a horn on all six maps; train horn; compiled and unit tested only (w:3)
- [~] The first boss, the Foreman, with guards, the power cut and Shift's End on Factory; compiled and unit tested only (w:3)
- [~] The other five bosses (Marlowes, Colonel Varga, Widow and Sexton, Powderman, Conductor) with their drops; compiled and unit tested only (w:4)
- [~] Picking a faction on joining, and changing it for a price; compiled and unit tested only (w:2)
- [~] Hunters: snipers of no side on high spots of all six maps; compiled and unit tested only (w:2)
- [~] Player statistics and 40 data-driven skills (Raid worlds), with Tasks (read from Operator's Exchange), Skills and Stats tabs on the gear screen; compiled and unit tested only (w:3)
- [~] Found-in-raid marks on all raid loot, and raid statistics; compiled and unit tested only (w:2)
- [ ] Require Operator's Armory from the droplet Maven once it is released, and call `MobGuns` directly instead of by name (w:1)
- [~] Recipes and config: a recipe for the raid terminal and ot-common.toml; compiled only (w:2)
- [~] Unit tests and headless self test pass locally: they do for what is built (w:2)
- [ ] Casey has played it and approved it (w:1)

- [~] Player map with position and ways out, on M; compiled, not yet seen in a game (w:3)
- [~] After-raid screen: time, kills, what was gained and who killed; compiled, not yet seen in a game (w:2)
- [~] Weather drawn for each raid and ambience from the game's sounds on all six maps; compiled, not yet heard or seen in a game (w:2)
- [ ] Music for the terminal and the players' home; the home does not exist yet (w:1)
- [~] Load test with several full raids at once: written, not run (w:2)
- [~] Locked rooms, keys and safes, two rooms on each of the six maps; maps pass their walk-through checks, doors and keys not yet tried in a game (w:3)
- [~] Raid world type, its starting room and the question other mods ask; compiled only (w:3)
- [~] Raid clock with day and night times, night sky, enemies and rewards; compiled only (w:3)
- [~] Night gear for enemies: night vision, thermal and IR flares; the poncho waits for Armory (w:2)

## Squads, insurance, scav runs and AI operators
- [~] Squads in a raid: list of mates with health and who is down, away or out, a mark over each that darkness does not hide, no name tags; inviting and leaving were at the terminal already; compiled, not yet run in a game (w:2)
- [~] Insurance: cover bought at the raid terminal, what still lies on the owner's body comes back after a delay, `api.Insurance` for Exchange's traders; compiled only (w:3)
- [~] Scav runs: a free raid alone with a drawn kit, on a cooldown, own gear kept in the vault, loot kept on extract; compiled only (w:3)
- [~] AI operators in empty player places: small squads that roam the loot, fight everybody else and leave by a way out; compiled only (w:4)
- [ ] Exchange's traders sell the insurance (w:1)
- [~] Escape in a raid offers only Return to Raid, Settings and Leave Raid (missing in action); compiled only (w:1)
- [~] A disconnected player's body keeps gear, health and Infirmary wounds, bleeds on, can be killed and looted, and its owner gets the report on return; compiled only (w:2)
- [~] Raid and death report: a body with the hits taken, each with zone, damage, weapon, round, distance and attacker, what killed, and the raid's statistics and tasks progressed; compiled only (w:3)
- [~] A fallen player watches living squad mates in first person, then gets the report; compiled only (w:3)
- [~] Raid weather: forecast, changes, clouds, lightning, fog, effects on enemies; compiled only (w:3)
- [~] Config screen and tuning settings; compiled only (w:2)
- [~] Enemy hearing; compiled only (w:3)
- [~] Rain drops on the screen; compiled only, shader not seen (w:2)

## Later
- [ ] Cross-server raids for networks: shared raid finder, shared vault, signed tickets, transfers (w:5)

## Safehouse
- [x] Station models of all tiers, parts, rare finds, station data and floor layout exported by `scripts/safehouse_assets.py`, not yet seen in game (w:3)
- [~] Each player's own floor, built once and kept, with flats that open and rooms that change state; friends by `/safehouse`; compiled and unit tested only (w:5)
- [~] Stations: tiers with costs, times, power and jobs, storage and scout trips; storage is not sorted by kind; compiled and unit tested only (w:5)
- [~] Links: rare finds in safes, parts in raid loot, workbench, terminal and telephone, rest, gym and range effects, Kitchen hidden without Infirmary. Done: finds and parts in the loot without a loot mod, workbench and terminal, healing, a daily gym set training legs and arms, range hits training gun skills with a daily cap; missing: stamina effects of Bedroom, Gym and Range as the design words them, Radio Corner raid details, running and moving targets, meal bonus, telephone (Exchange has no block for it) (w:4)
- [~] A Raid world starts every player in their Safehouse; compiled and unit tested only, no Raid world opened (w:2)

## Branding and listing
- [x] Icon picked, banners, description and listing (w:2)
- [ ] CurseForge project created and id recorded (w:1)
- [ ] Wiki built (w:2)
- [ ] Wiki live (w:1)

## Testing and release
- [ ] Shared CI installed and green (w:1)
- [~] Recipe viewer and in-world info integrations: drop pages in BEI, JEI and REI, the group in SMWTI and Jade; compiled only, not seen with any of them (w:3)
- [~] ModJS global and KubeJS support; unit tested without them, not run with them (w:3)
- [ ] First beta on CurseForge (w:1)
