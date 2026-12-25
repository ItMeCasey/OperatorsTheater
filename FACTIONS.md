# Factions and bosses: design plan

Names, factions and bosses were settled with Casey on 2026-12-24. The price of changing faction was picked while building and can change. The numbers per map are a first proposal.

## Asked for by Casey, 2026-12-24
- Three player factions: US/UK, Slavic and Asian. A player picks one on joining the server. It gives no buffs or nerfs; it only decides how other factions react.
- AI factions in rising strength: scavengers with cheap, old, worn gear; a tougher group with new gear; a tougher one still that came in to loot the area; an elite organization with the best gear.
- One boss per map: some alone, some more than one, some with minions. Bosses are hard to beat and stand at the top of the food chain, above players.

## Setting
Varga, a closed-off industrial region on one dead railway. Everyone left, then everyone came back for what was abandoned.

## Player factions

| | Name | Who they are | Look |
|---|---|---|---|
| US/UK | Longstone Group | corporate contractors, polished and expensive | tan and desert camouflage, field caps, ballistic glasses |
| Slavic | Rubezh | former border troops who know the region | olive and woodland camouflage, balaclavas |
| Asian | Kuroshio | pan-Asian maritime security firm | navy and urban camouflage, goggles, clean and matching |

## AI factions, weakest to strongest

| Name | Who they are | Look and behavior |
|---|---|---|
| Strays | locals who never left | mismatched clothes, worn guns, no plates; they shout, panic and run |
| Wardens | the garrison that stopped taking orders | matching woodland, red armband, ballistic helmets; they hold positions and patrol |
| Carrion Company, "Crows" | outsiders who came to strip the place | gray gear, shemaghs, big packs, a painted crow; they flank, use grenades and loot bodies |
| Black Guard | nobody knows who sends them | all black, face shields, no patches; suppressed guns, AP rounds, level 5 plates; they never speak |

The Black Guard is a rare event: a train horn sounds late in the raid, then a squad comes in. On Factory, Harbor, Dam and Quarry it walks out of the shut rail tunnels; in Old Town it comes through the church tunnel, in Metro it walks in from the station platforms (Casey, 2026-12-25: no train needed).

## Who reacts to whom

| | Longstone | Rubezh | Kuroshio |
|---|---|---|---|
| Strays | hostile | wary | hunted |
| Wardens | wary | hunted | hostile |
| Crows | hunted | hostile | wary |

- Wary: they warn and hold fire unless the player comes close, aims at them or shoots.
- Hostile: they shoot on sight.
- Hunted: they also chase and call in others.
- Bosses and the Black Guard attack everyone.

## Bosses
Hard through armor, aim, tactics and home ground, not through huge health.

| Map | Boss | Group | The fight |
|---|---|---|---|
| Factory | The Foreman | 2 guards | heavy armor and a sledgehammer; cuts the power and hunts in the dark |
| Harbor | The Marlowes | 3 siblings | machine gun, shotgun and rifle; each death makes the others fiercer |
| Dam | Colonel Varga | 4 to 6 elite Wardens | marksmen on the dam; he calls reinforcements. He took the region's name when his garrison stopped taking orders |
| Old Town | The Sexton and the Widow | duo | she snipes from the church tower and rings the bell; he comes through the tunnel |
| Quarry | Powderman | alone | tripwires, charges and grenades; the pit is his trap |
| Metro | The Conductor | alone | night vision and a suppressed gun in the dark tunnels; his ticket punch is heard first |

### Signature items

| Boss | Drop |
|---|---|
| The Foreman | Shift's End, a sledgehammer that breaks metal doors |
| The Marlowes | one matched gun from each sibling (machine gun, shotgun, rifle), with a shared engraving |
| Colonel Varga | The Colonel's Plate, a parade-finish level 5 carrier |
| The Widow | Vigil, a bolt-action rifle with a long scope |
| The Sexton | Gravedigger, a shovel that stuns on a heavy hit |
| Powderman | Short Fuse, a rig with extra grenade pockets |
| The Conductor | Last Train, a suppressed pistol with built-in night sights |

