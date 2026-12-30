"""V26–31. Shared scale, placement, interactions and art direction. No Blender dependency."""

PALETTE = "147d83 f09449 d74968 36548e 72ad65 f4bd46 8459ad 338ac9 963e38 43636b".split()
OUTFITS = "uniform sports sleep rain beach winter formal camping hospital graduation".split()
LAYOUTS = "rows clusters computers chalkboard messy night exam festival empty_rain floating".split()
WEATHER = (
    "clear light_rain heavy_rain thunderstorm lightning fog snow wind leaves puddles rainbow "
    "clouds sunrise sunset day_to_night dust"
).split()
# Shape, dimensions in studs, typical mass in kg, material, named editions.
ITEMS = {}


def family(shape, size, mass, material, names, hand=True, wear=None):
    for i, name in enumerate(names.split()):
        if name in ITEMS:
            raise ValueError(name)
        ITEMS[name] = dict(
            shape=shape,
            size=size,
            mass=mass,
            material=material,
            hand=hand,
            wear=wear,
            color="#" + PALETTE[i % 10],
            edition=i,
            sound={"metal": "tick", "glass": "tick", "paper": "cloth", "cloth": "cloth"}.get(
                material, "thud"
            ),
        )


family(
    "book",
    (1.28, 0.26, 1.55),
    0.55,
    "paper",
    "diary atlas comic workbook sketchbook yearbook spellbook textbook novel journal",
)
family(
    "paper",
    (1.3, 0.035, 1),
    0.01,
    "paper",
    "letter report_card exam_sheet love_note diploma poster photograph receipt boarding_pass warrant",
)
family(
    "pen",
    (0.18, 0.18, 1.38),
    0.03,
    "wood",
    "pencil fountain_pen chalk highlighter paintbrush crayon stylus charcoal_pencil gel_pen lipstick",
)
family(
    "flask",
    (0.74, 0.74, 1.35),
    0.36,
    "glass",
    "potion serum perfume antidote test_tube elixir poison ink_bottle medicine vial",
)
family(
    "bottle",
    (0.64, 0.64, 1.4),
    0.55,
    "plastic",
    "water_bottle orange_juice strawberry_milk sports_drink smoothie lemonade grape_juice mineral_water ketchup shampoo",
)
family(
    "cup",
    (0.84, 0.84, 1.02),
    0.3,
    "paper",
    "mint_tea coffee berry_tea cola matcha mango_tea taro_tea iced_latte cocoa milkshake",
)
family(
    "fruit",
    (0.81, 0.8, 0.84),
    0.2,
    "food",
    "green_apple orange peach blueberry pear lemon plum lime apple coconut",
)
family(
    "cake",
    (1.12, 1.12, 0.7),
    0.32,
    "food",
    "mint_cake carrot_cake strawberry_cake blueberry_cake pistachio_cake cheesecake ube_cake ice_cake red_velvet chocolate_cake",
)
family(
    "donut",
    (1, 1, 0.36),
    0.1,
    "food",
    "mint_donut honey_donut berry_donut blueberry_donut matcha_donut lemon_donut ube_donut sugar_donut cherry_donut chocolate_donut",
)
family(
    "box",
    (1.3, 0.9, 1),
    0.5,
    "paper",
    "gift birthday_gift ring_box toy_box lunchbox jewelry_box treasure_box parcel first_aid_kit tool_box",
)
family(
    "phone",
    (0.8, 0.14, 1.32),
    0.18,
    "metal",
    "smartphone radio pager walkie_talkie music_player calculator scanner game_console tracker stopwatch",
)
family(
    "screen",
    (1.62, 0.17, 1.1),
    0.52,
    "metal",
    "tablet drawing_tablet video_monitor gps digital_frame e_reader ticket_screen photo_tablet portable_tv control_panel",
)
family(
    "bag",
    (1.54, 0.84, 1.7),
    1,
    "cloth",
    "school_bag suitcase purse shoulder_bag duffel medical_bag satchel camera_bag tool_bag briefcase",
)
family(
    "ball",
    (1.14, 1.14, 1.14),
    0.42,
    "rubber",
    "volleyball basketball dodgeball bowling_ball tennis_ball beach_ball crystal_ball rubber_ball baseball medicine_ball",
)
family(
    "balloon",
    (1.48, 1.48, 2.35),
    0.012,
    "rubber",
    "party_balloon pumpkin_balloon heart_balloon midnight_balloon lime_balloon sun_balloon magic_balloon sky_balloon red_balloon black_balloon",
)
family(
    "wand",
    (0.56, 0.56, 1.8),
    0.16,
    "metal",
    "magic_wand torch rose scepter baton trophy fairy_wand flashlight flare drumstick",
)
family(
    "tool",
    (1.1, 0.36, 1.55),
    0.8,
    "metal",
    "hammer mallet axe pickaxe shovel wrench crowbar hoe gavel hatchet",
)
family(
    "charm",
    (0.8, 0.25, 1.13),
    0.12,
    "metal",
    "pendant pocket_watch locket compass medal wedding_ring amulet magnifier hand_mirror pocket_mirror",
)
family(
    "can",
    (0.65, 0.65, 1),
    0.26,
    "metal",
    "paint_can soup_can soda_can battery green_paint spray_can energy_can oxygen_can fuel_can oil_can",
)
family(
    "umbrella",
    (3.8, 3.8, 3.65),
    0.52,
    "cloth",
    "umbrella sunset_umbrella pink_umbrella navy_umbrella forest_umbrella yellow_umbrella violet_umbrella sky_umbrella red_umbrella storm_umbrella",
)
family(
    "clock",
    (1.43, 0.56, 1.56),
    0.45,
    "metal",
    "alarm_clock travel_clock kitchen_timer chess_clock desk_clock egg_timer moon_clock tide_clock vintage_clock stop_clock",
)
family(
    "relic",
    (0.95, 0.8, 1.65),
    0.32,
    "glass",
    "hourglass sand_timer wish_globe snow_globe memory_orb glass_eye time_crystal spirit_orb glass_marble storm_globe",
)
family(
    "snack",
    (0.94, 0.63, 1),
    0.18,
    "food",
    "fries onion_rings carrot_sticks chips veggie_sticks nachos gummy_worms breadsticks candy_sticks pretzel_sticks",
)
family(
    "optic",
    (1.46, 1, 0.76),
    0.8,
    "metal",
    "binoculars field_glasses opera_glasses night_vision spy_camera rangefinder dive_goggles viewfinder thermal_scope binocular_camera",
)


