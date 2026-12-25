# Scripting

With ModJS, startup and server scripts have the global `OperatorsTheater`. With KubeJS, the mod writes `kubejs/startup_scripts/ot.js`, which sets `global.OperatorsTheater`. Without either, nothing changes.

| Call | What it does |
|---|---|
| `on('raid_started' \| 'raid_ended' \| 'extracted' \| 'died', event => ...)` | `event.player()`, `event.raid()`, `event.map()`; empty where it does not apply |
| `faction(uuid)` | `longstone`, `rubezh`, `kuroshio` or empty |
| `setFaction(uuid, name)` | empty takes it away |
| `inRaid(uuid)` | |
| `foundInRaid(stack)` | |

`clearListeners()` drops what your kind of script registered. With KubeJS, call it first in a server script that listens, or a reload adds the listeners again.

Recipes, loot, gear, enemy numbers and boss chances are datapack JSON.