## Languages

| Group | Language |
|---|---|
| Longstone | English |
| Rubezh | Russian |
| Kuroshio | Japanese, Korean and Mandarin, mixed |
| Strays | an invented Slavic dialect, the local one of Varga |
| Wardens | Czech |
| Crows | Afrikaans |
| Black Guard | silent |

Every line is in `scripts/voices.py`, with its meaning and how it is said. Bosses speak English so that a threat is understood; Colonel Varga's men use the Wardens' Czech lines. Two voices per group, three for Kuroshio, one per boss. Casey picked the voices on 2026-12-24 and approved the clips.

In the mod every clip is a sound of its own, such as `ot:voice.foreman.spot_1`, with the words as its subtitle. An enemy speaks through `Voices.say(mob, "wardens", "spot")`:
- Each soldier keeps one of the group's voices and one pitch within 6% of the recording. Bosses have one pitch: Ruth, Dean, the Widow and the Conductor 0.94, the others as recorded.
- Nobody talks over himself, except for a grenade or last words, and nobody within 32 blocks repeats what one of his group just said.
- Strays, Wardens and Crows also have pain and death sounds: 13 and 9 recordings of real people that all of them share (Freesound, CC0), and for Strays and Wardens 4 and 3 more in each voice. The game picks one at random. A hit or death cuts off whatever they were saying, and one hit in four they say it in words instead.
- Shouts carry 48 blocks, talk 24, whispers 12, the Widow's loudspeaker 64. The volume follows the game's Voice/Speech slider.

`python scripts/voice_sounds.py` writes the sounds, `sounds.json`, the subtitles and `VoiceList.java` from the finished clips.

## Strays, as built
- **Guns:** worn revolver, pistol, pump shotgun or, more rarely, a ZK-47, with little to reload. `python scripts/enemy_gear.py` writes the table `data/ot/loot_table/gear/strays.json`. When they die, their body stays with everything they had on it, to be searched like a player's.
- **Fighting:** they see 48 blocks by day in front of them, less in the dark or when somebody sneaks. Short bursts, steps to the side, cover for reloading, sometimes around the side, then a search where they last saw somebody. Out of rounds they come with the butt of the gun.
- **Fear:** they run from grenades, when badly hurt, and often when a friend falls.
- **Wary:** they warn within 16 blocks and shoot at whoever stays within 5 or keeps a gun on them. They remember it for two minutes.
- **Players without a faction** are shot on sight. An operator sets one with `/ot faction <player> <longstone|rubezh|kuroshio|none>`.
- **Numbers per raid**, in bands of 1 to 3, at least 40 blocks from every squad's start, in `data/ot/raid_enemies/<map>.json`: Factory and Dam 14 to 20, Harbor and Old Town 16 to 22, Quarry 12 to 18, Metro 10 to 14.
- **Others come for the fallen:** whenever fewer than 6 are within 80 blocks of a player, a new band of 1 to 3 arrives every 15 seconds, at least 40 blocks from every player and out of sight. `around` and `respawn` in the same files change that; `"respawn": 0` turns it off.
- **Looks:** `python scripts/enemy_looks.py` draws all six.

## Wardens, as built
- **Uniform and gear:** woodland uniform, red band on the left arm, a ballistic helmet, and a patrol rig with steel plates or a soft vest. Mostly the ZK-47, else the M9K, a shotgun or a marksman's AP-30, all well kept and with two or three full magazines. The scripts are the same as for the Strays.
- **Squads of 3 to 5:** half of them stand guard, the others walk a round of up to four places within 26 blocks, wait for each other and rest at the corners.
- **Fighting:** they aim better and shoot sooner than Strays, go behind cover between bursts and do not panic; only a grenade makes them run. They go after somebody up to about 55 blocks from their post, or as far as it takes for somebody they hunt, and then return.
- **Where:** at barracks, bunkers, server rooms, offices and the like, and at weapon crates, squads at least 60 blocks apart. Strays begin at least 40 blocks from them.
- **Numbers per raid:** Factory and Quarry 6 to 8, Harbor 8 to 12, Dam 10 to 14, Old Town and Metro 6 to 9.
- **Relief:** every 8 minutes a new squad takes a free post at least 80 blocks from every player, once enough of them have fallen.

