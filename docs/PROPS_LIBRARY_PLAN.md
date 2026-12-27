# OperatorsTheater — Comprehensive `.obj` Props Library Plan

All props follow MC `26.3` `neoforge:obj` standards: metric 1×1m block bounds (or multi-block where noted), smooth 12–24-sided curves, beveled edges, UVs strictly in `[0.004, 0.996]`, positive signed volume on every closed submesh, explicit `"textures"` + `"particle"` in every block model JSON, and matching `blockstates`, `items`, `loot_tables`, and `en_us.json` entries.

---

## Tier 1 — Already Converting (`f1d739f7`, ~65 existing blocks)
- **Street & Lighting:** `park_bench`, `trash_bin`, `bollard`, `traffic_cone`, `wheelie_bin`, `concrete_barrier`, `trash_bags`, `turnstile`, `warning_sign`, `exit_sign`, `headstone`, all 15 lamp variants (`street_lamp`, `wall_lamp`, `flood_light`, `floor_lamp`, `hanging_lamp`, `tube_light`, `emergency_light`, `work_light` + broken variants).
- **Industrial / Military / Storage:** `blue_drum`, `green_drum`, `yellow_drum`, `burn_barrel`, `fallen_drum`, `wooden_barrel`, `gas_cylinders`, `cable_reel`, `tire_pile`, `tire_stack`, `dirty_ibc_tote`, `electrical_cabinet`, `control_panel`, `valve`, `ammo_crates`, `wooden_crate`, `cardboard_boxes`, `artillery_shells`, `drum_pallet`, `brick_pallet`, `cinder_blocks`, `firewood_pile`, `buffer_stop`, `workbench`, `conveyor`.
- **Interior / Furniture / Natural:** `armchair`, `wooden_chair`, `dining_table`, `coffee_table`, `dresser`, `filing_cabinet`, `bunk_bed`, `toilet`, `washbasin`, `washing_machine`, `television`, `field_radio`, `tree_stump`, `dead_log`.

---

## Tier 2 — New Modern Downtown & Streetscape Props
- `bike_rack` — brushed steel U-loop rack with bolted ground flanges
- `parking_meter` — slim modern smart pay-station kiosk with solar cap & screen
- `newspaper_box` — colorful coin-op street newspaper stand (teal/amber/red variants)
- `bus_stop_sign` — transit route totem with glass map panel
- `planter_box_modern` — slatted timber & limestone raised street planter with soil/shrub
- `bench_backless` — modern concrete + warm timber slat plaza bench
- `cafe_table` — round bistro pedestal table + umbrella base socket
- `cafe_chair` — sculpted tubular-frame outdoor patio chair
- `street_kiosk_atm` — recessed walk-up ATM / vending machine enclosure
- `vending_machine` — lit soda/snack machine with glass display & dispenser flap
- `mailbox_drop` — curved-top postal drop box
- `fire_hydrant` — classic cast-iron fluted hydrant with brass caps & chains
- `utility_box_street` — sidewalk traffic-control / telecom junction box
- `ac_condenser` — rooftop/alley HVAC fan unit with circular louver grille
- `scaffolding_pole` — modular steel construction pipe frame & plank connector
- `dumpster_lid_prop` — single-block modern commercial lidded roll-off bin
- `security_camera_pole` — articulated CCTV dome/bullet camera bracket
- `crosswalk_signal` — pedestrian walk/don't-walk beacon housing

---

## Tier 3 — New Metro & Transit Props
- `metro_ticket_kiosk` — sleek wall/floor fare card machine with glowing screen
- `metro_map_board` — freestanding backlit transit network light-box
- `metro_bench_double` — back-to-back aluminum/slat island platform bench
- `metro_trash_pair` — twin stainless waste/recycling pillar bin
- `payphone_booth` — hooded stainless public emergency intercom / call box
- `cable_tray_wall` — industrial conduit/cable ladder rack for service corridors
- `tunnel_fan_unit` — circular axial ventilation jet-fan housing
- `third_rail_cover` — yellow/fiberglass protective third-rail shroud
- `track_signal_light` — rail block signal head with hooded red/amber/green lenses

---

