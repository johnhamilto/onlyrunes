# ===========================================================================
#  ITEM GUIDE: where an item comes from, how it is made, what it is for
# ===========================================================================
# Shown by 'examine', by 'use <item>' and in the Look Up panel. Everything that
# has a table is read from it, so new shops, drops and recipes appear by
# themselves. What only exists in code (quests, one-off recipes) is listed here.

_GUIDE = {}


def _quest(key):
    return "quest: " + ALL_QUESTS.get(key, key)


# item: quests that ask for it / hand it out
_QUEST_NEEDS = {
    "cooks_assistant": ["egg", "bucket of milk", "pot of flour"],
    "sheep_shearer": ["ball of wool"],
    "dorics_quest": ["clay", "copper ore", "iron ore"],
    "romeo_juliet": ["message"],
    "vampyre_slayer": ["stake"], "restless_ghost": ["ghost's skull"],
    "rune_mysteries": ["air talisman"],
    "imp_catcher": ["red bead", "yellow bead", "black bead", "white bead"],
    "witch_potion": ["raw rat meat", "bucket of milk", "egg"],
    "ernest_chicken": ["oil can", "pressure gauge", "rubber tube"],
    "dragon_slayer": ["melzar's map piece", "lozar's map piece",
                      "wormbrain's map piece", "steel bar", "hammer",
                      "anti-dragon shield"],
    "knights_sword": ["redberry pie", "iron bar", "blurite ore", "knight's sword"],
    "prince_ali": ["ball of wool", "clay", "bronze bar", "blonde wig", "bronze key"],
    "black_knights": ["cabbage", "bronze med helm", "iron chainbody"],
    "waterfall_quest": ["glarial's amulet"],
    "merlins_crystal": ["bread", "excalibur"],
    "fremennik_trials": ["swordfish", "maple logs", "ball of wool", "lyre"],
    "fenkenstrain": ["big bones", "needle", "thread"],
    "desert_treasure": ["blood diamond", "ice diamond", "smoke diamond",
                        "shadow diamond"],
    "animal_magnetism": ["bones", "undead chicken", "iron bar", "bar magnet",
                         "mithril axe", "holy symbol", "blessed axe",
                         "undead twigs", "research notes", "leather"],
    "dragon_slayer_2": ["dragonkin relic"],
    "monkey_madness": ["monkey bones", "monkey greegree"],
    "throne_of_miscellania": ["maple logs", "raw tuna"],
}
_QUEST_GIVES = {
    "cooks_assistant": ["bucket", "pot"],
    "romeo_juliet": ["message"],
    "vampyre_slayer": ["stake"], "restless_ghost": ["ghost's skull"],
    "rune_mysteries": ["air talisman"],
    "ernest_chicken": ["oil can", "pressure gauge", "rubber tube"],
    "dragon_slayer": ["melzar's map piece", "lozar's map piece",
                      "wormbrain's map piece", "anti-dragon shield"],
    "knights_sword": ["knight's sword"], "prince_ali": ["blonde wig", "bronze key"],
    "waterfall_quest": ["glarial's amulet"], "merlins_crystal": ["excalibur"],
    "fremennik_trials": ["lyre"], "fenkenstrain": ["ring of charos"],
    "animal_magnetism": ["undead chicken", "bar magnet", "blessed axe",
                         "undead twigs", "research notes", "ava's attractor",
                         "ava's accumulator"],
    "desert_treasure": ["blood diamond", "ice diamond", "smoke diamond",
                        "shadow diamond"],
    "dragon_slayer_2": ["dragonkin relic", "dragon hunter lance"],
    "song_of_the_elves": ["crystal shard"],
    "monkey_madness": ["monkey greegree", "dragon scimitar"],
    "lunar_diplomacy": ["seal of passage", "astral rune", "waterskin"],
    "recipe_for_disaster": ["cooking gauntlets", "barrows gloves"],
    "theatre_of_blood": ["scythe of vitur"],
}
_TOOL_USES = {
    "tinderbox": "light logs", "hammer": "smithing and building",
    "needle": "crafting (keep thread with it)", "chisel": "cut gems",
    "shears": "shear sheep", "knife": "fletch bows from logs",
    "spade": "dig at the Barrows", "rock hammer": "finish off gargoyles",
}
# Gear or items a monster or a place asks for.
_OTHER_USES = {
    "thread": ["crafting: one for each piece you sew"],
    "bucket of water": ["carry it for the fight with Flambeed"],
    "waterskin": ["carry some to cross the desert"],
    "fire cape": ["worn to enter Mor Ul Rek"],
    "infernal cape": ["worn to enter Mor Ul Rek"],
    "monkey greegree": ["worn to walk among the monkeys of Marim"],
}