## Crows, as built
- **Look and gear:** gray clothes, a black shemagh over the face, a crow painted on the sleeves and the back, a bump or ballistic helmet or none, a plate carrier with polymer or ceramic plates, and a rucksack or assault pack. Mostly the IW4, else the M9K, a ZK-47, a hunter's AP-30 or, rarely, the IW60 machine gun. Most carry one or two frag grenades, and some of what they already took.
- **Squads of 3 to 5** go from one place with loot to the next, up to 60 blocks from where they began.
- **Fighting:** they aim best and shoot soonest so far. While the others keep somebody busy, one goes around the side to behind them. They throw a grenade at whoever hides or stays at one place, 10 to 28 blocks away, when none of their own is within 9 blocks of it; then the squad waits 10 to 20 seconds before the next one. Badly hurt, they fall back.
- **Taking from the dead:** with nobody to shoot at, they take what is on the bodies within 20 blocks, of fighters and of players. They keep all of it until they fall, when it is on their own body, so a player's gear can be won back from them. Things that lie around they leave alone.
- **Where:** at shops, banks and manors, and at safes, weapon crates and supply crates, at least 40 blocks from where Wardens begin.
- **Numbers per raid:** one squad on Factory, Quarry and Metro; one or two on Harbor and Dam; two in Old Town.
- **Relief:** a new squad every 10 minutes, like the Wardens'.

## Black Guard, as built
- **Look and gear:** all black with no patches, a balaclava, a heavy helmet with a face shield, a plate carrier with level 5 plates, gloves, knee guards and an assault pack. A suppressed IW4, ZK-47, AP-30 or, rarely, IW60, all with AP rounds, and one or two frag grenades.
- **When:** in one raid of four, between minutes 18 and 24. A train horn sounds, faint at first and swelling over seven seconds, and 4 or 5 of them wait at the way in nearest to somebody. They are on the map once a player comes within 112 blocks of it.
- **Way in:** the shut rail tunnels on Factory, Harbor, Dam and Quarry, the church tunnel in Old Town, and the station platforms in Metro.
- **Fighting:** the best aim, they never run and never speak. They cover, go around the side and throw grenades, and they hunt everybody, walking from the way in across the map.
- **Settings:** `black_guard` in `data/ot/raid_enemies/<map>.json`: how many, the chance, the minutes and the ways in.

## Hunters, as built
Asked for by Casey, 2026-12-25: snipers up high, of no side, there only for the kill.
- **Who they shoot:** every player, whatever the faction. Nobody else: whoever of the other groups comes within 16 blocks gets a shot into the ground beside them and moves off (those who never leave their spot stay and are shot at again). Their shots do not hurt the others, and the others do not attack them.
- **Fighting:** they never leave their spot, see 112 blocks, take a second and a half before the first shot, and fire one or two accurate rounds at a time. No voice.
- **Gear:** a long rifle (AP-30, plain or suppressed) and a soft vest, under a ghillie suit in one of three colors.
- **Where:** up to 3 on a map (1 in Metro), in half of the raids, on high spots players can get to. `hunters` in `data/ot/raid_enemies/<map>.json`.

## The Foreman, as built
- **Where and how often:** in the boiler house of the Factory, in one raid of three. He has two guards and does not come back once dead.
- **The Foreman:** 50 health, a heavy helmet with a face shield, level 5 plates and a sledgehammer. Once he sees somebody he cuts the power: the lamps within 48 blocks go out for the rest of the raid, and while he lives it is dark around him. He and his guards see in the dark.
- **Guards:** a ZK-47 or a shotgun, a helmet and a soft vest. They cover, and call out when he falls.
- **Shift's End:** his sledgehammer, on his body. It breaks the metal doors (steel, rolling and container doors).
- **Settings:** `foreman` in `data/ot/raid_enemies/factory.json`.