def large(*args):
    family(*args, hand=False)


large(
    "door",
    (4, 0.32, 7.6),
    30,
    "wood",
    "front_door oak_door clinic_door vault_door garden_door shop_door secret_door glass_door barn_door iron_door",
)
large(
    "locker",
    (2.75, 2, 6.6),
    55,
    "metal",
    "locker gym_locker pink_locker safe school_locker luggage_locker lab_locker pool_locker fire_locker storage_locker",
)
large(
    "mirror",
    (3.6, 0.5, 6.5),
    16,
    "glass",
    "mirror vanity_mirror salon_mirror magic_mirror garden_mirror gold_mirror portal_mirror ice_mirror cracked_mirror antique_mirror",
)
large(
    "light",
    (1.35, 1.35, 5.9),
    4,
    "metal",
    "floor_lamp reading_lamp bedside_light street_lamp park_lamp torch_stand magic_lamp clinic_light warning_light stage_light",
)
large(
    "seat",
    (2.45, 2.2, 3.65),
    6,
    "wood",
    "chair dining_chair velvet_chair office_chair lawn_chair school_chair throne cabin_seat theater_seat piano_stool",
)
large(
    "sofa",
    (6.3, 2.6, 3.65),
    40,
    "cloth",
    "sofa leather_sofa love_seat waiting_bench park_bench bus_bench royal_sofa train_bench diner_booth pew",
)
large(
    "bed",
    (4.6, 7, 2.72),
    35,
    "cloth",
    "single_bed guest_bed polly_bed rex_bed camp_bed bunk_base dream_bed hospital_bed finn_bed cot",
)
large(
    "desk",
    (5, 2.5, 3),
    19,
    "wood",
    "lab_table writing_desk vanity teacher_desk picnic_table workbench magic_table reception_desk cafe_table counter",
)
large(
    "shelf",
    (4, 1.55, 6.6),
    30,
    "wood",
    "bookcase pantry toy_shelf server_rack plant_shelf sports_rack potion_shelf supply_shelf record_shelf crate_rack",
)
large(
    "appliance",
    (3, 2.55, 5),
    55,
    "metal",
    "fridge oven vending_machine atm washing_machine cash_machine time_machine water_dispenser arcade_machine printer",
)
large(
    "vehicle",
    (8, 4, 3.8),
    1200,
    "metal",
    "compact_car delivery_van ice_cream_truck police_car pickup taxi phantom_car shuttle fire_truck sedan",
)
large(
    "bus",
    (13, 4.8, 5.8),
    6600,
    "metal",
    "city_bus airport_bus tour_bus night_bus forest_bus yellow_bus magic_bus train_car rescue_bus metro_car",
)
large(
    "tree",
    (4, 4, 8),
    210,
    "wood",
    "pine_tree autumn_tree cherry_tree night_tree apple_tree golden_tree dream_tree frost_tree maple_tree dead_tree",
)
large(
    "plant",
    (1.6, 1.6, 2.65),
    5,
    "ceramic",
    "fern marigold peony iris cactus sunflower lavender bluebell tulip houseplant",
)
large(
    "block",
    (2, 2, 2),
    3,
    "wood",
    "toy_block moving_box heart_block cargo_crate grass_cube hay_bale rune_block ice_cube brick_stack stone_block",
)
large(
    "barrel",
    (2, 2, 3),
    28,
    "metal",
    "water_barrel traffic_drum waste_bin chemical_drum recycling_bin sand_drum magic_barrel oil_drum fire_bin metal_bin",
)
large(
    "sign",
    (3.8, 0.36, 5.7),
    9,
    "metal",
    "bus_sign road_sign sale_sign platform_sign trail_sign crossing_sign rune_sign arrival_sign stop_sign harbor_sign",
)
large(
    "tent",
    (6, 5, 4.6),
    12,
    "cloth",
    "camp_tent market_tent party_tent night_tent scout_tent beach_tent dream_tent rescue_tent circus_tent field_tent",
)
large(
    "column",
    (2.4, 2.4, 8.6),
    520,
    "stone",
    "temple_column sandstone_column marble_column tower_column moss_column royal_column rune_column ice_column brick_column ruin_column",
)
large(
    "arch",
    (7, 1.6, 8),
    600,
    "stone",
    "school_arch garden_arch flower_arch station_arch forest_arch palace_arch portal_arch ice_arch castle_arch ruin_arch",
)