def _rooms_with(test, most=4):
    names = []
    for r in ROOMS.values():
        if test(r) and r["name"] not in names:
            names.append(r["name"])
    return ", ".join(names[:most]) + (" and more" if len(names) > most else "")


def _recipes():
    """Every recipe: (command, made, how many, {material: n}, 'skill n', where)"""
    anvil = "an anvil"
    for grimy, (leaf, lvl, _x) in HERBS.items():
        yield f"clean {grimy}", leaf, 1, {grimy: 1}, f"herblore {lvl}", ""
    for n, r in POTIONS.items():
        yield (f"brew {n}", n, r.get("makes", 1), _brew_needs(n),
               f"herblore {r['lvl']}", "")
    for raw, (done, _burnt, lvl) in RAW_TO_COOKED.items():
        yield f"cook {raw}", done, 1, {raw: 1}, f"cooking {lvl}", "a range or a fire"
    for bar, (ores, lvl, _x) in SMELT.items():
        yield f"smelt {bar}", bar, 1, ores, f"smithing {lvl}", "a furnace"
    for metal, base in SMITH_METAL_LVL.items():
        for kind, n in SMITH_BARS.items():
            if f"{metal} {kind}" in ITEMS:
                yield (f"smith {metal} {kind}", f"{metal} {kind}", 1,
                       {f"{metal} bar": n}, f"smithing {_smith_level(metal, kind)}", anvil)
    yield ("smith godsword", "godsword blade", 1, {"godsword shard": 3},
           "smithing 80", anvil)
    for god in ("bandos", "armadyl", "zamorak", "saradomin"):
        yield (f"smith {god} godsword", f"{god} godsword", 1,
               {"godsword blade": 1, f"{god} hilt": 1}, "", anvil)
    for hide, (made, fee) in TAN_HIDES.items():
        yield f"tan {hide}", made, 1, {hide: 1, "coins": fee}, "", "a tanner"
    yield "spin wool", "ball of wool", 1, {"wool": 1}, "", "a spinning wheel"
    yield "spin flax", "bow string", 1, {"flax": 1}, "", "a spinning wheel"
    yield "mill", "pot of flour", 1, {"grain": 1, "pot": 1}, "", "the windmill"
    yield "milk", "bucket of milk", 1, {"bucket": 1}, "", "Lumbridge Farm"
    for n, (mat, q, lvl, _x) in CRAFT_RECIPES.items():
        yield (f"craft {n}", n, 1, {mat: q}, f"crafting {lvl}",
               "a needle and thread")
    yield ("craft crystal harpoon", "crystal harpoon", 1, CRYSTAL_HARPOON, "crafting 76", "")
    yield ("craft trident of the swamp", "trident of the swamp", 1,
           {"magic fang": 1, "trident of the seas": 1}, "crafting 59", "")
    for n, (gem, lvl, _x) in JEWELLERY.items():
        yield (f"craft {n}", n, 1, {"gold bar": 1, **({gem: 1} if gem else {})},
               f"crafting {lvl}", "a furnace")
    for ring, (made, lvl, _x, runes) in ENCHANT.items():
        yield f"enchant {ring}", made, 1, {ring: 1, **runes}, f"magic {lvl}", ""
    for uncut, (gem, lvl, _x) in GEM_CUT.items():
        yield f"cut {gem}", gem, 1, {uncut: 1}, f"crafting {lvl}", "a chisel"
    for logs, bows in FLETCH_CUT.items():
        for bow, lvl, _x in bows:
            yield f"fletch {bow}", bow, 1, {logs: 1}, f"fletching {lvl}", "a knife"
    for bare, (bow, lvl, _x) in FLETCH_STRING.items():
        yield (f"string {bow}", bow, 1, {bare: 1, "bow string": 1},
               f"fletching {lvl}", "")
    for ammo, (lvl, _bar, n, _x) in FLETCH_AMMO.items():
        yield (f"fletch {ammo}", ammo, n, _ammo_mats(ammo), f"fletching {lvl}",
               "your fletching bench")
    for logs, (plank, fee) in _SAW.items():
        yield f"saw {logs}", plank, 1, {logs: 1, "coins": fee}, "", "the sawmill"
    for rune, (lvl, _x) in RUNECRAFT.items():
        yield ("craftrune", rune, 1, {"rune essence": 1}, f"runecrafting {lvl}",
               f"the {rune[:-5]} altar")
    for seed, (_patch, lvl, _px, crop, *_r) in SEEDS.items():
        yield (f"farm {_crop_name(seed)}", crop, 0, {seed: 1}, f"farming {lvl}",
               f"{'an' if _patch == 'allotment' else 'a'} {_patch} patch")
    yield ("bless spirit shield", "blessed spirit shield", 1,
           {"spirit shield": 1, "holy elixir": 1}, "prayer 85", "an altar")
    for kind, (lvl, arrow, n, old, coins) in AVA_DEVICES.items():
        mats = {arrow: n} if arrow else {}
        if kind == "assembler":
            mats["vorkath's head"] = 1
        mats[old or "coins"] = 1 if old else coins
        yield (f"ava {kind}", f"ava's {kind}", 1, mats, f"ranged {lvl}",
               "Ava in Draynor Manor")


