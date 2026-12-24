# Project Status
<!-- status-format: 1 -->
Updated: 2026-12-24
Summary: Raid maps with loot, scavs, bosses and extracts, played against the clock.
Spend: none

## Foundation
- [x] Repository, pinned scaffold and Command Center entry (w:1)

## First iteration
- [x] Map dimensions, saved maps, a fresh copy for every raid and its cleanup, server self test passed across a restart (w:5)
- [~] Workshop commands: make, visit, save and reset a map; visit and save used in a client, make and reset not yet (w:2)
- [x] Raid terminal, squads and deploy; the lobby hands a ticket to the raid host, which can later be on another server (w:4)
- [x] Raid timer, four kinds of extract, death, missing in action, disconnect, self test passed and one raid run in a client (w:5)
- [~] Gear vault: gear saved on deploy and given back when a raid is cut short; the test drops raids from memory, a killed server is not tested, and gear handed to somebody who extracted before a crash can exist twice (w:3)
- [ ] Secure pouches (w:2)
- [~] Marker editor and map settings file: the file works, no editor yet (w:4)
- [ ] Loot containers and loose loot (w:4)
- [x] Factory blocks and plants: 93 blocks, seen in a client (w:5)
- [~] Factory map, 320 x 320: buildings, tunnels, spawns and five extracts done, a raid on it passes the self test and it was seen in a client; loot and enemy spots come with those steps (w:5)
- [ ] Operator's Armory lets mobs fire its guns, released there (w:2)
- [ ] Scavs, raiders and the boss (w:5)
- [ ] Recipes and config (w:2)
- [~] Unit tests and headless self test pass locally: they do for what is built (w:2)
- [ ] Casey has played it and approved it (w:1)

## Later
- [ ] Cross-server raids for networks: shared raid finder, shared vault, signed tickets, transfers (w:5)
- [ ] Private hideout (w:4)

## Branding and listing
- [ ] Icon picked, banners, description and listing (w:2)
- [ ] CurseForge project created and id recorded (w:1)
- [ ] Wiki built (w:2)
- [ ] Wiki live (w:1)

## Testing and release
- [ ] Shared CI installed and green (w:1)
- [ ] Recipe viewer and in-world info integrations (w:3)
- [ ] ModJS global and KubeJS support (w:3)
- [ ] First beta on CurseForge (w:1)
