import TrinketCore

extension MysteryEventPool {
    static let nonAltarEvents: [MysteryEvent] = [
        makeEvent(
            id: "mana-berries", title: "Mana Berries",
            narrative: "Glowing berries surround {A}, and blue roots hum around {B}",
            choices: [
                lootChoice(
                    "harvest-berries", "Pick Berries", base: "sapphire_ring", bonus: .gainMaterial(.herbs),
                    uniques: ["winters_credit", "borrowed_time"], guaranteedAffixIDs: ["manabound"],
                ),
                lootChoice("gather-crystals", "Study Roots", base: "wand", bonus: .gainExperience),
            ],
        ),
        makeEvent(
            id: "enchanted-spring", title: "Enchanted Spring",
            narrative: "Beneath the spring, crystal traps {A} while healing ripples reveal {B}",
            choices: [
                lootChoice(
                    "gather-the-moss", "Break Crust", base: "sapphire_amulet", bonus: .gainMaterial(.gems),
                    trinkets: ["icy_heart"], uniques: ["rimeheart_locket", "cold_kiln", "frostscript"],
                ),
                lootChoice("take-the-charm", "Read Ripples", base: "emerald_ring", bonus: .gainExperience, uniques: ["serpents_eye"]),
            ],
        ),
        makeEvent(
            id: "fungal-grotto", title: "Fungal Grotto",
            narrative: "Medicinal caps surround {A} as drifting spores gather above {B}",
            choices: [
                lootChoice(
                    "harvest-mushrooms", "Harvest Caps", base: "emerald_amulet", bonus: .gainMaterial(.herbs),
                    trinkets: ["parasitic_bloom", "barbed_fang"], uniques: ["venombriar"],
                ),
                lootChoice("collect-crystals", "Study Spores", base: "wand", bonus: .gainExperience),
            ],
        ),
        makeEvent(
            id: "wisdom-tree", title: "Wisdom Tree",
            narrative: "Fallen boughs shelter {A}, and carved rings whisper lessons around {B}",
            choices: [
                lootChoice(
                    "collect-branches", "Gather Boughs", base: "leather_buckler", bonus: .gainMaterial(.wood),
                    trinkets: ["ironwood_buckler", "guards_pennant"], uniques: ["laughing_guard", "stillwater_bastion"],
                ),
                lootChoice("forage-herbs", "Read the Rings", base: "spellbook", bonus: .gainExperience),
            ],
        ),
        makeEvent(
            id: "fairy-ring", title: "Fairy Ring",
            narrative: "Coins glimmer beside {A} while fairy lights dance around {B}",
            choices: [
                lootChoice(
                    "take-the-gold", "Take the Gift", base: "topaz_ring", bonus: .gainGold(25),
                    trinkets: ["lucky_clover", "dancers_slipper"],
                ),
                lootChoice("pick-mushrooms", "Learn Dance", base: "leather_armor", bonus: .gainExperience, uniques: ["dance_of_blades"]),
            ],
        ),
        makeEvent(
            id: "ancient-altar", title: "Ancient Altar",
            narrative: "An offering bowl holds {A} while rusted chains bind {B} below",
            choices: [
                lootChoice(
                    "take-the-offering", "Take Tribute", base: "topaz_amulet", bonus: .gainGold(20),
                    trinkets: ["merchants_favor"], uniques: ["the_golden_crucible", "the_gilded_seal"],
                ),
                lootChoice(
                    "claim-the-relic", "Free the Relic", base: "flail", bonus: .gainMaterial(.iron),
                    uniques: ["wardbreaker", "everkeen"],
                ),
            ],
        ),
        makeEvent(
            id: "hidden-cache", title: "Hidden Cache",
            narrative: "A coinpurse rests beneath {A} as torn leather conceals {B}",
            choices: [
                lootChoice(
                    "take-coinpurse", "Take the Purse", base: "dagger", bonus: .gainGold(20),
                    trinkets: ["cutpurse_knife", "bloodglass_lancet"],
                ),
                lootChoice(
                    "claim-blade", "Search Pack", base: "shortsword", bonus: .gainMaterial(.hide),
                    trinkets: ["smugglers_map"], uniques: ["the_patient_edge", "paid_in_full"],
                ),
            ],
        ),
        makeEvent(
            id: "overgrown-temple", title: "Overgrown Temple",
            narrative: "Burial coins surround {A} while fallen masonry pins {B} beside the crypt",
            choices: [
                lootChoice(
                    "search-the-crypt", "Search Crypt", base: "topaz_amulet", bonus: .gainGold(20),
                    trinkets: ["sin_eaters_lantern"],
                ),
                lootChoice(
                    "take-a-tile", "Clear Rubble", base: "plate_armor", bonus: .gainMaterial(.stone),
                    uniques: ["saintfall_plate", "the_pilgrims_vow", "oathkeeper"],
                ),
            ],
        ),
        makeEvent(
            id: "abandoned-study", title: "Abandoned Study",
            narrative: "An unfinished spell surrounds {A}, and a splintered cabinet hides {B}",
            choices: [
                lootChoice(
                    "search-scrolls", "Study Spell", base: "wand", bonus: .gainExperience,
                    trinkets: ["runic_quill"], uniques: ["the_final_spark"],
                ),
                lootChoice(
                    "take-the-quill", "Open Cabinet", base: "sapphire_amulet", bonus: .gainMaterial(.wood),
                    trinkets: ["frozen_pocketwatch"],
                ),
            ],
        ),
        makeEvent(
            id: "mysterious-tome", title: "Mysterious Tome",
            narrative: "Loose pages reveal {A} while a crystal seal imprisons {B}",
            choices: [
                lootChoice(
                    "take-the-pages", "Study Pages", base: "spellbook", bonus: .gainExperience,
                    trinkets: ["tattered_pages"], uniques: ["threefold_grace"],
                ),
                lootChoice("repair-the-binding", "Break the Seal", base: "staff", bonus: .gainMaterial(.gems), uniques: ["twin_casting"]),
            ],
        ),
        makeEvent(
            id: "crystal-geode", title: "Crystal Geode",
            narrative: "Glittering crystals reveal {A} while thick stone grips {B}",
            choices: [
                lootChoice(
                    "collect-gems", "Collect Gems", base: "sapphire_ring", bonus: .gainMaterial(.gems),
                    guaranteedAffixIDs: ["manabound"],
                ),
                lootChoice(
                    "take-the-shell", "Break Shell", base: "topaz_amulet", bonus: .gainMaterial(.stone),
                    trinkets: ["sundering_charm"],
                ),
            ],
        ),
        makeEvent(
            id: "meteorite-crash", title: "Meteorite Crash",
            narrative: "The meteorite’s core cradles {A} as its impact buries {B} in stone",
            choices: [
                lootChoice(
                    "take-a-fragment", "Open the Core", base: "ruby_amulet", bonus: .gainMaterial(.iron),
                    trinkets: ["meteorite"], uniques: ["bloodember_pendant"],
                ),
                lootChoice(
                    "search-the-crater", "Search Ruins", base: "maul", bonus: .gainMaterial(.stone),
                    trinkets: ["obsidian_hammer"], uniques: ["kingbreaker"],
                ),
            ],
        ),
        makeEvent(
            id: "forgotten-hoard", title: "Forgotten Hoard",
            narrative: "An ancient skeleton guards {A} while gold coins spill around {B}",
            choices: [
                lootChoice("collect-the-bones", "Search Bones", base: "ruby_amulet", bonus: .gainMaterial(.iron), trinkets: ["bone_charm"]),
                lootChoice(
                    "claim-the-shield", "Recover Hoard", base: "kite_shield", bonus: .gainGold(30),
                    trinkets: ["vanguards_crest"], uniques: ["the_knights_answer"],
                ),
            ],
        ),
        makeEvent(
            id: "sacred-grove", title: "Sacred Grove",
            narrative: "Medicinal blooms surround {A}, and exposed roots trace healing rites near {B}",
            choices: [
                lootChoice(
                    "pick-the-blooms", "Gather Blooms", base: "emerald_amulet", bonus: .gainMaterial(.herbs),
                    trinkets: ["groves_favor"], uniques: ["wildhearts_favor", "bramblewake"],
                ),
                lootChoice("take-the-ring", "Learn the Rite", base: "wand", bonus: .gainExperience),
            ],
        ),
        makeEvent(
            id: "mountain-pass", title: "Mountain Pass",
            narrative: "An iron seam reveals {A}, and fallen timber traps {B} nearby",
            choices: [
                lootChoice(
                    "mine-the-cliffside", "Search Seam", base: "mace", bonus: .gainMaterial(.iron),
                    trinkets: ["thunderstone", "quench_tongs"], uniques: ["the_lingering_bell", "shatterbell"],
                ),
                lootChoice(
                    "gather-herbs", "Clear Trail", base: "hatchet", bonus: .gainMaterial(.wood),
                    uniques: ["red_harvest", "blood_channel", "the_reapers_due"],
                ),
            ],
        ),
        makeEvent(
            id: "murky-pond", title: "Murky Pond",
            narrative: "A heavy net lies beside {A} while worn wishing stones surround {B}",
            choices: [
                lootChoice("catch-fish", "Haul the Net", base: "dagger", bonus: .gainMaterial(.food), uniques: ["vipers_courtesy"]),
                lootChoice("pull-the-reeds", "Search Stones", base: "topaz_ring", bonus: .gainGold(20), trinkets: ["wishing_well_coin"]),
            ],
        ),
        makeEvent(
            id: "necromancers-offer", title: "The Necromancer's Offer",
            narrative: "A necromancer offers {A} beside forbidden lessons, while crystal salts cradle {B}",
            artID: "mystery-the-necromancers-offer",
            choices: [
                lootChoice("accept-rite", "Learn the Rite", base: "staff", bonus: .gainExperience),
                lootChoice("take-the-salts", "Take the Salts", base: "ruby_amulet", bonus: .gainMaterial(.gems), trinkets: ["bone_charm"]),
            ],
        ),
        makeEvent(
            id: "medicinal-herb-garden", title: "Medicinal Herb Garden",
            narrative: "Medicinal beds surround {A} as treatment notes lie beneath {B}",
            choices: [
                lootChoice(
                    "harvest-remedies", "Gather Herbs", base: "emerald_amulet", bonus: .gainMaterial(.herbs),
                    trinkets: ["mortar_and_pestle", "menders_bobbin"],
                ),
                lootChoice(
                    "take-the-notes", "Read the Notes", base: "leather_armor", bonus: .gainExperience,
                    trinkets: ["plague_doctors_mask"],
                ),
            ],
        ),
        makeEvent(
            id: "crystal-garden", title: "Crystal Garden",
            narrative: "Crystal blooms surround {A} while garden stones sing beside {B}",
            choices: [
                lootChoice(
                    "harvest-shards", "Harvest Shards", base: "sapphire_amulet", bonus: .gainMaterial(.gems),
                    guaranteedAffixIDs: ["manabound"],
                ),
                lootChoice("take-the-chimes", "Learn Melody", base: "wand", bonus: .gainExperience, trinkets: ["resonant_chimes"]),
            ],
        ),
        makeEvent(
            id: "hunters-lodge", title: "Hunter's Lodge",
            narrative: "A deserted lodge shelters {A}, and split logs surround {B} outside",
            choices: [
                lootChoice(
                    "claim-the-bow", "Take Weapon", base: "crossbow", bonus: .gainMaterial(.hide),
                    uniques: ["blackfletch", "huntsmasters_call", "wrenflight"],
                ),
                lootChoice(
                    "take-the-hatchet", "Gather Tools", base: "hatchet", bonus: .gainMaterial(.wood),
                    uniques: ["the_unclosing_wound"],
                ),
            ],
        ),
        makeEvent(
            id: "roadside-censer", title: "Roadside Censer",
            narrative: "Incense herbs surround {A} while a censer shelters {B} among pilgrims’ coins",
            choices: [
                lootChoice(
                    "gather-incense", "Gather Incense", base: "topaz_amulet", bonus: .gainMaterial(.herbs),
                    trinkets: ["brass_censer"],
                ),
                lootChoice("claim-censer", "Take Offering", base: "topaz_ring", bonus: .gainGold(20), uniques: ["golden_verdict"]),
            ],
        ),
        makeEvent(
            id: "the-phoenix", title: "The Phoenix",
            narrative: "Red crystals cradle {A} as phoenix embers warm {B}",
            choices: [
                lootChoice(
                    "claim-the-feather", "Search Nest", base: "ruby_ring", bonus: .gainMaterial(.gems),
                    uniques: ["bloodfire_signet", "blood_hunger"],
                ),
                lootChoice("take-the-brand", "Gather Embers", base: "staff", bonus: .gainMaterial(.wood)),
            ],
        ),
        makeEvent(
            id: "the-wolf", title: "The Wolf",
            narrative: "A wolf’s abandoned camp holds {A} while dried meat waits beside {B}",
            choices: [
                lootChoice(
                    "search-the-den", "Search the Kit", base: "leather_buckler", bonus: .gainMaterial(.hide),
                    trinkets: ["companions_collar", "packhunters_fletching"], uniques: ["the_returning_flight", "last_word"],
                ),
                lootChoice(
                    "open-the-cache", "Open the Cache", base: "recurve_bow", bonus: .gainMaterial(.food),
                    uniques: ["the_returning_gale", "breachcall"],
                ),
            ],
        ),
    ]
}