def _odds(chance):
    return "always" if chance >= 1 else f"1 in {max(2, round(1 / chance)):,}" \
        if chance < 0.67 else "often"


def _build_guide():
    guide = {i: {"get": [], "make": [], "use": []} for i in ITEMS}

    def put(item, part, text):
        if item in guide and text not in guide[item][part]:
            guide[item][part].append(text)

    def mats(d):
        return " + ".join(f"{q:,} {i}" for i, q in d.items())

    smith = {}
    for cmd, made, n, needs, skill, where in _recipes():
        extra = ", ".join(x for x in (skill, where) if x)
        some = f" (makes {n})" if n > 1 else " (makes several)" if not n else ""
        put(made, "make", f"'{cmd}' from {mats(needs)}{some}"
            + (f"; {extra}" if extra else ""))
        for m in needs:
            if m == "coins":
                continue
            if cmd.startswith("smith ") and m.endswith(" bar"):
                smith.setdefault(m, []).append(f"{made.split(' ', 1)[1]} {needs[m]}")
                continue
            rest = mats({i: q for i, q in needs.items() if i != m})
            put(m, "use", f"{made}: '{cmd}'"
                + (f" with {rest}" if rest else "") + (f"; {extra}" if extra else ""))
    for bar, kinds in smith.items():
        put(bar, "use", f"'smith {bar[:-4]} <item>' at an anvil, bars needed: "
            + ", ".join(kinds))

    # --- where it comes from ---
    for key, stock in SHOPS.items():
        where = _rooms_with(lambda r: r.get("shop") == key)
        for i, cost in stock.items():
            if where:
                put(i, "get", f"shop: {where}, {cost:,} coins")
    homes = {}
    for r in ROOMS.values():
        for m in r.get("monsters") or []:
            homes.setdefault(m, r["name"])
    drops = {}
    for m, d in MONSTERS.items():
        for i, _lo, _hi, chance in d.get("drops") or []:
            drops.setdefault(i, []).append((-chance, m))
    for i, by in drops.items():
        best = sorted(by)
        put(i, "get", "dropped by " + ", ".join(
            m + (f" ({homes[m]}, {_odds(-c)})" if m in homes else f" ({_odds(-c)})")
            for c, m in best[:4])
            + (f" and {len(best) - 4} more" if len(best) > 4 else ""))
    for t, (i, lvl, _x) in TREES.items():
        put(i, "get", f"'chop {t}', woodcutting {lvl}: "
            + _rooms_with(lambda r: t in (r.get("trees") or [])))
    for t, (i, lvl, _x) in ROCKS.items():
        put(i, "get", f"'mine {t}', mining {lvl}: "
            + _rooms_with(lambda r: t in (r.get("rocks") or [])))
    gem_rock = _rooms_with(lambda r: "gem rock" in (r.get("rocks") or []))
    for i in GEM_CUT:
        put(i, "get", "a rare find while mining any ore"
            + (f"; often from the gem rock: {gem_rock}" if gem_rock else ""))
    for tool, fish in FISH.items():
        for i, lvl, _x in fish:
            put(i, "get", f"'fish {i.replace('raw ', '')}', fishing {lvl}, {FISH_SPOTS[tool][1]}: "
                + _rooms_with(lambda r: tool in (r.get("fish_tools") or [])))
    for r in ROOMS.values():
        for i in r.get("pick") or []:
            put(i, "get", f"'pick {i}': {r['name']}")
        if r.get("key"):
            put(r["key"], "use", f"opens the way to {r['name']} (used up)")
    for stall, (lvl, _x, loot) in STALLS.items():
        for i, _w in loot:
            put(i, "get", f"'steal {stall}', thieving {lvl}: "
                + _rooms_with(lambda r: stall in (r.get("stalls") or [])))
    for prey, (trap, lvl, _t, _x, loot) in HUNT.items():
        put(trap, "use", f"'settrap {prey}', hunter {lvl}")
        for i in loot:
            put(i, "get", f"'settrap {prey}', hunter {lvl}")
    for i, _w in _NEST_LOOT:
        put(i, "get", "bird's nests, a rare find while chopping trees")
    for i in WYSON_NEST:
        put(i, "get", "Wyson in Falador Park, for mole claws and skins")
    for i in MOLE_PARTS:
        put(i, "use", "'wyson all' in Falador Park: a nest of seeds for each")
    for i, d in SEEDS.items():
        if d[0] != "tree":
            put(i, "use", "'deposit seeds' for your gardeners to plant")
    for i in BARROWS_GEAR:
        put(i, "get", "the Barrows chest ('loot' after all six brothers)")
    for i in DEFENDER_ORDER:
        put(i, "get", "cyclopes in the Warriors' Guild, one tier at a time"
            + (", 1 in 100" if i == "dragon defender" else ", 1 in 5"))
    for i in SLAYER_REWARDS:
        put(i, "get", f"'slayerbuy {i}' in Edgeville, {SLAYER_REWARDS[i][0]} points")
    for i, cost in TOKKUL_SHOP.items():
        put(i, "get", f"'redeem {i}' in Mor Ul Rek, {cost:,} tokkul")
        put("tokkul", "use", f"{i}: 'redeem {i}' in Mor Ul Rek, {cost:,}")
    for job, i in _KINGDOM_YIELD.items():
        put(i, "get", f"your kingdom of Miscellania ('kingdom focus {job}')")
    for s in SKILLS:
        put(f"{s} cape", "get", f"'skillcape {s}' in Draynor Village at level 99, "
            f"{SKILLCAPE_PRICE:,} coins")
    for raw, (_done, burnt, _l) in RAW_TO_COOKED.items():
        put(burnt, "get", "food that burns while you cook")
    for i, text in (
            ("bird's nest", "chopping trees, a rare find"),
            ("bird's nest", "Wyson in Falador Park, one for each mole claw or skin"),
            ("bird's nest", "the bird table at your house"),
            ("egg", "'collect' at Lumbridge Farm"),
            ("wool", "'shear' the sheep at Lumbridge Farm or the cow field"),
            ("fire cape", "win the Fight Caves"),
            ("infernal cape", "win the Inferno"),
            ("pharaoh's sceptre", "'plunder' the last room in Sophanem, rare"),
            ("rotten food", "a ghast's touch spoils the food you carry"),
            ("fused ring", "'fuse <ring> with <ring>' at your ring workbench"),
            ("death rune", "the Barrows chest"), ("chaos rune", "the Barrows chest"),
            ("nature rune", "the Barrows chest")):
        put(i, "get", text)
    p0 = Player("guide")                        # the starting kit
    for i in [*p0.inventory, *filter(None, p0.equipment.values())]:
        put(i, "get", "you start with it")

    # --- what it is for ---
    casts = {}
    for n, s in SPELLS.items():
        for rune in s["runes"]:
            casts.setdefault(rune, []).append(n)
    for rune, spells in casts.items():
        put(rune, "use", "spells: " + ", ".join(spells))
    for table, title in ((FURNITURE, "furniture"), (HOUSE_UPGRADES, "house upgrades")):
        parts = {}
        for n, row in table.items():
            for i, q in (row[1] if table is FURNITURE else row[2]).items():
                parts.setdefault(i, []).append(f"{n} {q}")
        for i, names in parts.items():
            put(i, "use", f"{title} ('build <name>'): " + ", ".join(names))
    for kind, row in CONTRACTS.items():
        put(row[1], "use", f"{kind} carpentry contracts")
    for i, d in ITEMS.items():
        if "log_fm_xp" in d:
            put(i, "use", f"'light {i}' for firemaking XP; 'bonfire {i}' burns "
                f"{BONFIRE_LOGS} for extra hitpoints over {BONFIRE_KILLS[i]} kills")
        if "bury" in d:
            put(i, "use", f"'bury {i}' or 'worship {i}' at the Ectofuntus, for "
                "prayer XP")
        tool = d.get("tool")
        if tool in TOOL_SKILL:
            put(i, "use", TOOL_SKILL[tool])
        elif tool in [k for k, _n in FISH_SPOTS.values()]:
            put(i, "use", "fishing: " + ", ".join(
                f[0] for t, fish in FISH.items() if FISH_SPOTS[t][0] == tool for f in fish))
        elif tool in _TOOL_USES:
            put(i, "use", _TOOL_USES[tool])
        if i in AMMO:
            put(i, "use", "ammunition for " + ("bows" if AMMO[i][0] == "arrow"
                                               else "crossbows"))
        elif d.get("equip"):
            put(i, "use", f"'equip {i}'")
        if i in POTIONS:
            put(i, "use", f"'drink {i}'")
        elif d.get("heal"):
            put(i, "use", f"'eat {i}', heals {d['heal']}")
    for i, uses in _OTHER_USES.items():
        for u in uses:
            put(i, "use", u)
    for table, part in ((_QUEST_NEEDS, "use"), (_QUEST_GIVES, "get")):
        for q, items in table.items():
            for i in items:
                put(i, part, _quest(q))
    for boss, pet in PETS.items():
        put(pet, "get", f"{boss}, about 1 in {round(1 / PET_CHANCE)} kills")
    for i, w in TOA_UNIQUES.items():
        put(i, "get", f"the Tombs of Amascut, {w} in 24 of its rare rewards")
    for i in ("honey locust", "ambrosia"):
        put(i, "get", "a helpful spirit, between bosses in the Tombs of Amascut")
    put("mark of grace", "get", f"one finished rooftop lap in {round(1 / MARK_CHANCE)}")
    for s, (n, _slot) in GRACE.items():
        put(f"graceful {s}", "get", f"Grace in Burthorpe, {n} marks of grace")
    for i, d in ITEMS.items():
        if i != "coins" and not d.get("no_ge"):
            put(i, "get", f"Grand Exchange, {d['value']:,} coins, once you have had one")
    return guide