## Tier 4 — New Factory, Harbor, Dam & Quarry Industrial Props
- `generator_portable` — framed diesel field generator with exhaust & control face
- `welder_cart` — wheeled MIG welder rig with hose coil & shield gas tank
- `pallet_jack` — yellow steel hydraulic pump truck with twin forks
- `forklift_forks_prop` — stacked shipping crates on wooden pallet
- `oil_spill_tray` — ribbed steel containment pan with pump drum
- `pressure_gauge_stand` — tall industrial manifold with twin circular dials
- `toolbox_rolling` — red multi-drawer mechanic rolling tool chest
- `workbench_vise` — benchtop cast-iron machinist vise & anvil horn
- `life_ring_post` — harbor pier orange lifebuoy ring on painted bracket
- `mooring_bollard_heavy` — heavy cast-iron T-head dock cleat bollard
- `buoy_chain_coil` — coiled heavy rust-iron anchor chain heap
- `cargo_straps_rack` — stacked tie-down ratchet straps & dunnage
- `concrete_pipe_small` — hollow bevel-rimmed drainage pipe section
- `flood_barrier_sandbag` — sculpted organic stacked sandbag wall segment

---

## Tier 5 — New Interior, Office & Military Tactical Props
- `office_desk_modern` — cantilevered desk with cable grommet & drawer ped
- `office_chair_mesh` — wheeled swivel task chair with curved mesh back
- `computer_monitor` — dual-screen ultrawide/LCD desktop monitor stand
- `server_rack_half` — glass-door perforated network rack with blinking LEDs
- `water_cooler` — standing bottled water dispenser with hot/cold spigots
- `coffee_machine` — commercial espresso/drip counter brewer
- `microwave_oven` — counter stainless microwave with handle & keypad
- `whiteboard_stand` — wheeled framed dry-erase briefing board
- `cot_folding` — canvas military field cot with X-frame aluminum legs
- `ammo_can_open` — hinged steel 5.56/7.62 ammo can with latch & rubber seal
- `radio_antenna_tripod` — portable tactical comms tripod & whip antenna
- `medical_cart` — rolling stainless infirmary tray cart with wheels
- `generator_solar_panel` — tilted tripod portable solar array
- `weapon_rack_wall` — vertical modular gun rack holding empty pegboard slots

---

## Tier 6 — Expanded Furniture, Shelving, Seating & Planters
- **Shelves & Bookcases:** `bookshelf_tall_oak`, `bookshelf_low_modern`, `bookshelf_corner`, `wire_rack_shelf`, `industrial_rack_tall`, `display_shelf_glass`, `wall_floating_shelf`, `spice_kitchen_shelf`
- **Tables & Desks:** `executive_desk`, `writing_desk_wood`, `conference_table_end`, `conference_table_mid`, `drafting_table`, `round_dining_table`, `kitchen_island_block`, `side_end_table`, `nightstand_wood`, `reception_counter`
- **Chairs, Sofas & Couches:** `sofa_modern_left`, `sofa_modern_mid`, `sofa_modern_right`, `loveseat_leather`, `sectional_corner`, `ottoman_tufted`, `bar_stool_chrome`, `folding_chair_steel`, `bench_waiting_room`, `beanbag_chair`, `lounge_chair_midcentury`
- **Planters & Indoor Greenery:** `planter_round_concrete`, `planter_tall_ceramic`, `planter_window_box`, `planter_corner_wood`, `planter_hanging_fern`, `potted_monstera`, `potted_ficus_tree`, `potted_snake_plant`

---

## Tier 7 — Sleek Modern Contemporary Props (24 props)
- **Modern Street / Commercial (7):** `ev_charger_station`, `escooter_dock`, `outdoor_heater`, `menu_aframe`, `rooftop_skylight_unit`, `flagpole_banner`, `dumpster_compactor`
- **Modern Metro / Transit (3):** `digital_arrival_sign`, `fare_validator_post`, `hand_sanitizer_stand`
- **Modern Office / Living / Tech (10):** `laptop_open`, `lcd_monitor`, `desktop_tower_modern`, `printer_copier`, `router_wifi_wall`, `smart_speaker_hub`, `mini_fridge_glass`, `sink_modern_vanity`, `trash_can_pedal`, `coat_rack_modern`
- **Modern Tactical / Extraction (4):** `hard_case_pelican`, `drone_crate`, `portable_light_tower`, `tactical_map_table`