## The other bosses, as built
Each is at home in about one raid of three (`chance` in `data/ot/raid_enemies/<map>.json`), does not come back, never runs and hunts everybody. Their gear, with the signature item, is on their body.

- **The Marlowes (Harbor, shed B):** Jack with a machine gun, Ruth with a shotgun, Dean with a rifle. Each death makes the others shoot sooner and surer. Their three guns are named and engraved alike.
- **Colonel Varga (Dam, on the crest):** 4 to 6 guards with rifles. Below 60% health he calls 3 more, who come from out of sight. Drop: The Colonel's Plate.
- **The Widow and the Sexton (Old Town):** she stays in the church tower, sees 96 blocks and rings the bell, which sends him to the place from the tunnel. Drops: Vigil; Gravedigger, a shovel whose hits from a jump stop the victim for 2 seconds.
- **Powderman (Quarry, pit floor):** 8 tripwires around where he begins, each with a charge, and many grenades. Drop: Short Fuse, a named assault rig. The extra grenade pockets need support in Armory and are not there.
- **The Conductor (Metro, tunnel):** sees in the dark, with a suppressed pistol and night vision. The click of the ticket punch is heard near him and he goes looking. Drop: Last Train.

## How the bosses look
No boss looks like anybody else: each has a skin and boxes of its own (`python scripts/boss_looks.py`), and Operator's Armory's gear is not drawn on them, though they wear it and it is on their body.
- **The Foreman:** yellow hard hat, welding goggles, grey beard, leather apron.
- **The Marlowes:** all in yellow oilskins. Jack with a red cap and a ginger beard, Ruth with a sou'wester and long red hair, Dean with his hood up, his face covered and a red sight.
- **Colonel Varga:** blue-grey dress coat, peaked cap, gold epaulettes, red sash, white moustache.
- **The Widow:** a woman in mourning: long black dress, broad hat with a veil, long dark hair.
- **The Sexton:** brown robe, broad hat, long grey beard, a lantern.
- **Powderman:** orange jacket, dynamite across the chest, goggles, wild black hair.
- **The Conductor:** navy railway coat, red-banded cap, green lens, ticket bag.

## Found in raid and quests
- **The mark:** gear on enemies and bosses, and loot in containers and on the floor, carries the custom data `{ot_found_in_raid:1b}` and a "Found in raid" line. Money is never marked.
- **Statistics:** `ot:raids_extracted`, `ot:raids_lost` and `ot:extracted_<map>`.
- **Barely Questing** needs nothing extra: a `statistic` task with `stat_type` `custom` reads the counts, an `item` task that matches data can ask for `{"minecraft:custom_data":{ot_found_in_raid:1b}}`, and its own `kill` task counts the enemies. Without it nothing changes.
- **Within one raid:** the task type `ot_raid`, registered only when Barely Questing is there: `{"type": "ot_raid", "map": "factory", "group": "strays", "kills": 5, "count": 2}` means get out of the Factory with 5 Strays killed in that raid, twice. `map`, `group` and `kills` can be left out; `group` also takes `boss`.

## Rules chosen by Casey, 2026-12-24
- **Changing faction:** possible, at a high price: 3000 scrip with Operator's Exchange, else 64 emeralds, from the inventory and not from inside a raid. The first pick is free. The screen opens on joining the server and again with the Faction key (K).
- **Squads:** different factions may squad up. The AI treats the whole squad like its most hated member.
- **AI operators:** AI squads of the three player factions fill the places of missing players.
- **Boss chance:** by chance, configurable. Proposed default 35%, with signs that a boss is there (bodies, sounds, cut power).
- **Boss loot:** each boss drops a signature weapon or armor piece found nowhere else, plus good loot.
- **AI against AI:** all groups fight each other.
- **Tone:** military and human. Who sends the Black Guard is never fully explained.
- **Reputation:** later, once traders and tasks exist. Until then reactions are fixed by faction.
- **Voices:** each group shouts in its own language, so players can tell by ear who is near. The Black Guard stays silent.
- **Armor:** Theater's human enemies wear real Operator's Armory armor. Vanilla mobs still never do.