large(
    "ladder",
    (2.65, 0.5, 7.8),
    12,
    "metal",
    "ladder step_ladder escape_ladder pool_ladder garden_ladder maintenance_ladder rope_ladder loft_ladder rescue_ladder scaffold",
)
large(
    "board",
    (5.2, 0.62, 3.75),
    9,
    "wood",
    "chalk_board menu_board notice_board scoreboard route_map timetable magic_map departures price_board evidence_board",
)

# Each costume collection has eight wearable pieces. Coordinates are R6 part-local.
SOCKETS = {
    "pack": ("Torso", (0, -0.89, -0.85), (0, 0, 180)),
    "watch": ("Left Arm", (0, 0.52, -0.81), (0, 0, 0)),
    "cap": ("Head", (0, 0, 0.66), (0, 0, 0)),
    "phones": ("Head", (0, 0, -0.4), (0, 0, 0)),
    "glasses": ("Head", (0, 0.73, -0.12), (0, 0, 0)),
    "glove": ("Right Arm", (0, 0, -1.05), (0, 0, 0)),
    "badge": ("Torso", (-0.54, 0.53, 0.15), (0, 0, 0)),
    "scarf": ("Torso", (0, 0, 0.62), (0, 0, 0)),
}
for slot, size in zip(
    SOCKETS,
    [
        (1.74, 0.78, 1.81),
        (0.45, 0.15, 0.45),
        (2, 2, 0.68),
        (2.36, 1, 0.95),
        (1.88, 0.18, 0.48),
        (1.07, 1.07, 0.63),
        (0.47, 0.1, 0.52),
        (2.15, 1.16, 0.38),
    ],
):
    family(slot, size, 0.22, "cloth", " ".join(f"{style}_{slot}" for style in OUTFITS), False, slot)