def _item_guide(item):
    if not _GUIDE:
        _GUIDE.update(_build_guide())
    return _GUIDE.get(item)


_GUIDE_TITLES = (("get", "Get it"), ("make", "Make it"), ("use", "Use it"))


def _guide_lines(item, only=None, most=8):
    """['Get it: ...'] for the panel and for 'examine'."""
    g, out = _item_guide(item), []
    for part, title in _GUIDE_TITLES:
        rows = g[part]
        if only and part != only:
            continue
        if part == "use" and not rows:
            rows = ["nothing but selling it"]
        for row in rows[:most]:
            out.append((title, row))
        if len(rows) > most:
            out.append((title, f"and {len(rows) - most} more"))
    return out


def _say_guide(item, only=None):
    last = None
    for title, row in _guide_lines(item, only):
        if title != last:
            say(f"  {title}:", "gold")
        last = title
        say(f"   - {row}", "white")


def cmd_use(p, arg):
    want = arg.strip().lower()
    if not want:
        say("Use what? 'use <item>' lists what an item is for.", "grey")
        return
    item = want if want in ITEMS else _resolve_named(want, p.inventory)
    if item is _ASKED:
        return
    if not item:
        item = _resolve_named(want, ITEMS)
        if item is _ASKED:
            return
    if not item:
        say(f"No such item: {want}.")
        return
    say(f"{item} (you have {p.count(item):,})", "bwhite")
    _say_guide(item, "use")


HANDLERS["use"] = cmd_use