# Per-location architecture, accent, two landmarks and a pool of table / ground details.
LOCATIONS = {}


def district(group, rows):
    for line in rows.strip().splitlines():
        name, arch, tint, left, right, *details = line.split()
        for item in [left, right, *details]:
            assert item in ITEMS, item
        outdoor = (
            arch
            in "roof coast woods alpine camp bridge river pitch plaza street forecourt docks ruins".split()
        )
        ambience = "amb_park" if outdoor else "amb_house"
        if group == "school":
            ambience = "amb_school_hall"
        if arch in ("plaza", "street", "forecourt", "docks"):
            ambience = "amb_street"
        if group == "mystery":
            ambience = "amb_night"
        LOCATIONS[name] = dict(
            group=group,
            arch=arch,
            accent="#" + tint,
            landmarks=[left, right],
            details=details,
            outdoor=outdoor,
            ambience=ambience,
        )


district(
    "school",
    """
library stacks 326955 bookcase reading_lamp atlas novel sketchbook diary yearbook
science_lab lab 307ea2 lab_table supply_shelf test_tube serum potion vial scanner
school_restroom tile 45a9ac mirror waste_bin water_bottle shampoo perfume
school_rooftop roof 577c98 school_arch waiting_bench school_bag diary binoculars
teachers_lounge lounge b97944 sofa vending_machine coffee letter textbook iced_latte
principal_office study 753c41 writing_desk bookcase gavel warrant report_card trophy
nurse_room clinic 55aba5 hospital_bed supply_shelf first_aid_kit medicine medical_bag
auditorium stage 812849 theater_seat stage_light trophy baton poster
music_room stage 7755b3 piano_stool record_shelf drumstick music_player tablet
sports_storage store 287265 gym_locker sports_rack basketball volleyball tennis_ball
""",
)
district(
    "home",
    """
living_room lounge de9452 sofa houseplant gift radio coffee
kitchen tile 399085 fridge oven apple orange_juice ketchup
bathroom tile 618cb7 vanity_mirror washing_machine shampoo perfume water_bottle
garage store 667286 pickup workbench hammer tool_box oil_can
backyard woods 68a556 picnic_table apple_tree lemonade gift green_apple
basement cellar 575e63 crate_rack storage_locker flashlight moving_box oil_can
attic loft 966746 antique_mirror bookcase journal toy_box photograph
polly_room cozy d96892 polly_bed vanity perfume diary alarm_clock heart_balloon
rex_room cozy 375479 rex_bed sports_rack basketball game_console baseball
finn_room cozy e48b34 finn_bed toy_shelf comic magic_wand toy_block
""",
)
district(
    "urban",
    """
minimarket shop e07f39 vending_machine pantry soda_can mineral_water honey_donut
supermarket shop 248368 pantry fridge apple lemon soup_can
mall arcade 7265b4 flower_arch sale_sign purse toy_box gift
restaurant diner 933e32 diner_booth counter fries cheesecake cola
cafe diner 945337 cafe_table leather_sofa coffee chocolate_donut matcha
toy_store shop e55371 toy_shelf arcade_machine toy_box toy_block party_balloon
electronics_store lab 2567a0 server_rack counter tablet radio smartphone
bank civic 36686d safe atm briefcase calculator receipt
police_station civic 384f7f reception_desk iron_door walkie_talkie warrant flashlight
town_hall civic b68850 marble_column pew gavel letter trophy
""",
)
district(
    "outdoor",
    """
beach coast 64d7d4 beach_tent lawn_chair beach_ball coconut lemonade
lake coast 4282ae pine_tree park_bench compass water_bottle gps
forest woods 36734a pine_tree moss_column compass flashlight green_apple
mountains alpine 8899be frost_tree trail_sign compass camera_bag sports_drink
campsite camp e88737 camp_tent pine_tree flashlight hammer water_bottle
bridge bridge ac4331 street_lamp road_sign letter coffee suitcase
river river 48a894 maple_tree stone_block orange mineral_water compass
garden woods d2688b flower_arch cherry_tree rose heart_balloon love_note
soccer_field pitch 65af61 sports_rack waiting_bench volleyball trophy sports_drink
town_square plaza d68a64 temple_column street_lamp coffee gift party_balloon
""",
)
district(
    "transport",
    """
bus_interior cabin e4a936 bus_bench bus_bench ticket_screen satchel school_bag
bus_stop street eeb336 bus_sign waiting_bench comic coffee school_bag
train_station platform 426171 station_arch platform_sign boarding_pass suitcase briefcase
train_interior cabin 498296 train_bench train_bench tablet coffee suitcase
airport arcade 457ba8 arrival_sign waiting_bench boarding_pass suitcase gps
plane_interior cabin 477ac0 cabin_seat cabin_seat boarding_pass tablet water_bottle
terminal platform e78642 airport_bus bus_sign suitcase coffee boarding_pass
parking forecourt 456577 sedan compact_car oil_can gps water_bottle
gas_station forecourt b43240 pickup warning_light fuel_can wrench soda_can
harbor docks 33718e cargo_crate harbor_sign compass radio flare
""",
)
district(
    "mystery",
    """
abandoned_house cellar 5e7469 cracked_mirror dead_tree flashlight diary pocket_watch
secret_lab lab 229b8a time_machine potion_shelf antidote serum scanner
castle keep 794761 throne castle_arch scepter spellbook amulet
cave grotto 51688f stone_block magic_lamp crystal_ball torch compass
tunnel tube 486070 warning_light metal_bin flashlight walkie_talkie flare
shadow_dimension void 56389b portal_arch dead_tree rune_block amulet spellbook
dream_world void e586d7 dream_tree dream_bed magic_wand crystal_ball magic_balloon
abandoned_city ruins 605d78 ruin_arch ruin_column flashlight gps radio
time_room keep 33808c time_machine royal_column pocket_watch spellbook hourglass
upside_down_world inverted 985aaf dream_tree magic_mirror magic_balloon compass fairy_wand
""",
)

TABLE = (-2.5, -9.25, 2.5, -6.75, 3)
CHAIR = (9, -4, 0, 1.5)


def table_style(location):
    """Optional dressing, preserving the exact world_table top on interaction beats."""
    special = {"kitchen":"counter", "polly_room":"vanity", "rex_room":"workbench",
               "teachers_lounge":"teacher_desk","music_room":"teacher_desk",
               "secret_lab":"magic_table","electronics_store":"counter"}
    location=LOCATIONS.get(location,{}).get("base160",location)
    return special.get(location, {
        "study":"writing_desk","stacks":"writing_desk","lab":"lab_table","cozy":"writing_desk",
        "diner":"cafe_table","shop":"counter","clinic":"reception_desk","civic":"reception_desk",
    }.get(LOCATIONS.get(location,{}).get("arch")))

if __package__:
    from . import district160
else:
    import district160
district160.extend(ITEMS,LOCATIONS)
