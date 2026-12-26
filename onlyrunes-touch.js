// OnlyRunes touch layout, for beta.onlyrunes.net.
// One scroll area, buttons that act on finger-down, hold to repeat.
// A Look Up panel: items with prices and trading, monsters, and how to train each skill.
// Clicks the page's own controls. Reads the save to show coins and what you carry; never writes it.
(() => {
  if (!/(^|\.)onlyrunes\.net$/.test(location.hostname) || window.__orTouch) return;
  window.__orTouch = true;

  const CSS = `
  #orMenu, #orLoad, .orMore { display: none; }
  html.ort, html.ort body { height: 100%; overflow: hidden; overscroll-behavior: none; }
  html.ort body { position: fixed; left: 0; right: 0; top: var(--ortop, 0px);
    height: var(--orvh, 100dvh); min-height: 0; }
  html.ort header, html.ort .hint, html.ort footer, html.ort #sidepanel { display: none; }
  html.ort #frame { flex: 1; min-height: 0; align-items: stretch; }
  html.ort #shell { padding: 6px 8px; min-height: 0; max-width: none; }
  html.ort #statusbar { gap: 4px 12px; font-size: 12px; padding: 5px 9px;
    margin-bottom: 6px; flex: none; }
  html.ort .meter { width: 48px; }
  html.ort #terminal { flex: 1 1 0; height: auto; min-height: 0; padding: 0; touch-action: none; }
  html.ort #terminal .xterm { height: 100%; padding: 6px 0 4px 8px; }
  html.ort #terminal .xterm-rows { pointer-events: none; }
  html.ort #orLoad, html.ort #actions, html.ort #navbar, html.ort #quickbar,
  html.ort #inputbar { flex: none; margin: 6px 0 0; }
  html.ort #orLoad, html.ort #actions, html.ort #navbar, html.ort #quickbar,
  html.ort #inputbar button { touch-action: none; user-select: none;
    -webkit-user-select: none; -webkit-touch-callout: none;
    -webkit-tap-highlight-color: transparent; }
  html.ort #orLoad, html.ort #actions { order: 1; } html.ort #quickbar { order: 2; }
  html.ort #navbar { order: 3; } html.ort #inputbar { order: 4; }
  html.ort .panel-title, html.ort #navbar .navlbl { display: none; }
  html.ort .chips { gap: 6px; }
  html.ort .chip { padding: 3px 4px; }
  html.ort .btn, html.ort .navbtn, html.ort .chip .act { min-height: 44px;
    min-width: 44px; padding: 6px 12px; font-size: 14px; }
  html.ort #actions.combat { padding: 6px; }
  html.ort #navbar { gap: 6px; }
  html.ort .navbtn { flex: 1 1 auto; order: 1; }
  html.ort #navbar .orBreak { flex: 1 0 100%; height: 0; margin-top: -6px; order: 2; }
  html:not(.ort) #navbar .orBreak, html:not(.ort) #navbar .orOff { display: none; }
  html.ort #navbar .orDir { flex: 1 0 calc(25% - 6px); padding: 6px 2px; }
  html.ort .orOff { opacity: .25; }
  html.ort #navbar [data-ord="0"] { order: 3; } html.ort #navbar [data-ord="1"] { order: 4; }
  html.ort #navbar [data-ord="2"] { order: 5; } html.ort #navbar [data-ord="3"] { order: 6; }
  html.ort #quickbar { display: none; }
  html.ort.orm #quickbar { display: grid;
    grid-template-columns: repeat(auto-fit, minmax(92px, 1fr)); }
  html.ort.orm #actions { display: none; }
  html:not(.ort) #orItemsBtn { display: none; }
  html.ort #orMenu, html.ort .orMore, html.ort #orLoad.on { display: block; }
  html.ort #sendBtn { min-height: 44px; }
  html.ort .orHeld { filter: brightness(1.7); }
  #orItems { display: none; }
  html.ori #orItems { display: flex; flex-direction: column; position: fixed; left: 0; right: 0;
    top: 0; height: var(--orvh, 100dvh); z-index: 50; background: #0e1014; color: #e6ebf2;
    font: 15px/1.4 Inter, system-ui, sans-serif; }
  #orItems .top { flex: none; padding: 8px; display: grid; gap: 8px;
    grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); border-bottom: 1px solid #2a2f3a; }
  #orItems input, #orItems .tabs { grid-column: 1 / -1; min-width: 0; }
  #orItems .tabs { display: flex; gap: 6px; }
  #orItems .tabs button { padding: 0 10px; }
  #orItems .tabs [aria-pressed="true"] { background: #2b5fa8; border-color: #2b5fa8; }
  #orItems .tabs .close { margin-left: auto; }
  #orItems .way { align-items: flex-start; }
  #orItems .row.way small { display: block; margin: 0; }
  #orItems .way i { text-align: right; white-space: nowrap; }
  #orItems .way em { display: block; font-style: normal; font-size: 13px; color: #56e04f; }
  #orItems .locked { opacity: .5; }
  #orItems input, #orItems select, #orItems button { min-height: 44px; font: inherit; font-size: 16px;
    color: inherit; background: #1a1e27; border: 1px solid #2a2f3a; border-radius: 9px; padding: 0 12px; }
  #orItems .top select { width: 100%; }
  #orItems .coins { text-align: right; order: 1; color: #ffce42; font-variant-numeric: tabular-nums; }
  #orItems .say { font-size: 13px; color: #aeb6c4; }
  #orItems .list { flex: 1; min-height: 0; overflow-y: auto; -webkit-overflow-scrolling: touch;
    overscroll-behavior: contain; touch-action: pan-y; padding: 0 8px 24px; }
  #orItems .row { display: flex; width: 100%; min-height: 48px; align-items: center; gap: 10px;
    background: none; border: 0; border-bottom: 1px solid #1d212b; border-radius: 0;
    padding: 6px 4px; text-align: left; }
  #orItems .row b { flex: 1; min-width: 0; font-weight: 500; }
  #orItems .row small { color: #aeb6c4; font-weight: 400; margin-left: 8px; }
  #orItems .row i { font-style: normal; color: #ffce42; font-variant-numeric: tabular-nums; }
  #orItems .more { padding: 8px 4px 14px; border-bottom: 1px solid #1d212b; color: #c8cdd6; }
  #orItems .more p { margin: 0 0 4px; font-size: 14px; }
  #orItems .trade { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 10px; }
  #orItems button:disabled { opacity: .35; }
  html.ort.ork #actions, html.ort.ork #navbar, html.ort.ork #quickbar { display: none; }`;

  const $ = (id) => document.getElementById(id);
  let root;                       // set in start(): the early placeholder gets replaced
  const on = () => root.classList.contains("ort");

  // [name, value, category, members only, details], taken from the game's own item
  // table at commit a896864. The Grand Exchange buys and sells at exactly this value.
  const ITEMS = [
    ["abyssal bludgeon",2000000,"w",1,"Weapon (two-handed)|Attack: crush +102|Bonus: strength +85|Needs 70 strength, 70 attack|Effect: two hands of pure crush — the carapace-cracker|Dropped by: abyssal sire"],
    ["abyssal dagger",1500000,"w",1,"Weapon|Attack: stab +75, slash +40|Bonus: strength +75|Needs 70 attack|Dropped by: abyssal sire"],
    ["abyssal whip",120001,"w",1,"Weapon|Attack: slash +82|Bonus: strength +82|Needs 70 attack|Special: Energy Drain (50%), an accurate lash that restores 25 run energy|Dropped by: abyssal sire, abyssal demon"],
    ["adamant arrow",17,"w",0,"Ammo|Bonus: ranged strength +31|Dropped by: ice giant"],
    ["adamant axe",400,"t",0],
    ["adamant bar",600,"m",0,"Dropped by: adamant dragon, zalcano, gargoyle, aviansie"],
    ["adamant bolts",58,"w",1,"Ammo|Bonus: ranged strength +100|Needs 36 ranged"],
    ["adamant chainbody",1875,"a",0,"Body|Defence: stab +32, slash +46, crush +53, ranged +32|Needs 30 defence"],
    ["adamant dagger",250,"w",0,"Weapon|Attack: stab +15, slash +8, crush -4|Bonus: strength +14|Needs 30 attack"],
    ["adamant defender",12000,"a",1,"Shield|Attack: stab +17, slash +17, crush +17|Defence: stab +17, slash +17, crush +17|Bonus: strength +5"],
    ["adamant full helm",875,"a",0,"Head|Attack: ranged -3, magic -6|Defence: stab +19, slash +21, crush +16, ranged +19, magic -1|Needs 30 defence"],
    ["adamant kiteshield",1500,"a",0,"Shield|Attack: ranged -3, magic -8|Defence: stab +27, slash +31, crush +29, ranged +29, magic -1|Needs 30 defence"],
    ["adamant med helm",450,"a",0,"Head|Defence: stab +13, slash +14, crush +13, ranged +13, magic -1|Needs 30 defence"],
    ["adamant pickaxe",500,"w",0,"Weapon|Attack: stab +17, slash -2, crush +15|Defence: slash +1|Bonus: strength +19|Needs 30 attack"],
    ["adamant platebody",2500,"a",0,"Body|Attack: ranged -15, magic -30|Defence: stab +65, slash +63, crush +55, ranged +63, magic -6|Needs 30 defence"],
    ["adamant platelegs",1750,"a",0,"Legs|Attack: ranged -11, magic -21|Defence: stab +33, slash +31, crush +29, ranged +31, magic -4|Needs 30 defence"],
    ["adamant scimitar",1000,"w",0,"Weapon|Attack: stab +6, slash +29, crush -2|Defence: slash +1|Bonus: strength +28|Needs 30 attack"],
    ["adamant sword",750,"w",0,"Weapon|Attack: stab +23, slash +18, crush -2|Defence: slash +2, crush +1|Bonus: strength +24|Needs 30 attack"],
    ["adamantite ore",240,"m",0,"Dropped by: bronze dragon"],
    ["agility cape",99000,"a",0,"Cape|Defence: stab +9, slash +9, crush +9, ranged +9, magic +9|Bonus: prayer +1|Needs 99 agility"],
    ["ahrim's robetop",700000,"a",1,"Body|Attack: magic +22|Defence: stab +35, slash +30, crush +40, magic +60|Needs 70 magic|Effect: SET (weapon+body): magic hits may sap the monster's strength"],
    ["ahrim's staff",700000,"w",1,"Weapon|Attack: magic +25|Defence: magic +15|Bonus: magic damage +5|Needs 70 magic|Effect: SET (weapon+body): magic hits may sap the monster's strength"],
    ["air rune",4,"r",0,"Shops: West Varrock 4; Magic Guild 4"],
    ["air talisman",50,"m",0],
    ["amulet of accuracy",500,"a",0,"Amulet|Attack: stab +4, slash +4, crush +4, ranged +4, magic +4"],
    ["amulet of defence",600,"a",0,"Amulet|Defence: stab +7, slash +7, crush +7, ranged +7, magic +7"],
    ["amulet of glory",17625,"a",1,"Amulet|Attack: stab +10, slash +10, crush +10, ranged +10, magic +10|Defence: stab +3, slash +3, crush +3, ranged +3, magic +3|Bonus: strength +6, prayer +3"],
    ["amulet of magic",1000,"a",0,"Amulet|Attack: magic +10"],
    ["amulet of power",1500,"a",0,"Amulet|Attack: stab +6, slash +6, crush +6, ranged +6, magic +6|Defence: stab +6, slash +6, crush +6, ranged +6, magic +6|Bonus: strength +6, prayer +1"],
    ["amulet of strength",1800,"a",0,"Amulet|Bonus: strength +10"],
    ["anti-dragon shield",40,"a",0,"Shield|Attack: ranged -2, magic -8|Defence: stab +7, slash +9, crush +8, ranged +9, magic +1|Effect: soaks dragonfire — breath damage cut to a third|Shops: Oziach's Hut 40"],
    ["antipoison",50,"f",0,"Shops: Tai Bwo Wannai 120|Dropped by: zulrah, scorpia"],
    ["archers ring",42000,"a",1,"Ring|Attack: ranged +4|Defence: ranged +4|Dropped by: dagannoth supreme"],
    ["armadyl chainskirt",2000000,"a",1,"Legs|Attack: ranged +20|Defence: stab +50, slash +50, crush +50, ranged +85, magic +45|Needs 70 ranged|Dropped by: kree'arra"],
    ["armadyl chestplate",2500000,"a",1,"Body|Attack: ranged +33|Defence: stab +55, slash +55, crush +55, ranged +90, magic +50|Needs 70 ranged|Dropped by: kree'arra"],
    ["armadyl godsword",3000000,"w",1,"Weapon (two-handed)|Attack: slash +95, crush +80|Bonus: strength +110|Needs 75 attack|Special: Judgement (50%), the heaviest single strike in the game"],
    ["armadyl hilt",500000,"m",1,"Dropped by: kree'arra"],
    ["ashes",1,"m",0,"Dropped by: greater demon, lesser demon"],
    ["astral rune",120,"r",1,"Effect: moonclan rune — fuels the lunar spellbook|Shops: Lunar Isle 120"],
    ["attack cape",99000,"a",0,"Cape|Defence: stab +9, slash +9, crush +9, ranged +9, magic +9|Bonus: prayer +1|Needs 99 attack"],
    ["attack potion",40,"f",0],
    ["avernic defender",4000000,"a",1,"Shield|Attack: stab +30, slash +30, crush +30|Defence: stab +65, slash +68, crush +71|Bonus: strength +8|Needs 70 defence|Effect: the finest defender in Gielinor — offhand offence and defence both"],
    ["ball of wool",12,"m",0,"Shops: Crafting Guild 12"],
    ["banana",2,"f",0,"Heals 2|Shops: Tree Gnome Stronghold 5; Tai Bwo Wannai 3|Dropped by: monkey"],
    ["bandos chestplate",2500000,"a",1,"Body|Defence: stab +92, slash +90, crush +88, ranged +92, magic -5|Bonus: strength +4|Needs 65 defence|Dropped by: general graardor"],
    ["bandos godsword",3000000,"w",1,"Weapon (two-handed)|Attack: slash +95, crush +80|Bonus: strength +110|Needs 75 attack|Special: Warstrike (50%), a colossal blow that shatters the enemy's defences"],
    ["bandos hilt",500000,"m",1,"Dropped by: general graardor"],
    ["bandos tassets",2000000,"a",1,"Legs|Defence: stab +85, slash +82, crush +80, ranged +85, magic -5|Bonus: strength +2|Needs 65 defence|Dropped by: general graardor"],
    ["barrows gloves",1500000,"a",1,"Gloves|Attack: stab +12, slash +12, crush +12, ranged +12, magic +6|Defence: stab +12, slash +12, crush +12, ranged +12, magic +12|Bonus: strength +12|Needs 40 defence|Effect: the Culinaromancer's masterwork — the finest gloves ever stitched, for any style of fight"],
    ["berserker helm",60000,"a",1,"Head|Attack: ranged -5, magic -5|Defence: stab +31, slash +29, crush +33, ranged +30|Bonus: strength +3|Needs 45 defence"],
    ["berserker ring",45000,"a",1,"Ring|Defence: stab +4, slash +4, crush +4|Bonus: strength +4|Dropped by: dagannoth rex"],
    ["big bones",3,"m",0,"Dropped by: bloodveld, callisto, cave horror, cerberus, corporeal beast, cyclops, dad, experiment"],
    ["bird snare",6,"m",0,"Shops: Feldip Hunting Grounds 6"],
    ["black bead",2,"m",0,"Dropped by: imp"],
    ["black cape",20,"a",0,"Cape|Defence: slash +1, crush +1, ranged +2"],
    ["black chainbody",525,"a",0,"Body|Defence: stab +22, slash +32, crush +37, ranged +22|Needs 10 defence"],
    ["black dagger",70,"w",0,"Weapon|Attack: stab +10, slash +5, crush -4|Bonus: strength +7|Needs 10 attack|Dropped by: black knight"],
    ["black defender",3000,"a",1,"Shield|Attack: stab +11, slash +11, crush +11|Defence: stab +11, slash +11, crush +11|Bonus: strength +4"],
    ["black full helm",245,"a",0,"Head|Attack: ranged -3, magic -6|Defence: stab +12, slash +13, crush +10, ranged +12, magic -1|Needs 10 defence"],
    ["black kiteshield",420,"a",0,"Shield|Attack: ranged -3, magic -8|Defence: stab +17, slash +19, crush +18, ranged +18, magic -1|Needs 10 defence|Dropped by: black knight"],
    ["black mask",800000,"a",1,"Head|Attack: stab +1, slash +1, crush +1|Defence: stab +6, slash +6, crush +6, ranged +5|Needs 10 defence|Effect: +15% accuracy and damage against your slayer task (the slayer helmet's dark heart)|Dropped by: cave horror"],
    ["black med helm",126,"a",0,"Head|Defence: stab +9, slash +10, crush +9, ranged +9, magic -1|Needs 10 defence"],
    ["black platebody",700,"a",0,"Body|Attack: ranged -15, magic -30|Defence: stab +41, slash +40, crush +30, ranged +40, magic -6|Needs 10 defence"],
    ["black platelegs",490,"a",0,"Legs|Attack: ranged -11, magic -21|Defence: stab +21, slash +20, crush +19, ranged +20, magic -4|Needs 10 defence"],
    ["black scimitar",280,"w",0,"Weapon|Attack: stab +4, slash +19, crush -2|Defence: slash +1|Bonus: strength +14|Needs 10 attack"],
    ["black sword",210,"w",0,"Weapon|Attack: stab +14, slash +10, crush -2|Defence: slash +2, crush +1|Bonus: strength +12|Needs 10 attack"],
    ["blade of saeldor",5200000,"w",1,"Weapon|Attack: stab +55, slash +94, crush +40|Bonus: strength +89|Needs 80 attack|Effect: a sword sung from crystal — the sharpest slash in Gielinor"],
    ["blessed spirit shield",600000,"a",1,"Shield|Defence: stab +45, slash +45, crush +45, ranged +45, magic +45|Bonus: prayer +3|Needs 70 defence, 60 prayer"],
    ["blonde wig",2,"m",0],
    ["blood diamond",5000,"m",1],
    ["blood rune",400,"r",1,"Shops: West Varrock 450; Magic Guild 380|Dropped by: kolodion, nex, chaos elemental, dagannoth prime, kraken, dagannoth, fire giant"],
    ["blue cape",20,"a",0,"Cape|Defence: slash +1, crush +1, ranged +2"],
    ["blurite ore",60,"m",0],
    ["body rune",3,"r",0,"Shops: West Varrock 3"],
    ["bones",1,"m",0,"Dropped by: aviansie, barbarian, black knight, chaos druid, chicken, commander zilyana, cow, dagannoth"],
    ["bottle of rum",30,"f",1,"Heals 5|Shops: Mos Le'Harmless 30|Dropped by: pirate"],
    ["bow string",12,"m",0,"Shops: Crafting Guild 12"],
    ["box trap",38,"m",0,"Shops: Feldip Hunting Grounds 38"],
    ["bread",12,"f",0,"Heals 5|Shops: Lumbridge General Store 12; Shantay Pass 12; Mos Le'Harmless 10"],
    ["bronze arrow",2,"w",0,"Ammo|Bonus: ranged strength +7"],
    ["bronze axe",16,"t",0],
    ["bronze bar",40,"m",0,"Dropped by: bronze dragon"],
    ["bronze chainbody",75,"a",0,"Body|Defence: stab +7, slash +11, crush +13, ranged +7|Needs 1 defence|Shops: East Falador 60"],
    ["bronze dagger",10,"w",0,"Weapon|Attack: stab +4, slash +2, crush -4|Bonus: strength +3|Needs 1 attack"],
    ["bronze defender",300,"a",1,"Shield|Attack: stab +3, slash +3, crush +3|Defence: stab +3, slash +3, crush +3|Bonus: strength +1"],
    ["bronze full helm",35,"a",0,"Head|Attack: ranged -3, magic -6|Defence: stab +4, slash +5, crush +3, ranged +4, magic -1|Needs 1 defence"],
    ["bronze key",1,"m",0],
    ["bronze kiteshield",60,"a",0,"Shield|Attack: ranged -3, magic -8|Defence: stab +5, slash +7, crush +6, ranged +6, magic -1|Needs 1 defence"],
    ["bronze med helm",18,"a",0,"Head|Defence: stab +3, slash +4, crush +3, ranged +3, magic -1|Needs 1 defence|Shops: East Falador 24"],
    ["bronze pickaxe",20,"w",0,"Weapon|Attack: stab +4, slash -2, crush +2|Defence: slash +1|Bonus: strength +5|Needs 1 attack"],
    ["bronze platebody",100,"a",0,"Body|Attack: ranged -15, magic -30|Defence: stab +15, slash +14, crush +9, ranged +14, magic -6|Needs 1 defence"],
    ["bronze platelegs",70,"a",0,"Legs|Attack: ranged -11, magic -21|Defence: stab +8, slash +7, crush +6, ranged +7, magic -4|Needs 1 defence"],
    ["bronze scimitar",40,"w",0,"Weapon|Attack: stab +1, slash +7, crush -2|Defence: slash +1|Bonus: strength +6|Needs 1 attack|Shops: Al Kharid 32"],
    ["bronze sword",30,"w",0,"Weapon|Attack: stab +4, slash +3, crush -2|Defence: slash +2, crush +1|Bonus: strength +5|Needs 1 attack|Dropped by: barbarian"],
    ["bucket",2,"m",0,"Shops: Lumbridge General Store 2"],
    ["bucket of milk",6,"m",0],
    ["bucket of water",8,"m",0,"Shops: Lumbridge General Store 8"],
    ["burnt chicken",1,"m",0],
    ["burnt fish",1,"m",0],
    ["burnt lobster",1,"m",0],
    ["burnt meat",1,"m",0],
    ["burnt shrimp",1,"m",0],
    ["burnt swordfish",1,"m",0],
    ["burnt tuna",1,"m",0],
    ["cabbage",1,"f",0,"Heals 2|Shops: Lumbridge General Store 1"],
    ["cabbage seed",4,"s",0,"Shops: Falador Park 8|Dropped by: goblin"],
    ["cadantine",15,"m",0],
    ["cake",30,"f",0,"Heals 4"],
    ["cape of legends",1200,"a",1,"Cape|Defence: stab +7, slash +7, crush +7, ranged +7, magic +7|Bonus: strength +1"],
    ["chaos rune",90,"r",0,"Shops: West Varrock 90; Magic Guild 90|Dropped by: abyssal demon, dark wizard"],
    ["chef's hat",1,"a",0,"Head"],
    ["chinchompa",700,"m",0],
    ["chisel",1,"t",0,"Shops: Lumbridge General Store 1; Crafting Guild 1"],
    ["chocolate dust",8,"m",0,"Shops: Edgeville 8"],
    ["clay",25,"m",0],
    ["climbing boots",120,"a",1,"Boots|Defence: slash +2, crush +2|Bonus: strength +2"],
    ["coal",50,"m",0],
    ["coif",200,"a",0,"Head|Attack: ranged +2, magic -1|Defence: stab +4, slash +6, crush +8, ranged +4, magic +4"],
    ["construction cape",99000,"a",0,"Cape|Defence: stab +9, slash +9, crush +9, ranged +9, magic +9|Bonus: prayer +1|Needs 99 construction"],
    ["cooked anchovies",6,"f",0,"Heals 1"],
    ["cooked bird meat",8,"f",0,"Heals 4"],
    ["cooked chicken",8,"f",0,"Heals 3"],
    ["cooked herring",12,"f",0,"Heals 5"],
    ["cooked meat",8,"f",0,"Heals 3"],
    ["cooked pike",25,"f",0,"Heals 8"],
    ["cooked rat meat",3,"f",0,"Heals 3"],
    ["cooked salmon",30,"f",0,"Heals 9"],
    ["cooked sardine",8,"f",0,"Heals 4"],
    ["cooked shrimp",5,"f",0,"Heals 3"],
    ["cooked trout",20,"f",0,"Heals 7"],
    ["cooking cape",99000,"a",0,"Cape|Defence: stab +9, slash +9, crush +9, ranged +9, magic +9|Bonus: prayer +1|Needs 99 cooking"],
    ["cooking gauntlets",30000,"a",1,"Gloves|Defence: stab +2, slash +2, crush +2|Effect: heatproof chef's gauntlets — food burns far less often on your watch"],
    ["copper ore",20,"m",0],
    ["cosmic rune",120,"r",0,"Shops: West Varrock 120; Magic Guild 100; Lunar Isle 150"],
    ["cowhide",12,"m",0,"Dropped by: cow"],
    ["crafting cape",99000,"a",0,"Cape|Defence: stab +9, slash +9, crush +9, ranged +9, magic +9|Bonus: prayer +1|Needs 99 crafting"],
    ["crystal armour seed",800000,"s",1,"Effect: sing it into crystal armour ('craft crystal body' / 'legs')|Dropped by: crystalline hunllef, zalcano"],
    ["crystal body",1500000,"a",1,"Body|Attack: ranged +14, magic +10|Defence: stab +70, slash +78, crush +72, ranged +80, magic +55|Needs 70 defence, 72 crafting|Effect: hybrid crystal plate — arrows and spells both fly truer"],
    ["crystal legs",1100000,"a",1,"Legs|Attack: ranged +9, magic +6|Defence: stab +45, slash +50, crush +47, ranged +52, magic +35|Needs 70 defence, 72 crafting"],
    ["crystal shard",1200,"m",1,"Effect: a splinter of living crystal — Prifddinas hums with them|Dropped by: crystalline hunllef, zalcano, elf warrior"],
    ["cup of tea",10,"f",0,"Heals 3"],
    ["dagannoth bones",110,"m",1,"Dropped by: dagannoth prime, dagannoth rex, dagannoth supreme"],
    ["death rune",220,"r",0,"Shops: Magic Guild 180; Lunar Isle 310|Dropped by: nex"],
    ["defence cape",99000,"a",0,"Cape|Defence: stab +9, slash +9, crush +9, ranged +9, magic +9|Bonus: prayer +1|Needs 99 defence"],
    ["defence potion",90,"f",0],
    ["dharok's greataxe",800000,"w",1,"Weapon (two-handed)|Attack: slash +90, crush +70|Bonus: strength +105|Needs 70 attack|Effect: SET (weapon+body): your max hit climbs as YOUR hp falls — up to double at death's door"],
    ["dharok's platebody",800000,"a",1,"Body|Defence: stab +90, slash +88, crush +85, ranged +90, magic -5|Needs 70 defence|Effect: SET (weapon+body): your max hit climbs as YOUR hp falls — up to double at death's door"],
    ["diamond",2000,"m",0],
    ["diamond amulet",3500,"a",0,"Amulet|Attack: stab +6, slash +6, crush +6, ranged +3, magic +3|Bonus: strength +3"],
    ["diamond ring",3525,"a",0,"Ring"],
    ["draconic visage",5000000,"m",1,"Effect: an ancient dragon mask — a smith can beat it into a dragonfire ward|Dropped by: vorkath, mithril dragon, rune dragon"],
    ["dragon axe",61000,"w",1,"Weapon|Attack: slash +38, crush +32|Bonus: strength +42|Needs 61 woodcutting|Effect: the finest axe in Gielinor — its edge counts as +3 woodcutting levels while you chop|Dropped by: dagannoth prime, dagannoth rex, dagannoth supreme"],
    ["dragon bolts",130,"w",1,"Ammo|Bonus: ranged strength +60|Effect: heavy dragon-tipped bolts for a crossbow|Dropped by: vorkath, rune dragon, adamant dragon, mithril dragon"],
    ["dragon bones",90,"m",0,"Dropped by: adamant dragon, bronze dragon, elvarg, green dragon, iron dragon, mithril dragon, red dragon, rune dragon"],
    ["dragon boots",20000,"a",1,"Boots|Attack: ranged -1, magic -3|Defence: stab +16, slash +17, crush +18|Bonus: strength +4|Needs 60 defence"],
    ["dragon chainbody",250000,"a",1,"Body|Attack: magic -15|Defence: stab +81, slash +93, crush +98, ranged +82, magic -3|Needs 60 defence|Dropped by: kalphite queen"],
    ["dragon dagger",30000,"w",1,"Weapon|Attack: stab +40, slash +25, crush -4, magic +1|Defence: magic +1|Bonus: strength +40|Needs 60 attack|Special: Puncture (25%), two lightning-fast stabs, +15% accuracy & damage|Dropped by: steel dragon"],
    ["dragon hunter crossbow",4200000,"w",1,"Weapon (two-handed)|Attack: ranged +95|Needs 65 ranged|Effect: a dragonbone crossbow — tears into dragons, +25% draconic|Dropped by: vorkath"],
    ["dragon hunter lance",3600000,"w",1,"Weapon|Attack: stab +85, slash +55, crush +55|Bonus: strength +78|Needs 78 attack|Effect: forged to butcher dragons — +25% against anything draconic"],
    ["dragon kiteshield",1600000,"a",1,"Shield|Attack: ranged -3, magic -8|Defence: stab +56, slash +60, crush +58, ranged +58, magic -1|Needs 60 defence"],
    ["dragon longsword",100000,"w",1,"Weapon|Attack: stab +58, slash +69, crush -2|Defence: slash +3, crush +2|Bonus: strength +71|Needs 60 attack|Special: Cleave (25%), a mighty cleave, +25% max hit"],
    ["dragon mace",50000,"w",1,"Weapon|Attack: stab +40, slash -2, crush +60|Bonus: strength +55, prayer +5|Needs 60 attack|Special: Shatter (25%), a colossal blow, +25% accuracy, +50% max hit|Dropped by: obor"],
    ["dragon med helm",60000,"a",1,"Head|Attack: magic -3|Defence: stab +33, slash +35, crush +32, ranged +34, magic -1|Needs 60 defence|Dropped by: king black dragon, elvarg, iron dragon"],
    ["dragon pickaxe",900000,"w",1,"Weapon|Attack: stab +28, crush +22|Bonus: strength +30|Needs 60 attack, 61 mining|Effect: the miner's dream — its point counts as +3 mining levels while you dig|Dropped by: callisto, chaos elemental, venenatis, vet'ion"],
    ["dragon platelegs",270000,"a",1,"Legs|Attack: ranged -11, magic -21|Defence: stab +68, slash +66, crush +63, ranged +65, magic -4|Needs 60 defence|Dropped by: king black dragon, steel dragon"],
    ["dragon scimitar",100000,"w",1,"Weapon|Attack: stab +8, slash +67, crush -2|Defence: slash +1|Bonus: strength +66|Needs 60 attack|Special: Sever (55%), a vicious slice, +25% accuracy, +10% max hit"],
    ["dragonfire ward",4000000,"a",1,"Shield|Defence: stab +20, slash +20, crush +20, ranged +22, magic +25|Needs 70 defence, 90 smithing|Effect: soaks dragonfire like an anti-dragon shield, and guards your magic besides"],
    ["dragonkin relic",0,"m",1,"Effect: a shard of Dragonkin work — Dallas Jones wants three"],
    ["earmuffs",200,"a",1,"Head|Defence: stab +1, slash +1, crush +1|Effect: blocks a banshee's scream (a slayer helmet also works)"],
    ["earth rune",4,"r",0,"Shops: West Varrock 4; Magic Guild 4; Lunar Isle 8|Dropped by: mountain troll"],
    ["egg",4,"m",0],
    ["emerald",400,"m",0],
    ["emerald amulet",1250,"a",0,"Amulet|Attack: ranged +3|Defence: ranged +2"],
    ["emerald ring",1275,"a",0,"Ring"],
    ["energy potion",80,"f",0],
    ["enhanced crystal weapon seed",4500000,"s",1,"Effect: the rarest song of the Gauntlet — becomes the blade of saeldor|Dropped by: crystalline hunllef"],
    ["eternal boots",700000,"a",1,"Boots|Attack: magic +8|Defence: stab +5, slash +5, magic +8|Needs 75 magic, 75 defence"],
    ["eternal crystal",300000,"m",1,"Dropped by: cerberus"],
    ["excalibur",20000,"w",1,"Weapon|Attack: stab +20, slash +29|Bonus: strength +25|Needs 30 attack|Quest-locked: Merlin's Crystal|Special: Sanctuary (100%), a warding strike: +8 defence for the rest of the fight|Effect: the Lady of the Lake's blade — its special hardens your defence by 8 for the fight"],
    ["eye of newt",3,"m",0,"Shops: Edgeville 3"],
    ["farming cape",99000,"a",0,"Cape|Defence: stab +9, slash +9, crush +9, ranged +9, magic +9|Bonus: prayer +1|Needs 99 farming"],
    ["feather",2,"m",0,"Shops: Port Sarim 2|Dropped by: chicken"],
    ["fire cape",50000,"a",1,"Cape|Attack: stab +1, slash +1, crush +1, ranged +1, magic +1|Defence: stab +11, slash +11, crush +11, ranged +11, magic +11|Bonus: strength +4, prayer +2|Effect: proof you conquered the Fight Caves; the best cape there is"],
    ["fire rune",4,"r",0,"Shops: West Varrock 4; Magic Guild 4|Dropped by: thermonuclear smoke devil, fire giant, smoke devil, red dragon"],
    ["firemaking cape",99000,"a",0,"Cape|Defence: stab +9, slash +9, crush +9, ranged +9, magic +9|Bonus: prayer +1|Needs 99 firemaking"],
    ["fishing cape",99000,"a",0,"Cape|Defence: stab +9, slash +9, crush +9, ranged +9, magic +9|Bonus: prayer +1|Needs 99 fishing"],
    ["fishing rod",5,"t",0,"Shops: Port Sarim 5"],
    ["flax",4,"m",0,"Shops: Crafting Guild 4"],
    ["fletching cape",99000,"a",0,"Cape|Defence: stab +9, slash +9, crush +9, ranged +9, magic +9|Bonus: prayer +1|Needs 99 fletching"],
    ["fly fishing rod",5,"t",0,"Shops: Port Sarim 5"],
    ["garlic",3,"m",0],
    ["ghost's skull",1,"m",0],
    ["giant key",1,"m",0,"Dropped by: hill giant"],
    ["glarial's amulet",100,"m",1],
    ["gnome cocktail",30,"f",1,"Heals 5|Shops: Tree Gnome Stronghold 30"],
    ["god cape",80000,"a",1,"Cape|Attack: magic +10|Defence: magic +10|Effect: imbued at the Mage Arena by the god you chose — the mage's cape|Dropped by: kolodion"],
    ["god staff",60000,"w",1,"Weapon|Attack: magic +6|Defence: magic +2|Needs 60 magic|Dropped by: kolodion"],
    ["godsword blade",350000,"m",1],
    ["godsword shard",100000,"m",1,"Dropped by: commander zilyana, general graardor, k'ril tsutsaroth, kree'arra"],
    ["gold amulet",350,"a",0,"Amulet"],
    ["gold bar",170,"m",0],
    ["gold ore",150,"m",0,"Dropped by: zalcano, gargoyle"],
    ["gold ring",315,"a",0,"Ring"],
    ["grain",4,"m",0],
    ["granite gloves",120000,"a",1,"Gloves|Defence: stab +8, slash +8, crush +8|Bonus: strength +2|Needs 50 defence|Dropped by: grotesque guardians"],
    ["granite hammer",400000,"w",1,"Weapon|Attack: crush +57|Bonus: strength +56|Needs 50 attack, 50 strength|Dropped by: grotesque guardians"],
    ["granite maul",50000,"w",1,"Weapon (two-handed)|Attack: crush +81|Bonus: strength +79|Needs 50 attack, 50 strength|Special: Quick Smash (50%), an instant second smash — two full hits|Dropped by: gargoyle"],
    ["granite ring",150000,"a",1,"Ring|Defence: stab +4, crush +8|Bonus: strength +2|Dropped by: grotesque guardians"],
    ["green cape",20,"a",0,"Cape|Defence: slash +1, crush +1, ranged +2"],
    ["green d'hide body",7800,"a",0,"Body|Attack: ranged +15, magic -15|Defence: stab +18, slash +27, crush +24, ranged +35, magic +20|Needs 40 ranged, 40 defence|Quest-locked: Dragon Slayer|Shops: Oziach's Hut 7,800"],
    ["green d'hide chaps",3900,"a",0,"Legs|Attack: ranged +8, magic -10|Defence: stab +12, slash +15, crush +18, ranged +17, magic +8|Needs 40 ranged"],
    ["green d'hide vambraces",2500,"a",0,"Gloves|Attack: ranged +8, magic -10|Defence: stab +1, slash +2, crush +2, magic +2|Needs 40 ranged"],
    ["green dragon leather",1700,"m",0],
    ["green dragonhide",1500,"m",0,"Dropped by: elvarg, green dragon"],
    ["grimy cadantine",5,"m",0],
    ["grimy guam",5,"m",0,"Shops: Edgeville 8|Dropped by: chaos druid, aberrant spectre, banshee"],
    ["grimy harralander",5,"m",0,"Dropped by: cave horror, deadly red spider, tribesman, moss giant"],
    ["grimy irit",5,"m",0],
    ["grimy kwuarm",5,"m",0],
    ["grimy marrentill",5,"m",0,"Shops: Edgeville 10|Dropped by: chaos druid, banshee"],
    ["grimy ranarr",5,"m",0,"Dropped by: obor, zulrah, abyssal sire, callisto, crystalline hunllef, the nightmare, venenatis, vet'ion"],
    ["grimy tarromin",5,"m",0,"Shops: Edgeville 14|Dropped by: aberrant spectre, chaos druid"],
    ["guam leaf",15,"m",0],
    ["guam seed",4,"s",0,"Shops: Falador Park 10|Dropped by: barbarian, hill giant"],
    ["guthan's platebody",750000,"a",1,"Body|Defence: stab +88, slash +86, crush +83, ranged +88, magic -5|Needs 70 defence|Effect: SET (weapon+body): a quarter of your hits siphon life, healing you"],
    ["guthan's warspear",750000,"w",1,"Weapon (two-handed)|Attack: stab +85, slash +70, crush +70|Bonus: strength +85|Needs 70 attack|Effect: SET (weapon+body): a quarter of your hits siphon life, healing you"],
    ["hammer",1,"t",0,"Shops: Lumbridge General Store 1"],
    ["hardleather gloves",30,"a",0,"Gloves|Attack: stab +1, slash +1, crush +1, ranged +1, magic +1|Defence: stab +1, slash +1, crush +1, ranged +1, magic +1|Bonus: strength +1"],
    ["harpoon",5,"t",0,"Shops: Port Sarim 5; Neitiznot 5; Fishing Guild 5; Mos Le'Harmless 5"],
    ["harralander",15,"m",0],
    ["helm of neitiznot",55000,"a",1,"Head|Defence: stab +31, slash +29, crush +34, ranged +30, magic +3|Bonus: strength +3, prayer +3|Quest-locked: The Fremennik Trials|Effect: the Jarl's gift: a berserker helm without the drawbacks, blessed for prayer|Shops: Neitiznot 55,000"],
    ["herblore cape",99000,"a",0,"Cape|Defence: stab +9, slash +9, crush +9, ranged +9, magic +9|Bonus: prayer +1|Needs 99 herblore"],
    ["hill giant club",45000,"w",0,"Weapon (two-handed)|Attack: stab -4, slash +50, crush +65, magic -4|Defence: ranged -1|Bonus: strength +70|Needs 40 attack|Special: Bone Crunch (50%), a skull-rattling crunch, +10% accuracy, +40% max hit|Dropped by: obor"],
    ["hitpoints cape",99000,"a",0,"Cape|Defence: stab +9, slash +9, crush +9, ranged +9, magic +9|Bonus: prayer +1|Needs 99 hitpoints"],
    ["holy elixir",100000,"m",1,"Dropped by: corporeal beast"],
    ["holy symbol",800,"a",0,"Amulet|Defence: stab +2, slash +2, crush +2, ranged +2, magic +2|Bonus: prayer +8"],
    ["hunter cape",99000,"a",0,"Cape|Defence: stab +9, slash +9, crush +9, ranged +9, magic +9|Bonus: prayer +1|Needs 99 hunter"],
    ["ice diamond",5000,"m",1],
    ["infernal cape",200000,"a",1,"Cape|Attack: stab +4, slash +4, crush +4, ranged +4, magic +4|Defence: stab +12, slash +12, crush +12, ranged +12, magic +12|Bonus: strength +6, prayer +2|Effect: the greatest cape in Gielinor, quenched in TzKal-Zuk's own fire"],
    ["irit leaf",15,"m",0],
    ["iron arrow",5,"w",0,"Ammo|Bonus: ranged strength +10|Dropped by: monkey archer, minotaur, hobgoblin"],
    ["iron axe",32,"t",0],
    ["iron bar",70,"m",0,"Dropped by: iron dragon"],
    ["iron chainbody",150,"a",0,"Body|Defence: stab +12, slash +18, crush +21, ranged +12|Needs 1 defence|Shops: East Falador 210"],
    ["iron dagger",20,"w",0,"Weapon|Attack: stab +5, slash +3, crush -4|Bonus: strength +4|Needs 1 attack"],
    ["iron defender",700,"a",1,"Shield|Attack: stab +5, slash +5, crush +5|Defence: stab +5, slash +5, crush +5|Bonus: strength +2"],
    ["iron full helm",70,"a",0,"Head|Attack: ranged -3, magic -6|Defence: stab +6, slash +7, crush +5, ranged +6, magic -1|Needs 1 defence"],
    ["iron kiteshield",120,"a",0,"Shield|Attack: ranged -3, magic -8|Defence: stab +8, slash +10, crush +9, ranged +9, magic -1|Needs 1 defence"],
    ["iron med helm",36,"a",0,"Head|Defence: stab +5, slash +6, crush +5, ranged +5, magic -1|Needs 1 defence|Shops: East Falador 84"],
    ["iron ore",60,"m",0],
    ["iron pickaxe",40,"w",0,"Weapon|Attack: stab +5, slash -2, crush +3|Defence: slash +1|Bonus: strength +7|Needs 1 attack"],
    ["iron platebody",200,"a",0,"Body|Attack: ranged -15, magic -30|Defence: stab +21, slash +20, crush +12, ranged +20, magic -6|Needs 1 defence"],
    ["iron platelegs",140,"a",0,"Legs|Attack: ranged -11, magic -21|Defence: stab +11, slash +10, crush +10, ranged +10, magic -4|Needs 1 defence"],
    ["iron scimitar",80,"w",0,"Weapon|Attack: stab +2, slash +10, crush -2|Defence: slash +1|Bonus: strength +9|Needs 1 attack|Shops: Al Kharid 112"],
    ["iron sword",60,"w",0,"Weapon|Attack: stab +6, slash +4, crush -2|Defence: slash +2, crush +1|Bonus: strength +7|Needs 1 attack"],
    ["jar of decay",2000000,"m",1,"Effect: a jar of Ungael's rot — a collector's prize|Dropped by: vorkath"],
    ["justiciar faceguard",5000000,"a",1,"Head|Defence: stab +65, slash +68, crush +71, ranged +70, magic +5|Needs 75 defence|Effect: saradomin justiciar plate, recovered from the Theatre — a wall of defence"],
    ["karil's crossbow",700000,"w",1,"Weapon (two-handed)|Attack: ranged +94|Needs 70 ranged|Effect: SET (weapon+body): ranged hits may corrode the monster's defence"],
    ["karil's leathertop",700000,"a",1,"Body|Attack: ranged +3|Defence: stab +45, slash +40, crush +45, ranged +90, magic +45|Needs 70 ranged|Effect: SET (weapon+body): ranged hits may corrode the monster's defence"],
    ["kebab",12,"f",0,"Heals 6|Shops: Pollnivneach 12"],
    ["kebbit spike",250,"m",0],
    ["knife",6,"t",0,"Shops: Lumbridge General Store 6; Crafting Guild 6; Shantay Pass 6"],
    ["knight's sword",100,"w",0,"Weapon|Attack: stab +6, slash +9, crush -2|Bonus: strength +8|Needs 5 attack"],
    ["kwuarm",15,"m",0],
    ["law rune",240,"r",0,"Shops: West Varrock 240; Magic Guild 240; Lunar Isle 240|Dropped by: dad, obor, lesser demon, paladin, thrower troll, chaos druid, hill giant"],
    ["leather",20,"m",0,"Shops: Crafting Guild 20"],
    ["leather body",30,"a",0,"Body|Attack: ranged +2, magic -2|Defence: stab +8, slash +9, crush +10, ranged +9, magic +4|Needs 1 defence"],
    ["leather boots",12,"a",0,"Boots|Defence: slash +1, crush +1"],
    ["leather gloves",12,"a",0,"Gloves|Defence: slash +1, crush +2|Dropped by: crawling hand"],
    ["limpwurt root",25,"m",0,"Shops: Edgeville 25|Dropped by: obor, hill giant"],
    ["lobster",80,"f",0,"Heals 12"],
    ["lobster pot",20,"t",0,"Shops: Port Sarim 20; Neitiznot 20; Fishing Guild 20"],
    ["logs",10,"m",0],
    ["longbow",80,"w",0,"Weapon (two-handed)|Attack: ranged +8|Needs 1 ranged"],
    ["longbow (u)",8,"m",0],
    ["lozar's map piece",1,"m",0],
    ["lyre",40,"m",1],
    ["machete",40,"w",1,"Weapon|Attack: slash +7|Bonus: strength +6|Shops: Tai Bwo Wannai 40"],
    ["magic cape",99000,"a",0,"Cape|Defence: stab +9, slash +9, crush +9, ranged +9, magic +9|Bonus: prayer +1|Needs 99 magic"],
    ["magic fang",800000,"m",1,"Dropped by: zulrah"],
    ["magic logs",640,"m",0],
    ["magic longbow",2100,"w",1,"Weapon (two-handed)|Attack: ranged +71|Needs 50 ranged"],
    ["magic longbow (u)",1050,"m",0],
    ["magic shortbow",1600,"w",1,"Weapon (two-handed)|Attack: ranged +69|Needs 50 ranged|Special: Snapshot (55%), two arrows loosed at once, -10% accuracy"],
    ["magic shortbow (u)",800,"m",0],
    ["malediction shard",60000,"m",1,"Dropped by: scorpia"],
    ["malediction ward",220000,"a",1,"Shield|Attack: magic +12|Defence: stab +20, slash +20, crush +20, magic +30|Needs 60 defence"],
    ["maple logs",64,"m",0],
    ["maple longbow",640,"w",1,"Weapon (two-handed)|Attack: ranged +29|Needs 30 ranged"],
    ["maple longbow (u)",8,"m",0],
    ["maple shortbow",400,"w",0,"Weapon (two-handed)|Attack: ranged +29|Needs 30 ranged"],
    ["maple shortbow (u)",8,"m",0],
    ["marrentill",15,"m",0],
    ["marrentill seed",4,"s",0,"Shops: Falador Park 16|Dropped by: hobgoblin"],
    ["melzar's map piece",1,"m",0],
    ["mind rune",3,"r",0,"Shops: West Varrock 3; Magic Guild 3|Dropped by: dark wizard, flesh crawler"],
    ["mining cape",99000,"a",0,"Cape|Defence: stab +9, slash +9, crush +9, ranged +9, magic +9|Bonus: prayer +1|Needs 99 mining"],
    ["mirror shield",5000,"a",1,"Shield|Defence: stab +20, slash +22, crush +20, ranged +22, magic +25|Needs 20 defence|Effect: reflects a basilisk's gaze"],
    ["mithril arrow",14,"w",0,"Ammo|Bonus: ranged strength +22"],
    ["mithril axe",192,"t",0],
    ["mithril bar",330,"m",0,"Dropped by: mithril dragon, basilisk, kalphite soldier"],
    ["mithril chainbody",900,"a",0,"Body|Defence: stab +27, slash +39, crush +45, ranged +27|Needs 20 defence"],
    ["mithril dagger",120,"w",0,"Weapon|Attack: stab +11, slash +5, crush -4|Bonus: strength +10|Needs 20 attack"],
    ["mithril defender",6000,"a",1,"Shield|Attack: stab +14, slash +14, crush +14|Defence: stab +14, slash +14, crush +14|Bonus: strength +5"],
    ["mithril full helm",420,"a",0,"Head|Attack: ranged -3, magic -6|Defence: stab +13, slash +14, crush +11, ranged +13, magic -1|Needs 20 defence"],
    ["mithril kiteshield",720,"a",0,"Shield|Attack: ranged -3, magic -8|Defence: stab +18, slash +22, crush +20, ranged +20, magic -1|Needs 20 defence"],
    ["mithril med helm",216,"a",0,"Head|Defence: stab +11, slash +12, crush +11, ranged +11, magic -1|Needs 20 defence"],
    ["mithril ore",160,"m",0],
    ["mithril pickaxe",240,"w",0,"Weapon|Attack: stab +12, slash -2, crush +10|Defence: slash +1|Bonus: strength +13|Needs 20 attack"],
    ["mithril platebody",1200,"a",0,"Body|Attack: ranged -15, magic -30|Defence: stab +46, slash +44, crush +38, ranged +44, magic -6|Needs 20 defence"],
    ["mithril platelegs",840,"a",0,"Legs|Attack: ranged -11, magic -21|Defence: stab +24, slash +22, crush +20, ranged +22, magic -4|Needs 20 defence"],
    ["mithril scimitar",480,"w",0,"Weapon|Attack: stab +5, slash +21, crush -2|Defence: slash +1|Bonus: strength +20|Needs 20 attack|Shops: Al Kharid 1,300"],
    ["mithril sword",360,"w",0,"Weapon|Attack: stab +16, slash +11, crush -2|Defence: slash +2, crush +1|Bonus: strength +17|Needs 20 attack|Dropped by: moss giant"],
    ["mole claw",3500,"m",0,"Dropped by: giant mole"],
    ["mole skin",1500,"m",0,"Dropped by: giant mole"],
    ["monkey bones",40,"m",1,"Dropped by: monkey, monkey archer"],
    ["monkey greegree",30000,"a",1,"Amulet|Effect: carved monkey bone and old magic — wear it and monkeys see a monkey"],
    ["mystic boots",10000,"a",1,"Boots|Attack: magic +3|Defence: magic +3|Needs 40 magic, 20 defence"],
    ["mystic gloves",10000,"a",1,"Gloves|Attack: magic +3|Defence: magic +3|Needs 40 magic, 20 defence"],
    ["mystic hat",15000,"a",1,"Head|Attack: magic +4|Defence: magic +4|Needs 40 magic, 20 defence|Shops: Magic Guild 15,000"],
    ["mystic robe bottom",80000,"a",1,"Legs|Attack: magic +15|Defence: magic +15|Needs 40 magic, 20 defence"],
    ["mystic robe top",120000,"a",1,"Body|Attack: magic +20|Defence: magic +20|Needs 40 magic, 20 defence"],
    ["nature rune",180,"r",0,"Shops: West Varrock 180; Magic Guild 180|Dropped by: dagannoth prime, troll general, moss giant"],
    ["needle",1,"t",0,"Shops: Lumbridge General Store 1; Crafting Guild 1"],
    ["nexling",800000,"m",1,"Effect: a tiny shadow that followed you out of Nex's prison|Dropped by: nex"],
    ["nightmare staff",350000,"w",1,"Weapon|Attack: crush +25, magic +16|Defence: magic +5|Bonus: strength +30, magic damage +15|Needs 65 magic, 50 hitpoints|Effect: dreams given heft: +15% magic damage raises your spell cap|Dropped by: the nightmare"],
    ["oak logs",30,"m",0],
    ["oak longbow",160,"w",0,"Weapon (two-handed)|Attack: ranged +14|Needs 5 ranged"],
    ["oak longbow (u)",8,"m",0],
    ["oak plank",120,"m",0],
    ["oak shortbow",40,"w",0,"Weapon (two-handed)|Attack: ranged +14|Needs 5 ranged"],
    ["oak shortbow (u)",8,"m",0],
    ["obsidian cape",25000,"a",1,"Cape|Defence: stab +9, slash +9, crush +9, ranged +9, magic +9"],
    ["occult necklace",800000,"a",1,"Amulet|Attack: magic +12|Bonus: magic damage +10|Needs 70 magic|Effect: +10% magic damage — the mage's neck|Dropped by: thermonuclear smoke devil"],
    ["odium shard",60000,"m",1,"Dropped by: scorpia"],
    ["odium ward",220000,"a",1,"Shield|Attack: ranged +12|Defence: stab +20, slash +20, crush +20, ranged +30|Needs 60 defence"],
    ["oil can",1,"m",0],
    ["onion",3,"f",0,"Heals 1"],
    ["onion seed",4,"s",0,"Shops: Falador Park 6"],
    ["pegasian boots",800000,"a",1,"Boots|Attack: ranged +12|Defence: stab +5, slash +5, ranged +12|Needs 75 ranged, 75 defence"],
    ["pegasian crystal",300000,"m",1,"Dropped by: cerberus"],
    ["pharaoh's sceptre",250000,"w",1,"Weapon|Attack: magic +5|Defence: magic +3|Effect: the golden prize of Pyramid Plunder — proof you robbed the dead blind"],
    ["plank",30,"m",0],
    ["pot",1,"m",0,"Shops: Lumbridge General Store 1"],
    ["pot of flour",10,"m",0],
    ["potato",3,"f",0,"Heals 2"],
    ["potato seed",4,"s",0,"Shops: Falador Park 4|Dropped by: goblin"],
    ["prayer cape",99000,"a",0,"Cape|Defence: stab +9, slash +9, crush +9, ranged +9, magic +9|Bonus: prayer +1|Needs 99 prayer"],
    ["prayer potion",150,"f",0],
    ["pressure gauge",1,"m",0],
    ["primordial boots",900000,"a",1,"Boots|Defence: stab +12, slash +12, crush +12|Bonus: strength +5|Needs 75 defence"],
    ["primordial crystal",300000,"m",1,"Dropped by: cerberus"],
    ["purple cape",20,"a",0,"Cape|Defence: slash +1, crush +1, ranged +2"],
    ["ranarr seed",40,"s",0,"Dropped by: king black dragon, chaos druid, moss giant, aberrant spectre"],
    ["ranarr weed",15,"m",0],
    ["ranged cape",99000,"a",0,"Cape|Defence: stab +9, slash +9, crush +9, ranged +9, magic +9|Bonus: prayer +1|Needs 99 ranged"],
    ["raw anchovies",3,"m",0],
    ["raw beef",4,"m",0,"Dropped by: cow, giant rat"],
    ["raw bird meat",4,"m",0],
    ["raw chicken",4,"m",0,"Dropped by: chicken"],
    ["raw herring",6,"m",0],
    ["raw lobster",40,"m",0],
    ["raw pike",12,"m",0],
    ["raw rat meat",1,"m",0],
    ["raw salmon",15,"m",0],
    ["raw sardine",4,"m",0],
    ["raw shark",300,"m",1,"Dropped by: kraken, zulrah"],
    ["raw shrimp",2,"m",0],
    ["raw swordfish",50,"m",0,"Dropped by: dagannoth supreme"],
    ["raw trout",10,"m",0],
    ["raw tuna",30,"m",0,"Dropped by: rock crab"],
    ["red bead",2,"m",0,"Dropped by: imp"],
    ["red cape",20,"a",0,"Cape|Defence: slash +1, crush +1, ranged +2"],
    ["red chinchompa",1500,"m",0],
    ["red d'hide body",15000,"a",1,"Body|Attack: ranged +20, magic -15|Defence: stab +24, slash +33, crush +30, ranged +41, magic +26|Needs 60 ranged, 40 defence"],
    ["red d'hide chaps",7000,"a",1,"Legs|Attack: ranged +10, magic -8|Defence: stab +12, slash +15, crush +14, ranged +20, magic +12|Needs 60 ranged"],
    ["red d'hide vambraces",3500,"a",1,"Gloves|Attack: ranged +9, magic -6|Defence: stab +3, slash +3, crush +3|Needs 60 ranged"],
    ["red dragon leather",200,"m",1],
    ["red dragonhide",160,"m",1,"Dropped by: red dragon"],
    ["redberry pie",12,"f",0,"Heals 5|Shops: Lumbridge General Store 12"],
    ["ring of charos",1200,"a",1,"Ring|Defence: magic +2|Effect: Fenkenstrain's payment — a charming little thing"],
    ["ring of forging",2100,"a",0,"Ring|Effect: iron bars never fail to smelt while worn"],
    ["ring of life",1200,"a",0,"Ring|Effect: at a tenth of your health it crumbles and teleports you to Lumbridge, alive"],
    ["ring of recoil",900,"a",0,"Ring|Effect: when a monster hits you, it takes 1 damage back (can't land the killing blow)"],
    ["ring of the gods",500000,"a",1,"Ring|Defence: stab +2, slash +2, crush +2|Bonus: prayer +4|Dropped by: vet'ion"],
    ["ring of wealth",3600,"a",0,"Ring|Effect: +25% coins from monster drops"],
    ["rock hammer",500,"t",1,"Effect: shatters dying gargoyles before their stone reforms"],
    ["rotten food",1,"m",0],
    ["rubber tube",1,"m",0],
    ["ruby",1000,"m",0],
    ["ruby amulet",2000,"a",0,"Amulet|Attack: stab +4, slash +4, crush +4|Bonus: strength +2"],
    ["ruby ring",2025,"a",0,"Ring"],
    ["rune arrow",20,"w",0,"Ammo|Bonus: ranged strength +49"],
    ["rune axe",960,"t",0],
    ["rune bar",12000,"m",0,"Dropped by: rune dragon"],
    ["rune chainbody",4500,"a",0,"Body|Defence: stab +37, slash +53, crush +61, ranged +37|Needs 40 defence"],
    ["rune crossbow",16200,"w",1,"Weapon|Attack: ranged +90|Needs 61 ranged"],
    ["rune dagger",600,"w",0,"Weapon|Attack: stab +25, slash +12, crush -4|Bonus: strength +24|Needs 40 attack"],
    ["rune defender",35000,"a",1,"Shield|Attack: stab +20, slash +20, crush +20|Defence: stab +20, slash +20, crush +20|Bonus: strength +6|Effect: an off-hand blade — attack bonuses in the shield slot; guild cyclopes award each tier in order"],
    ["rune essence",4,"m",0],
    ["rune full helm",2100,"a",0,"Head|Attack: ranged -3, magic -6|Defence: stab +30, slash +32, crush +27, ranged +30, magic -1|Needs 40 defence|Dropped by: gargoyle, lesser demon"],
    ["rune kiteshield",3600,"a",0,"Shield|Attack: ranged -3, magic -8|Defence: stab +44, slash +48, crush +46, ranged +46, magic -1|Needs 40 defence|Dropped by: greater demon"],
    ["rune med helm",1080,"a",0,"Head|Defence: stab +15, slash +16, crush +15, ranged +15, magic -1|Needs 40 defence"],
    ["rune pickaxe",1200,"w",0,"Weapon|Attack: stab +26, slash -2, crush +24|Defence: slash +1|Bonus: strength +29|Needs 40 attack"],
    ["rune platebody",6000,"a",0,"Body|Attack: ranged -15, magic -30|Defence: stab +82, slash +80, crush +72, ranged +80, magic -6|Needs 40 defence|Quest-locked: Dragon Slayer|Shops: Oziach's Hut 65,000|Dropped by: king black dragon"],
    ["rune platelegs",4200,"a",0,"Legs|Attack: ranged -11, magic -21|Defence: stab +51, slash +49, crush +47, ranged +49, magic -4|Needs 40 defence"],
    ["rune scimitar",2400,"w",0,"Weapon|Attack: stab +7, slash +45, crush -2|Defence: slash +1|Bonus: strength +44|Needs 40 attack|Dropped by: fire giant"],
    ["rune sword",1800,"w",0,"Weapon|Attack: stab +38, slash +26, crush -2|Defence: slash +2, crush +1|Bonus: strength +39|Needs 40 attack"],
    ["runecrafting cape",99000,"a",0,"Cape|Defence: stab +9, slash +9, crush +9, ranged +9, magic +9|Bonus: prayer +1|Needs 99 runecrafting"],
    ["runite bolts",300,"w",1,"Ammo|Bonus: ranged strength +115|Needs 61 ranged"],
    ["sapphire",250,"m",0],
    ["sapphire amulet",900,"a",0,"Amulet|Attack: magic +2|Defence: magic +2"],
    ["sapphire ring",900,"a",0,"Ring"],
    ["saradomin godsword",3000000,"w",1,"Weapon (two-handed)|Attack: slash +95, crush +80|Bonus: strength +110|Needs 75 attack|Special: Healing Blade (50%), restores your health and prayer as it strikes"],
    ["saradomin hilt",500000,"m",1,"Dropped by: commander zilyana"],
    ["saradomin sword",1200000,"w",1,"Weapon (two-handed)|Attack: slash +82, crush +60|Bonus: strength +82, prayer +1|Needs 70 attack|Dropped by: commander zilyana"],
    ["scythe of vitur",15000000,"w",1,"Weapon (two-handed)|Attack: stab +30, slash +110, crush +70|Bonus: strength +105|Needs 80 attack, 80 strength|Effect: a vampyre matriarch's scythe — it reaps in a wide arc, the deadliest slash ever forged"],
    ["seal of passage",2000,"m",1,"Effect: the Oneiromancer's mark — proof the dream did not keep you"],
    ["seers ring",38000,"a",1,"Ring|Attack: magic +6|Defence: magic +6|Dropped by: dagannoth prime"],
    ["serpentine helm",1800000,"a",1,"Head|Defence: stab +30, slash +32, crush +34, ranged +30, magic +10|Bonus: strength +3|Needs 75 defence|Effect: venom cannot touch you while it watches from your brow"],
    ["serpentine visage",800000,"m",1,"Dropped by: zulrah"],
    ["shadow diamond",5000,"m",1],
    ["shark",450,"f",1,"Heals 20"],
    ["shears",1,"t",0,"Shops: Lumbridge General Store 1"],
    ["shortbow",20,"w",0,"Weapon (two-handed)|Attack: ranged +8|Needs 1 ranged"],
    ["shortbow (u)",8,"m",0],
    ["silk",60,"m",0],
    ["silver bar",90,"m",0],
    ["silver ore",80,"m",0],
    ["slayer cape",99000,"a",0,"Cape|Defence: stab +9, slash +9, crush +9, ranged +9, magic +9|Bonus: prayer +1|Needs 99 slayer"],
    ["slayer helmet",50000,"a",1,"Head|Defence: stab +30, slash +32, crush +27, ranged +30, magic -1|Needs 10 defence|Effect: +15% accuracy and damage against your slayer task; blocks banshee screams and spectre stench"],
    ["small fishing net",5,"t",0,"Shops: Port Sarim 5; Fishing Guild 5"],
    ["smithing cape",99000,"a",0,"Cape|Defence: stab +9, slash +9, crush +9, ranged +9, magic +9|Bonus: prayer +1|Needs 99 smithing"],
    ["smoke battlestaff",300000,"w",1,"Weapon|Attack: magic +15|Defence: magic +3|Bonus: magic damage +5|Needs 60 magic|Dropped by: thermonuclear smoke devil"],
    ["smoke diamond",5000,"m",1],
    ["snakeskin body",1250,"a",1,"Body|Attack: ranged +12, magic -5|Defence: stab +25, slash +28, crush +32, ranged +35, magic +15|Needs 30 ranged, 30 defence"],
    ["snape grass",30,"m",0,"Shops: Edgeville 30"],
    ["spade",3,"t",0,"Effect: digs into burial mounds and suspicious molehills|Shops: Lumbridge General Store 3"],
    ["spirit shield",150000,"a",1,"Shield|Defence: stab +30, slash +30, crush +30, ranged +30, magic +30|Needs 65 defence|Dropped by: corporeal beast"],
    ["staff of air",1500,"w",0,"Weapon|Attack: slash -1, crush +7, magic +10|Defence: stab +2, slash +3, crush +1, magic +10|Bonus: strength +3|Needs 1 attack"],
    ["staff of earth",1500,"w",0,"Weapon|Attack: stab +1, slash -1, crush +9, magic +10|Defence: stab +2, slash +3, crush +1, magic +10|Bonus: strength +5|Needs 1 attack"],
    ["staff of fire",1500,"w",0,"Weapon|Attack: stab +3, slash -1, crush +9, magic +10|Defence: stab +2, slash +3, crush +1, magic +10|Bonus: strength +6|Needs 1 attack"],
    ["staff of water",1500,"w",0,"Weapon|Attack: slash -1, crush +7, magic +10|Defence: stab +2, slash +3, crush +1, magic +10|Bonus: strength +3|Needs 1 attack"],
    ["stake",1,"m",0],
    ["steel arrow",8,"w",0,"Ammo|Bonus: ranged strength +16|Dropped by: dagannoth, deadly red spider"],
    ["steel axe",64,"t",0],
    ["steel bar",130,"m",0,"Dropped by: steel dragon"],
    ["steel chainbody",300,"a",0,"Body|Defence: stab +17, slash +25, crush +29, ranged +17|Needs 5 defence|Shops: East Falador 750"],
    ["steel dagger",40,"w",0,"Weapon|Attack: stab +8, slash +4, crush -4|Bonus: strength +7|Needs 5 attack"],
    ["steel defender",1500,"a",1,"Shield|Attack: stab +8, slash +8, crush +8|Defence: stab +8, slash +8, crush +8|Bonus: strength +3"],
    ["steel full helm",140,"a",0,"Head|Attack: ranged -3, magic -6|Defence: stab +9, slash +10, crush +7, ranged +9, magic -1|Needs 5 defence"],
    ["steel kiteshield",240,"a",0,"Shield|Attack: ranged -3, magic -8|Defence: stab +13, slash +15, crush +14, ranged +14, magic -1|Needs 5 defence"],
    ["steel med helm",72,"a",0,"Head|Defence: stab +7, slash +8, crush +7, ranged +7, magic -1|Needs 5 defence|Shops: East Falador 300"],
    ["steel pickaxe",80,"w",0,"Weapon|Attack: stab +8, slash -2, crush +6|Defence: slash +1|Bonus: strength +9|Needs 5 attack"],
    ["steel platebody",400,"a",0,"Body|Attack: ranged -15, magic -30|Defence: stab +32, slash +31, crush +24, ranged +31, magic -6|Needs 5 defence"],
    ["steel platelegs",280,"a",0,"Legs|Attack: ranged -11, magic -21|Defence: stab +17, slash +16, crush +15, ranged +16, magic -4|Needs 5 defence|Dropped by: hill giant"],
    ["steel scimitar",160,"w",0,"Weapon|Attack: stab +3, slash +15, crush -2|Defence: slash +1|Bonus: strength +14|Needs 5 attack|Shops: Al Kharid 400"],
    ["steel sword",120,"w",0,"Weapon|Attack: stab +11, slash +8, crush -2|Defence: slash +2, crush +1|Bonus: strength +12|Needs 5 attack"],
    ["strength cape",99000,"a",0,"Cape|Defence: stab +9, slash +9, crush +9, ranged +9, magic +9|Bonus: prayer +1|Needs 99 strength"],
    ["strength potion",60,"f",0],
    ["super attack",180,"f",0],
    ["super defence",260,"f",0],
    ["super strength",220,"f",0],
    ["superior dragon bones",200,"m",1,"Dropped by: vorkath"],
    ["sweetcorn",10,"f",0,"Heals 3"],
    ["sweetcorn seed",4,"s",0,"Shops: Falador Park 25"],
    ["swordfish",100,"f",0,"Heals 14"],
    ["tanzanite fang",800000,"m",1,"Dropped by: zulrah"],
    ["tarromin",15,"m",0],
    ["tarromin seed",4,"s",0,"Shops: Falador Park 24|Dropped by: guard"],
    ["team cape",50,"a",0,"Cape"],
    ["thieving cape",99000,"a",0,"Cape|Defence: stab +9, slash +9, crush +9, ranged +9, magic +9|Bonus: prayer +1|Needs 99 thieving"],
    ["thread",1,"m",0,"Shops: Lumbridge General Store 5; Crafting Guild 5"],
    ["tin ore",20,"m",0],
    ["tinderbox",1,"t",0,"Shops: Lumbridge General Store 1"],
    ["tokkul",1,"m",0],
    ["toktz-ket-xil",35000,"a",1,"Shield|Defence: stab +40, slash +42, crush +38, ranged +42|Bonus: strength +5|Needs 60 defence"],
    ["toktz-xil-ak",40000,"w",1,"Weapon|Attack: stab +47, slash +40|Bonus: strength +49|Needs 60 attack"],
    ["torag's hammers",700000,"w",1,"Weapon (two-handed)|Attack: crush +90|Bonus: strength +90|Needs 70 attack|Effect: SET (weapon+body): hits may leave the monster reeling, losing its turn"],
    ["torag's platebody",700000,"a",1,"Body|Defence: stab +92, slash +90, crush +88, ranged +92, magic -4|Needs 70 defence|Effect: SET (weapon+body): hits may leave the monster reeling, losing its turn"],
    ["torva full helm",6000000,"a",1,"Head|Defence: stab +59, slash +61, crush +58, ranged +60, magic -3|Bonus: strength +4|Needs 80 defence|Dropped by: nex"],
    ["torva platebody",12000000,"a",1,"Body|Defence: stab +111, slash +106, crush +118, ranged +113, magic -14|Bonus: strength +6|Needs 80 defence|Effect: ancient Zarosian plate torn from Nex — the finest melee body in Gielinor|Dropped by: nex"],
    ["torva platelegs",10000000,"a",1,"Legs|Defence: stab +87, slash +84, crush +92, ranged +89, magic -11|Bonus: strength +4|Needs 80 defence|Dropped by: nex"],
    ["toxic blowpipe",2500000,"w",1,"Weapon|Attack: ranged +60|Bonus: ranged strength +40|Needs 75 ranged|Effect: chews its own scales for darts — ranged with no ammo needed"],
    ["treasonous ring",400000,"a",1,"Ring|Attack: stab +4|Defence: stab +8|Dropped by: venenatis"],
    ["trident of the seas",1200000,"w",1,"Weapon|Attack: magic +25|Defence: magic +3|Needs 75 magic|Effect: a powered staff — casts its own magic, no runes needed (max 22, raised by magic-damage gear)|Dropped by: kraken"],
    ["trident of the swamp",3000000,"w",1,"Weapon|Attack: magic +28|Defence: magic +3|Needs 78 magic|Effect: the sea trident, envenomed — runeless magic, max 25"],
    ["tuna",60,"f",0,"Heals 10"],
    ["tyrannical ring",400000,"a",1,"Ring|Attack: crush +4|Defence: crush +8|Dropped by: callisto"],
    ["uncut diamond",1200,"m",0,"Dropped by: corporeal beast, the nightmare, kalphite queen"],
    ["uncut emerald",200,"m",0],
    ["uncut ruby",600,"m",0,"Dropped by: chaos elemental, zalcano"],
    ["uncut sapphire",100,"m",0,"Dropped by: basilisk"],
    ["unicorn horn dust",20,"m",0,"Shops: Edgeville 20"],
    ["verac's brassard",750000,"a",1,"Body|Defence: stab +85, slash +83, crush +84, ranged +85|Bonus: prayer +3|Needs 70 defence|Effect: SET (weapon+body): a quarter of your misses strike true anyway"],
    ["verac's flail",750000,"w",1,"Weapon (two-handed)|Attack: stab +70, crush +88|Bonus: strength +84, prayer +3|Needs 70 attack|Effect: SET (weapon+body): a quarter of your misses strike true anyway"],
    ["vial of water",2,"m",0,"Shops: Edgeville 2"],
    ["vorkath's head",1000000,"m",1,"Effect: the trophy skull of the undead dragon — proof you outlasted the spawn|Dropped by: vorkath"],
    ["warrior ring",30000,"a",1,"Ring|Attack: slash +4|Defence: slash +4|Dropped by: dagannoth rex"],
    ["water rune",4,"r",0,"Shops: West Varrock 4; Magic Guild 4; Lunar Isle 8"],
    ["watermelon",30,"f",0,"Heals 5"],
    ["watermelon seed",4,"s",0,"Dropped by: ice giant"],
    ["waterskin",10,"m",0,"Shops: Shantay Pass 10; Pollnivneach 12|Dropped by: kalphite queen, desert bandit, kalphite worker"],
    ["white bead",2,"m",0,"Dropped by: imp"],
    ["white berries",40,"m",0,"Shops: Edgeville 40"],
    ["willow logs",40,"m",0],
    ["willow longbow",320,"w",1,"Weapon (two-handed)|Attack: ranged +20|Needs 20 ranged"],
    ["willow longbow (u)",8,"m",0],
    ["willow shortbow",70,"w",0,"Weapon (two-handed)|Attack: ranged +20|Needs 20 ranged"],
    ["willow shortbow (u)",8,"m",0],
    ["wizard hat",20,"a",0,"Head|Attack: magic +2|Defence: magic +2"],
    ["wizard robe",20,"a",0,"Body|Attack: magic +3|Defence: magic +3"],
    ["woodcutting cape",99000,"a",0,"Cape|Defence: stab +9, slash +9, crush +9, ranged +9, magic +9|Bonus: prayer +1|Needs 99 woodcutting"],
    ["wool",8,"m",0],
    ["wormbrain's map piece",1,"m",0],
    ["yak-hide",60,"m",1,"Dropped by: yak"],
    ["yellow bead",2,"m",0,"Dropped by: imp"],
    ["yellow cape",20,"a",0,"Cape|Defence: slash +1, crush +1, ranged +2"],
    ["yew logs",160,"m",0],
    ["yew longbow",960,"w",1,"Weapon (two-handed)|Attack: ranged +55|Needs 40 ranged"],
    ["yew longbow (u)",480,"m",0],
    ["yew shortbow",800,"w",1,"Weapon (two-handed)|Attack: ranged +47|Needs 40 ranged"],
    ["yew shortbow (u)",400,"m",0],
    ["zamorak godsword",3000000,"w",1,"Weapon (two-handed)|Attack: slash +95, crush +80|Bonus: strength +110|Needs 75 attack|Special: Ice Cleave (50%), freezes the enemy solid — it loses its next turn"],
    ["zamorak hilt",500000,"m",1,"Dropped by: k'ril tsutsaroth"],
    ["zamorakian spear",2000000,"w",1,"Weapon (two-handed)|Attack: stab +85, slash +65, crush +65|Bonus: strength +75, prayer +2|Needs 70 attack|Dropped by: k'ril tsutsaroth"],
    ["zaryte crossbow",8000000,"w",1,"Weapon (two-handed)|Attack: ranged +95|Bonus: ranged strength +65|Needs 80 ranged|Effect: Nex's own crossbow — needs no ammo, its bolts are drawn from shadow|Dropped by: nex"]
  ];
  // [name, combat level, slayer masters (t, v, d) and boss (b), members only, details]
  const MONSTERS = [
    ["chicken",1,"t",0,"Hitpoints 3, max hit 0, attacks with stab|Weak to stab|Found at: Lumbridge Farm|Drops: bones (always), feather 5-15 (always), raw chicken (always)"],
    ["cow",2,"tv",0,"Hitpoints 8, max hit 1, attacks with crush|Weak to stab|Found at: Lumbridge Cow Field|Drops: bones (always), cowhide (always), raw beef (always)"],
    ["giant spider",2,"tv",0,"Hitpoints 5, max hit 1, attacks with stab|Weak to stab|Found at: Edgeville Dungeon, Varrock Sewers, The Underground Pass|Drops: bones (always), coins 1-15 (common)"],
    ["goblin",2,"tv",0,"Hitpoints 5, max hit 1, attacks with crush|Weak to stab|Found at: Lumbridge Forest|Drops: bones (always), coins 1-12 (common), potato seed 1-2 (uncommon), cabbage seed 1-2 (rare)"],
    ["imp",2,"t",0,"Hitpoints 8, max hit 0, attacks with stab|Weak to stab|Found at: Wizard's Tower|Drops: coins 1-8 (uncommon), red bead (uncommon), yellow bead (uncommon), black bead (uncommon), white bead (uncommon), bones (very rare)"],
    ["giant rat",3,"tv",0,"Hitpoints 3, max hit 1, attacks with stab|Weak to stab|Found at: Varrock Sewers, Melzar's Maze|Drops: bones (always), raw beef (common)"],
    ["zombie rat",3,"",0,"Hitpoints 5, max hit 1, attacks with stab|Weak to stab|Found at: Stronghold of Security|Drops: bones (always)"],
    ["dark wizard",7,"",0,"Hitpoints 12, max hit 6, attacks with magic|Weak to stab|Found at: Edge of the Wilderness, Chaos Temple, The Underground Pass|Drops: bones (always), mind rune 1-5 (common), chaos rune 1-2 (uncommon)"],
    ["dwarf",7,"",0,"Hitpoints 10, max hit 2, attacks with crush|Weak to stab|Found at: Dwarven Mine|Drops: bones (always), coins 3-25 (common)"],
    ["barbarian",8,"v",0,"Hitpoints 14, max hit 2, attacks with stab|Weak to crush|Found at: Barbarian Village|Drops: bones (always), coins 5-30 (common), bronze sword (rare), guam seed 1-2 (rare)"],
    ["crawling hand",8,"",1,"Hitpoints 16, max hit 2, attacks with crush|Weak to crush|Needs slayer 5|Found at: Slayer Tower — Ground Floor|Drops: coins 2-30 (common), leather gloves (uncommon)"],
    ["dark warrior",8,"",0,"Hitpoints 17, max hit 2, attacks with slash|Weak to magic|Found at: Edge of the Wilderness, Deep Wilderness, Western Wastes|Drops: bones (always), coins 15-60 (common)"],
    ["guard",10,"v",0,"Hitpoints 16, max hit 2, attacks with stab|Weak to magic|Found at: Varrock Palace|Drops: bones (always), coins 10-40 (common), tarromin seed 1-2 (rare)"],
    ["minotaur",12,"v",0,"Hitpoints 10, max hit 2, attacks with crush|Weak to stab|Found at: Stronghold of Security|Drops: bones (always), coins 5-30 (common), iron arrow 5-15 (uncommon)"],
    ["chaos druid",13,"",1,"Hitpoints 20, max hit 2, attacks with crush|Weak to stab|Found at: Taverley Dungeon|Drops: bones (always), coins 1-28 (common), grimy guam 1-2 (uncommon), grimy marrentill 1-2 (uncommon), grimy tarromin (uncommon), law rune 1-3 (rare), ranarr seed 1-2 (rare), grimy ranarr (rare)"],
    ["rock crab",13,"",1,"Hitpoints 50, max hit 1, attacks with crush|Weak to crush|Found at: Rock Crab Coast, Waterbirth Island|Drops: coins 1-12 (uncommon), raw tuna (rare)"],
    ["skeleton",13,"tv",0,"Hitpoints 18, max hit 2, attacks with melee/crush|Weak to crush|Found at: Draynor Manor, Edge of the Wilderness, Crandor, Melzar's Maze, The Underground Pass|Drops: bones (always), coins 5-25 (common)"],
    ["zombie",13,"tv",0,"Hitpoints 22, max hit 2, attacks with slash|Weak to stab|Found at: Draynor Manor, Varrock Sewers, Melzar's Maze|Drops: bones (always), coins 5-30 (common)"],
    ["scorpion",14,"tv",0,"Hitpoints 17, max hit 2, attacks with stab|Weak to magic|Found at: Al Kharid, Dwarven Mine, Brimhaven, Kharidian Dunes|Drops: bones (very rare)"],
    ["yak",22,"",1,"Hitpoints 50, max hit 2, attacks with crush|Weak to stab|Found at: Neitiznot|Drops: yak-hide (always), bones (always)"],
    ["banshee",23,"",1,"Hitpoints 22, max hit 3, attacks with magic|Weak to crush|Needs slayer 15|Found at: Slayer Tower — Ground Floor|Drops: coins 10-60 (common), grimy guam 1-2 (uncommon), grimy marrentill (rare)"],
    ["experiment",25,"",1,"Hitpoints 100, max hit 3, attacks with crush|Weak to crush|Found at: Fenkenstrain's Castle|Drops: big bones (always), coins 1-20 (uncommon)"],
    ["white wolf",25,"",1,"Hitpoints 34, max hit 3, attacks with stab|Weak to stab|Found at: White Wolf Mountain|Drops: bones (always), coins 1-20 (common)"],
    ["flesh crawler",28,"v",0,"Hitpoints 25, max hit 1, attacks with slash|Weak to stab|Found at: Stronghold of Security|Drops: bones (always), coins 10-45 (common), mind rune 2-6 (uncommon)"],
    ["hill giant",28,"vd",0,"Hitpoints 35, max hit 4, attacks with crush|Weak to stab|Found at: Edgeville Dungeon, Deep Wilderness, Taverley Dungeon|Drops: big bones (always), coins 20-80 (common), limpwurt root (rare), law rune 1-3 (rare), guam seed 1-2 (rare), grimy ranarr (rare), steel platelegs (rare), giant key (rare)"],
    ["hobgoblin",28,"v",0,"Hitpoints 29, max hit 3, attacks with crush|Weak to stab|Found at: Edgeville Dungeon, Deep Wilderness|Drops: bones (always), coins 10-50 (common), iron arrow 5-10 (uncommon), marrentill seed 1-2 (rare)"],
    ["kalphite worker",28,"",1,"Hitpoints 32, max hit 4, attacks with crush|Weak to crush|Found at: Kalphite Hive|Drops: coins 10-80 (common), waterskin (rare)"],
    ["monkey",32,"",1,"Hitpoints 40, max hit 4, attacks with crush|Weak to slash|Found at: Ape Atoll Beach|Drops: monkey bones (always), coins 20-120 (common), banana 1-3 (common)"],
    ["tribesman",32,"",1,"Hitpoints 32, max hit 4, attacks with stab|Weak to slash|Found at: Tai Bwo Wannai|Drops: bones (always), coins 5-60 (common), grimy harralander (uncommon)"],
    ["black knight",33,"",0,"Hitpoints 42, max hit 5, attacks with slash|Weak to crush|Found at: Black Knights' Fortress|Drops: bones (always), coins 5-60 (common), black dagger (rare), black kiteshield (very rare)"],
    ["deadly red spider",34,"",1,"Hitpoints 35, max hit 3, attacks with stab|Weak to crush|Found at: Taverley Dungeon, Karamja Volcano|Drops: bones (always), coins 5-40 (common), steel arrow 5-15 (uncommon), grimy harralander 1-2 (uncommon)"],
    ["desert bandit",41,"",1,"Hitpoints 40, max hit 6, attacks with slash|Weak to crush|Found at: Kharidian Dunes|Drops: coins 20-180 (common), waterskin 1-2 (uncommon)"],
    ["moss giant",42,"",1,"Hitpoints 60, max hit 6, attacks with crush|Weak to stab|Found at: Deep Dungeon, Brimhaven Dungeon|Drops: big bones (always), coins 20-120 (common), nature rune 2-6 (uncommon), grimy harralander (rare), grimy ranarr (rare), mithril sword (rare), ranarr seed 1-2 (rare)"],
    ["paladin",49,"",1,"Hitpoints 55, max hit 6, attacks with slash|Weak to stab|Found at: Ardougne|Drops: bones (always), coins 80-220 (always), law rune 1-4 (uncommon)"],
    ["ice giant",53,"d",1,"Hitpoints 70, max hit 7, attacks with slash|Weak to stab|Found at: Deep Dungeon, Icy Cavern|Drops: big bones (always), coins 30-150 (common), adamant arrow 5-15 (uncommon), watermelon seed 1-2 (rare)"],
    ["jogre",53,"",1,"Hitpoints 60, max hit 7, attacks with crush|Weak to stab|Found at: Brimhaven|Drops: bones (always), coins 10-60 (common), big bones (uncommon)"],
    ["cyclops",56,"",1,"Hitpoints 60, max hit 7, attacks with crush|Weak to stab|Found at: Warriors' Guild|Drops: big bones (always), coins 20-120 (common)"],
    ["pirate",57,"",1,"Hitpoints 60, max hit 7, attacks with slash|Weak to stab|Found at: Mos Le'Harmless|Drops: bones (always), coins 20-200 (common), bottle of rum (uncommon)"],
    ["basilisk",61,"d",1,"Hitpoints 75, max hit 9, attacks with slash|Weak to crush|Needs slayer 40|Found at: Slayer Tower — First Floor|Drops: coins 40-200 (common), mithril bar (rare), uncut sapphire (rare), grimy ranarr (rare)"],
    ["mountain troll",69,"",1,"Hitpoints 60, max hit 8, attacks with crush|Weak to slash|Found at: Death Plateau|Drops: big bones (always), coins 20-150 (common), earth rune 5-20 (uncommon), grimy ranarr (rare)"],
    ["bloodveld",76,"d",1,"Hitpoints 70, max hit 10, attacks with crush|Weak to slash|Found at: Zamorak's Fortress, Slayer Tower — First Floor|Drops: big bones (always), coins 60-350 (common)"],
    ["thrower troll",76,"",1,"Hitpoints 64, max hit 9, attacks with ranged|Weak to slash|Found at: Death Plateau|Drops: big bones (always), coins 30-180 (common), law rune 1-4 (uncommon)"],
    ["ghast",79,"",1,"Hitpoints 45, max hit 8, attacks with crush|Weak to crush|Found at: Mort Myre Swamp|Drops: coins 10-60 (common)"],
    ["green dragon",79,"d",0,"Hitpoints 75, max hit 8, attacks with slash/dragonfire|Weak to ranged|Found at: Deep Wilderness, Crandor, Western Wastes|Drops: dragon bones (always), green dragonhide (always), coins 30-120 (common)"],
    ["cave horror",80,"d",1,"Hitpoints 55, max hit 8, attacks with crush|Weak to crush|Needs slayer 58|Found at: Mos Le'Harmless Caves|Drops: big bones (always), coins 40-250 (common), grimy harralander 1-2 (uncommon), grimy ranarr (rare), black mask (very rare)"],
    ["lesser demon",82,"",1,"Hitpoints 79, max hit 8, attacks with slash|Weak to magic|Found at: Deep Dungeon|Drops: ashes (always), coins 30-180 (common), law rune 2-8 (uncommon), rune full helm (very rare)"],
    ["elvarg",83,"b",0,"Hitpoints 120, max hit 10, attacks with slash/dragonfire|Weak to stab|Found at: Elvarg's Lair|Drops: dragon bones (always), green dragonhide 2-3 (always), coins 1000-3000 (always), dragon med helm (rare)"],
    ["kalphite soldier",85,"",1,"Hitpoints 90, max hit 12, attacks with crush|Weak to crush|Found at: Kalphite Hive|Drops: coins 80-400 (common), mithril bar (rare)"],
    ["fire giant",86,"d",1,"Hitpoints 111, max hit 10, attacks with slash|Weak to slash|Found at: Chambers of Baxtorian|Drops: big bones (always), coins 30-300 (common), fire rune 10-30 (common), blood rune 2-5 (rare), grimy ranarr (rare), rune scimitar (very rare)"],
    ["monkey archer",86,"",1,"Hitpoints 90, max hit 10, attacks with ranged|Weak to crush|Found at: Marim|Drops: monkey bones (always), coins 150-700 (always), iron arrow 4-12 (common)"],
    ["werewolf",88,"d",1,"Hitpoints 70, max hit 10, attacks with slash|Weak to magic|Found at: Canifis|Drops: bones (always), coins 20-150 (common), grimy ranarr (rare)"],
    ["dagannoth",90,"d",1,"Hitpoints 70, max hit 9, attacks with ranged|Weak to magic|Found at: Waterbirth Island, Waterbirth Dungeon|Drops: bones (always), coins 40-220 (common), steel arrow 5-20 (uncommon), blood rune 2-6 (uncommon), grimy ranarr (rare)"],
    ["giant mole",90,"b",0,"Hitpoints 120, max hit 12, attacks with slash/crush|Weak to stab|Found at: Mole Lair|Drops: big bones (always), mole claw (always), mole skin 1-3 (always), coins 200-1500 (common)"],
    ["troll general",91,"",1,"Hitpoints 90, max hit 11, attacks with crush|Weak to slash|Found at: Troll Stronghold|Drops: big bones (always), coins 100-500 (common), nature rune 5-15 (uncommon), grimy ranarr 1-2 (rare)"],
    ["aviansie",92,"",1,"Hitpoints 60, max hit 10, attacks with ranged|Weak to ranged|Found at: Armadyl's Eyrie|Drops: bones (always), coins 60-350 (common), adamant bar 1-2 (uncommon)"],
    ["greater demon",92,"d",1,"Hitpoints 87, max hit 9, attacks with slash|Weak to magic|Found at: Deep Dungeon|Drops: ashes (always), coins 40-220 (common), rune kiteshield (very rare)"],
    ["aberrant spectre",96,"d",1,"Hitpoints 90, max hit 11, attacks with magic|Weak to ranged|Needs slayer 60|Found at: Slayer Tower — Top Floor|Drops: coins 50-250 (common), grimy guam 1-3 (uncommon), grimy ranarr 1-2 (uncommon), grimy tarromin 1-2 (uncommon), ranarr seed (rare)"],
    ["dad",101,"b",1,"Hitpoints 120, max hit 13, attacks with crush/ranged|Weak to slash|Found at: Troll Stronghold|Drops: big bones (always), coins 300-1200 (always), law rune 2-8 (uncommon)"],
    ["knight of saradomin",101,"",1,"Hitpoints 65, max hit 11, attacks with slash|Weak to crush|Found at: Saradomin's Encampment|Drops: bones (always), coins 80-400 (common)"],
    ["obor",106,"b",0,"Hitpoints 120, max hit 22, attacks with crush/ranged|Weak to magic|Found at: Obor's Lair|Drops: big bones (always), coins 200-1200 (always), grimy ranarr 2-4 (common), limpwurt root 2-5 (common), law rune 3-8 (uncommon), hill giant club (rare), dragon mace (rare)"],
    ["elf warrior",108,"",1,"Hitpoints 105, max hit 11, attacks with stab/ranged|Weak to crush|Found at: Isafdar|Drops: coins 200-900 (always), grimy ranarr 1-3 (uncommon), crystal shard 1-2 (uncommon)"],
    ["gargoyle",111,"d",1,"Hitpoints 105, max hit 11, attacks with crush|Weak to crush|Needs slayer 75|Found at: Slayer Tower — Top Floor|Drops: coins 400-1500 (common), adamant bar 1-2 (uncommon), gold ore 2-5 (uncommon), rune full helm (very rare), granite maul (very rare)"],
    ["spiritual warrior",115,"",1,"Hitpoints 65, max hit 11, attacks with slash|Weak to crush|Found at: Bandos' Stronghold, The Ancient Prison|Drops: big bones (always), coins 80-400 (common)"],
    ["hellhound",122,"d",1,"Hitpoints 116, max hit 11, attacks with slash|Weak to slash|Found at: Taverley Dungeon|Drops: bones (always), coins 50-300 (common)"],
    ["abyssal demon",124,"d",1,"Hitpoints 150, max hit 8, attacks with slash|Weak to slash|Needs slayer 85|Found at: Slayer Tower — Top Floor|Drops: coins 200-1200 (common), chaos rune 5-20 (uncommon), grimy ranarr (rare), abyssal whip (very rare)"],
    ["bronze dragon",131,"",1,"Hitpoints 122, max hit 13, attacks with slash|Weak to magic|Found at: The Dragon Forge|Drops: dragon bones (always), bronze bar 2-4 (always), coins 200-800 (common), adamantite ore 1-2 (uncommon)"],
    ["red dragon",152,"",1,"Hitpoints 140, max hit 13, attacks with slash|Weak to stab|Found at: Brimhaven Dungeon|Drops: dragon bones (always), red dragonhide 2-3 (always), coins 100-500 (common), fire rune 10-30 (uncommon)"],
    ["smoke devil",160,"d",1,"Hitpoints 90, max hit 12, attacks with magic|Weak to slash|Needs slayer 93|Found at: Smoke Devil Dungeon|Drops: bones (always), coins 100-500 (common), fire rune 20-60 (common), grimy ranarr 1-2 (uncommon)"],
    ["iron dragon",189,"",1,"Hitpoints 165, max hit 15, attacks with slash|Weak to magic|Found at: The Dragon Forge|Drops: dragon bones (always), iron bar 3-5 (always), coins 300-1200 (common), dragon med helm (very rare)"],
    ["kolodion",204,"b",1,"Hitpoints 170, max hit 18, attacks with magic|Weak to magic|Found at: The Mage Arena|Drops: god cape (always), god staff (always), blood rune 10-30 (always), coins 1000-5000 (always)"],
    ["scorpia",225,"b",1,"Hitpoints 200, max hit 16, attacks with stab|Weak to crush|Found at: Scorpia's Pit|Drops: big bones (always), coins 2000-9000 (always), antipoison 1-2 (uncommon), odium shard (uncommon), malediction shard (uncommon)"],
    ["steel dragon",246,"d",1,"Hitpoints 190, max hit 17, attacks with slash|Weak to magic|Found at: The Dragon Forge|Drops: dragon bones (always), steel bar 3-6 (always), coins 500-2000 (always), dragon dagger (very rare), dragon platelegs (very rare)"],
    ["king black dragon",276,"b",1,"Hitpoints 240, max hit 25, attacks with stab/dragonfire|Weak to stab|Found at: Lair of the King Black Dragon|Drops: big bones (always), coins 500-3000 (always), ranarr seed 1-3 (uncommon), rune platebody (uncommon), dragon med helm (rare), dragon platelegs (very rare)"],
    ["kraken",291,"b",1,"Hitpoints 255, max hit 20, attacks with magic|Weak to magic|Needs slayer 87|Found at: Kraken Cove|Drops: coins 3000-12000 (always), raw shark 3-8 (common), blood rune 10-30 (common), trident of the seas (rare)"],
    ["thermonuclear smoke devil",301,"b",1,"Hitpoints 240, max hit 16, attacks with magic|Weak to slash|Needs slayer 93|Found at: Smoke Devil Dungeon|Drops: coins 4000-15000 (always), fire rune 30-90 (common), occult necklace (rare), smoke battlestaff (very rare)"],
    ["dagannoth prime",303,"b",1,"Hitpoints 255, max hit 25, attacks with magic|Weak to ranged|Found at: The Kings' Lair|Drops: dagannoth bones (always), coins 1500-8000 (always), blood rune 5-20 (common), nature rune 10-40 (uncommon), seers ring (rare), dragon axe (very rare)"],
    ["dagannoth rex",303,"b",1,"Hitpoints 255, max hit 26, attacks with stab|Weak to magic|Found at: The Kings' Lair|Drops: dagannoth bones (always), coins 1500-8000 (always), grimy ranarr 1-3 (uncommon), berserker ring (rare), warrior ring (rare), dragon axe (very rare)"],
    ["dagannoth supreme",303,"b",1,"Hitpoints 255, max hit 24, attacks with ranged|Weak to slash|Found at: The Kings' Lair|Drops: dagannoth bones (always), coins 1500-8000 (always), raw swordfish 2-5 (common), archers ring (rare), dragon axe (very rare)"],
    ["mithril dragon",304,"",1,"Hitpoints 220, max hit 23, attacks with slash/dragonfire/magic|Weak to stab|Found at: The Lithkren Vault|Drops: dragon bones (always), coins 4000-11000 (always), mithril bar 1-3 (common), dragon bolts 8-24 (uncommon), draconic visage (very rare)"],
    ["chaos elemental",305,"b",1,"Hitpoints 250, max hit 21, attacks with magic/ranged/crush|Weak to slash|Found at: The Churned Ground|Drops: coins 3000-12000 (always), blood rune 5-20 (common), uncut ruby 1-3 (uncommon), dragon pickaxe (very rare)"],
    ["cerberus",318,"b",1,"Hitpoints 260, max hit 23, attacks with slash/magic|Weak to slash|Needs slayer 91|Found at: Cerberus' Lair|Drops: big bones (always), coins 4000-15000 (always), primordial crystal (rare), pegasian crystal (rare), eternal crystal (rare)"],
    ["grotesque guardians",328,"b",1,"Hitpoints 228, max hit 22, attacks with crush/ranged|Weak to crush|Needs slayer 75|Found at: Slayer Tower Rooftop|Drops: coins 4000-14000 (always), big bones (always), granite gloves (rare), granite ring (rare), granite hammer (rare)"],
    ["kalphite queen",333,"b",1,"Hitpoints 255, max hit 22, attacks with crush/ranged/magic|Weak to crush|Found at: The Queen's Chamber|Drops: big bones (always), coins 3000-12000 (always), waterskin 2-4 (common), grimy ranarr 1-3 (uncommon), uncut diamond 1-2 (uncommon), dragon chainbody (rare)"],
    ["zalcano",336,"b",1,"Hitpoints 300, max hit 18, attacks with ranged/crush|Weak to crush|Found at: Zalcano's Mine|Drops: crystal shard 4-10 (always), coins 5000-16000 (always), gold ore 3-10 (common), uncut ruby 1-3 (uncommon), adamant bar 1-3 (uncommon), crystal armour seed (rare)"],
    ["adamant dragon",338,"",1,"Hitpoints 240, max hit 24, attacks with slash/dragonfire|Weak to stab|Found at: The Lithkren Vault|Drops: dragon bones (always), coins 3000-9000 (always), adamant bar 1-2 (common), dragon bolts 8-20 (uncommon), grimy ranarr 2-5 (uncommon)"],
    ["abyssal sire",350,"b",1,"Hitpoints 280, max hit 24, attacks with crush/magic|Weak to stab|Needs slayer 85|Found at: The Abyssal Nexus|Drops: coins 5000-18000 (always), grimy ranarr 2-5 (uncommon), abyssal whip (rare), abyssal dagger (very rare), abyssal bludgeon (very rare)"],
    ["rune dragon",380,"",1,"Hitpoints 255, max hit 27, attacks with slash/dragonfire/ranged|Weak to stab|Found at: The Lithkren Vault|Drops: dragon bones (always), coins 5000-14000 (always), rune bar 1-2 (common), dragon bolts 12-30 (common), grimy ranarr 2-6 (uncommon), draconic visage (very rare)"],
    ["vet'ion",454,"b",1,"Hitpoints 220, max hit 24, attacks with crush|Weak to crush|Found at: Vet'ion's Rift|Drops: big bones (always), coins 3000-15000 (always), grimy ranarr 2-5 (uncommon), ring of the gods (rare), dragon pickaxe (very rare)"],
    ["venenatis",464,"b",1,"Hitpoints 255, max hit 23, attacks with magic|Weak to crush|Found at: Venenatis' Hollow|Drops: big bones (always), coins 3000-15000 (always), grimy ranarr 2-5 (uncommon), treasonous ring (rare), dragon pickaxe (very rare)"],
    ["callisto",470,"b",1,"Hitpoints 255, max hit 25, attacks with crush|Weak to stab|Found at: Callisto's Den|Drops: big bones (always), coins 3000-15000 (always), grimy ranarr 2-5 (uncommon), tyrannical ring (rare), dragon pickaxe (very rare)"],
    ["kree'arra",580,"b",1,"Hitpoints 230, max hit 20, attacks with ranged/magic|Weak to ranged|Found at: Kree'arra's Roost|Drops: big bones (always), coins 2000-9000 (always), godsword shard (uncommon), armadyl chestplate (rare), armadyl chainskirt (rare), armadyl hilt (rare)"],
    ["commander zilyana",596,"b",1,"Hitpoints 240, max hit 16, attacks with slash/magic|Weak to crush|Found at: Zilyana's Ground|Drops: bones (always), coins 2000-9000 (always), godsword shard (uncommon), saradomin sword (rare), saradomin hilt (rare)"],
    ["general graardor",624,"b",1,"Hitpoints 255, max hit 26, attacks with crush/ranged|Weak to stab|Found at: Graardor's Arena|Drops: big bones (always), coins 2000-9000 (always), godsword shard (uncommon), bandos chestplate (rare), bandos tassets (rare), bandos hilt (rare)"],
    ["k'ril tsutsaroth",650,"b",1,"Hitpoints 255, max hit 24, attacks with slash/magic|Weak to slash|Found at: K'ril's Sanctum|Drops: big bones (always), coins 2000-9000 (always), godsword shard (uncommon), zamorakian spear (rare), zamorak hilt (rare)"],
    ["crystalline hunllef",674,"b",1,"Hitpoints 300, max hit 24, attacks with magic/ranged|Weak to stab|Found at: The Gauntlet|Drops: crystal shard 8-20 (always), coins 8000-24000 (always), grimy ranarr 2-6 (uncommon), crystal armour seed (rare), enhanced crystal weapon seed (very rare)"],
    ["zulrah",725,"b",1,"Hitpoints 300, max hit 21, attacks with ranged/magic|Weak to magic|Found at: Zulrah's Shrine|Drops: coins 8000-25000 (always), raw shark 4-10 (common), antipoison 2-4 (common), grimy ranarr 3-8 (common), tanzanite fang (very rare), magic fang (very rare), serpentine visage (very rare)"],
    ["vorkath",732,"b",1,"Hitpoints 360, max hit 30, attacks with magic/ranged/stab|Weak to stab|Found at: Vorkath's Crater|Drops: superior dragon bones 1-2 (always), coins 12000-40000 (always), dragon bolts 20-50 (common), grimy ranarr 3-8 (uncommon), vorkath's head (very rare), draconic visage (very rare), dragon hunter crossbow (very rare), jar of decay (very rare)"],
    ["corporeal beast",785,"b",1,"Hitpoints 320, max hit 26, attacks with magic/stab|Weak to stab|Found at: Cave of the Corporeal Beast|Drops: big bones (always), coins 8000-25000 (always), uncut diamond 2-4 (common), spirit shield (rare), holy elixir (very rare)"],
    ["the nightmare",814,"b",1,"Hitpoints 300, max hit 20, attacks with crush/magic|Weak to crush|Found at: The Sisterhood Sanctuary|Drops: big bones (always), coins 5000-20000 (always), grimy ranarr 2-5 (uncommon), uncut diamond 1-2 (uncommon), nightmare staff (very rare)"],
    ["nex",1001,"b",1,"Hitpoints 400, max hit 26, attacks with magic/ranged|Weak to stab|Found at: Nex's Lair|Drops: blood rune 30-90 (always), death rune 30-90 (always), coins 20000-60000 (always), nexling (rare), torva full helm (very rare), torva platebody (very rare), torva platelegs (very rare), zaryte crossbow (very rare)"]
  ];
  // skill: [notes, [level, command, XP per action, details]]
  const SKILLS = {
    "slayer": [["Members skill. Membership is free: type membership.","Three slayer masters give tasks. Talk to one to start. All three share one task, so finish it before taking another.","Turael, Taverley: 8 to 15 kills of chicken, cow, goblin, giant spider, imp, giant rat, skeleton, zombie, scorpion.","Vannaka, Edgeville: 10 to 25 kills of goblin, cow, giant spider, giant rat, barbarian, guard, minotaur, skeleton, zombie, scorpion, flesh crawler, hobgoblin, hill giant.","Duradel, Brimhaven: 15 to 35 kills, needs combat 100 and slayer 50. bloodveld, green dragon, werewolf, ice giant, greater demon, hill giant, dagannoth, fire giant, steel dragon, hellhound, basilisk (slayer 40), cave horror (slayer 58), aberrant spectre (slayer 60), gargoyle (slayer 75), abyssal demon (slayer 85), smoke devil (slayer 93).","XP: only kills on your task count. Each gives slayer XP equal to 5 times the monster's hitpoints.","Points per finished task: easy 3, medium 5, hard 8, elite 12, set by the monster. Every 5th task in a row pays 3 times as many, every 10th pays 5 times.","Spend points with slayerbuy in Edgeville: slayer helmet 60; slayer tome 25; task skip 8; earmuffs 5; mirror shield 15; rock hammer 10. A slayer tome gives 12,500 slayer XP. Task skip resets your streak.","Estimate, if all points go on tomes: Turael and Vannaka both average about 320 slayer XP per kill, and Turael's monsters have fewer hitpoints. Duradel averages about 780 per kill."],[]],
    "attack, strength, defence": [["Each melee kill gives 20 times the monster's hitpoints as XP, split across the three skills.","train attack, train strength or train defence puts all of it in one skill.","Every kill also trains hitpoints, at a third of that amount."],[]],
    "ranged": [["Each kill with a bow gives 20 times the monster's hitpoints as XP.","Use style ranged or gear ranged."],[]],
    "magic": [["Combat spells give XP for each cast and again for the kill."],[[1,"autocast wind strike",10,"Per cast, plus 55 per kill. Max hit 2. 1 air rune, 1 mind rune"],[5,"autocast water strike",15,"Per cast, plus 75 per kill. Max hit 4. 1 water rune, 1 air rune, 1 mind rune"],[7,"enchant sapphire ring",85,"Makes a ring of recoil. 1 cosmic rune, 1 water rune"],[9,"autocast earth strike",20,"Per cast, plus 95 per kill. Max hit 6. 2 earth rune, 1 air rune, 1 mind rune"],[13,"autocast fire strike",25,"Per cast, plus 115 per kill. Max hit 8. 3 fire rune, 2 air rune, 1 mind rune"],[17,"autocast wind bolt",30,"Per cast, plus 135 per kill. Max hit 9. 2 air rune, 1 chaos rune"],[21,"cast low alchemy",155,"3 fire rune, 1 nature rune"],[23,"autocast water bolt",40,"Per cast, plus 165 per kill. Max hit 10. 2 water rune, 2 air rune, 1 chaos rune"],[25,"cast varrock teleport",175,"1 fire rune, 3 air rune, 1 law rune"],[27,"enchant emerald ring",185,"Makes a ring of life. 1 cosmic rune, 3 air rune"],[29,"autocast earth bolt",45,"Per cast, plus 195 per kill. Max hit 11. 3 earth rune, 2 air rune, 1 chaos rune"],[31,"cast lumbridge teleport",205,"1 earth rune, 3 air rune, 1 law rune"],[35,"autocast fire bolt",55,"Per cast, plus 225 per kill. Max hit 12. 4 fire rune, 3 air rune, 1 chaos rune"],[37,"cast falador teleport",240,"1 water rune, 3 air rune, 1 law rune"],[41,"autocast wind blast",60,"Per cast, plus 255 per kill. Max hit 13. 3 air rune, 1 death rune"],[47,"autocast water blast",70,"Per cast, plus 285 per kill. Max hit 14. 3 water rune, 3 air rune, 1 death rune"],[49,"enchant ruby ring",295,"Makes a ring of forging. 1 cosmic rune, 5 fire rune"],[50,"autocast smoke rush",75,"Per cast, plus 300 per kill. Max hit 13. 1 fire rune, 1 air rune, 2 chaos rune, 2 death rune (ancient spellbook)"],[52,"autocast shadow rush",75,"Per cast, plus 310 per kill. Max hit 14. 1 earth rune, 2 chaos rune, 2 death rune (ancient spellbook)"],[53,"autocast earth blast",75,"Per cast, plus 315 per kill. Max hit 15. 4 earth rune, 3 air rune, 1 death rune"],[55,"cast high alchemy",325,"5 fire rune, 1 nature rune"],[56,"autocast blood rush",80,"Per cast, plus 330 per kill. Max hit 15. 2 chaos rune, 2 death rune, 1 blood rune (ancient spellbook)"],[57,"enchant diamond ring",335,"Makes a ring of wealth. 1 cosmic rune, 10 earth rune"],[58,"autocast ice rush",85,"Per cast, plus 340 per kill. Max hit 16. 2 water rune, 2 chaos rune, 2 death rune (ancient spellbook)"],[59,"autocast fire blast",85,"Per cast, plus 345 per kill. Max hit 16. 5 fire rune, 4 air rune, 1 death rune"],[62,"autocast wind wave",90,"Per cast, plus 360 per kill. Max hit 17. 5 air rune, 1 blood rune"],[62,"vengeance (lunar spellbook)",560,"4 astral rune, 2 death rune, 10 earth rune"],[65,"autocast water wave",90,"Per cast, plus 375 per kill. Max hit 18. 7 water rune, 5 air rune, 1 blood rune"],[68,"humidify (lunar spellbook)",325,"1 astral rune, 3 water rune, 1 fire rune"],[69,"moonclan teleport (lunar spellbook)",330,"2 astral rune, 1 law rune, 2 earth rune"],[70,"autocast earth wave",100,"Per cast, plus 400 per kill. Max hit 19. 7 earth rune, 5 air rune, 1 blood rune"],[71,"cure me (lunar spellbook)",345,"2 astral rune, 2 cosmic rune"],[74,"autocast smoke blitz",105,"Per cast, plus 420 per kill. Max hit 23. 2 fire rune, 2 air rune, 2 death rune, 2 blood rune (ancient spellbook)"],[75,"autocast fire wave",105,"Per cast, plus 425 per kill. Max hit 20. 7 fire rune, 5 air rune, 1 blood rune"],[76,"autocast shadow blitz",105,"Per cast, plus 430 per kill. Max hit 24. 2 earth rune, 2 death rune, 2 blood rune (ancient spellbook)"],[80,"autocast blood blitz",110,"Per cast, plus 450 per kill. Max hit 25. 2 death rune, 4 blood rune (ancient spellbook)"],[82,"autocast ice blitz",115,"Per cast, plus 460 per kill. Max hit 26. 3 water rune, 2 death rune, 2 blood rune (ancient spellbook)"]]],
    "prayer": [["The Ectofuntus in Port Phasmatys (worship) gives 2.5 times this XP. Burying at the Wilderness Chaos Temple gives 1.5 times."],[[1,"bury bones",25],[1,"bury big bones",75],[1,"bury monkey bones",90],[1,"bury dagannoth bones",310],[1,"bury dragon bones",360],[1,"bury superior dragon bones",750]]],
    "woodcutting": [["XP is per log cut."],[[1,"chop tree",125,"Lumbridge Forest, Catherby"],[15,"chop oak",185,"Lumbridge Forest, Catherby"],[30,"chop willow",335,"Draynor Village, Catherby"],[45,"chop maple",500,"Seers' Village, Miscellania"],[60,"chop yew",875,"Edgeville, Lumbridge Church, Seers' Village"],[75,"chop magic",1250,"Catherby"]]],
    "mining": [["XP is per ore."],[[1,"mine clay",25,"Lumbridge Swamp, Rimmington"],[1,"mine rune essence",25,"Rune Essence Mine"],[1,"mine copper",85,"Lumbridge Swamp, Barbarian Village, Rimmington"],[1,"mine tin",85,"Lumbridge Swamp, Barbarian Village, Rimmington"],[10,"mine blurite",90,"Icy Cavern"],[15,"mine iron",175,"Al Kharid Mine, Barbarian Village, Dwarven Mine, Rimmington"],[20,"mine silver",200,"Al Kharid Mine"],[30,"mine coal",250,"Al Kharid Mine, Barbarian Village, Dwarven Mine, Mining Guild"],[40,"mine gold",325,"Al Kharid Mine, Dwarven Mine, Mining Guild"],[40,"mine gem rock",325,"Shilo Village"],[55,"mine mithril",400,"Al Kharid Mine, Dwarven Mine, Mining Guild"],[70,"mine adamantite",475,"Al Kharid Mine, Mining Guild"]]],
    "fishing": [["Each spot uses a tool, shown in brackets."],[[1,"fish shrimp (net)",50,"River Lum, Draynor Village, Karamja (Musa Point), Catherby"],[5,"fish sardine (rod)",100,"Karamja (Musa Point), Shilo Village"],[10,"fish herring (rod)",150,"Karamja (Musa Point), Shilo Village"],[15,"fish anchovies (net)",200,"River Lum, Draynor Village, Karamja (Musa Point), Catherby"],[20,"fish trout (fly)",250,"Barbarian Village, Shilo Village"],[25,"fish pike (rod)",300,"Karamja (Musa Point), Shilo Village"],[30,"fish salmon (fly)",350,"Barbarian Village, Shilo Village"],[35,"fish tuna (harpoon)",400,"Karamja (Musa Point), Catherby, Rock Crab Coast, Fishing Guild, Miscellania"],[40,"fish lobster (cage)",450,"Karamja (Musa Point), Catherby, Rock Crab Coast, Fishing Guild"],[50,"fish swordfish (harpoon)",500,"Karamja (Musa Point), Catherby, Rock Crab Coast, Fishing Guild, Miscellania"],[76,"fish shark (harpoon)",550,"Karamja (Musa Point), Catherby, Rock Crab Coast, Fishing Guild, Miscellania"]]],
    "cooking": [["Use a range or a fire. Burnt food gives no cooked item."],[[1,"cook raw shrimp",150,"Lumbridge Castle, Al Kharid"],[1,"cook raw anchovies",150,"Lumbridge Castle, Al Kharid"],[1,"cook raw chicken",150,"Lumbridge Castle, Al Kharid"],[1,"cook raw beef",150,"Lumbridge Castle, Al Kharid"],[1,"cook raw rat meat",150,"Lumbridge Castle, Al Kharid"],[1,"cook raw bird meat",150,"Lumbridge Castle, Al Kharid"],[5,"cook raw sardine",200,"Lumbridge Castle, Al Kharid"],[5,"cook raw herring",250,"Lumbridge Castle, Al Kharid"],[15,"cook raw trout",350,"Lumbridge Castle, Al Kharid"],[20,"cook raw pike",400,"Lumbridge Castle, Al Kharid"],[25,"cook raw salmon",450,"Lumbridge Castle, Al Kharid"],[30,"cook raw tuna",500,"Lumbridge Castle, Al Kharid"],[40,"cook raw lobster",600,"Lumbridge Castle, Al Kharid"],[50,"cook raw swordfish",700,"Lumbridge Castle, Al Kharid"],[80,"cook raw shark",700,"Lumbridge Castle, Al Kharid"]]],
    "firemaking": [["Needs a tinderbox. No level is needed for any log."],[[1,"light logs",200],[1,"light oak logs",300],[1,"light willow logs",450],[1,"light maple logs",675],[1,"light yew logs",1010],[1,"light magic logs",1515]]],
    "smithing": [["Smelt at a furnace, then smith at an anvil with a hammer.","Smithing gives the same XP per bar for every item of one metal, so items that use more bars take fewer commands."],[[1,"smelt bronze bar",30,"1 copper ore, 1 tin ore. Al Kharid, Edgeville"],[2,"smith bronze dagger",60,"1 bronze bar. West Varrock, Rimmington, Mudskipper Point"],[2,"smith bronze sword",60,"1 bronze bar. West Varrock, Rimmington, Mudskipper Point"],[3,"smith bronze scimitar",120,"2 bronze bars. West Varrock, Rimmington, Mudskipper Point"],[3,"smith bronze full helm",120,"2 bronze bars. West Varrock, Rimmington, Mudskipper Point"],[4,"smith bronze kiteshield",180,"3 bronze bars. West Varrock, Rimmington, Mudskipper Point"],[4,"smith bronze platelegs",180,"3 bronze bars. West Varrock, Rimmington, Mudskipper Point"],[6,"smith bronze platebody",300,"5 bronze bars. West Varrock, Rimmington, Mudskipper Point"],[15,"smelt iron bar",60,"1 iron ore. Al Kharid, Edgeville"],[16,"smith iron dagger",85,"1 iron bar. West Varrock, Rimmington, Mudskipper Point"],[16,"smith iron sword",85,"1 iron bar. West Varrock, Rimmington, Mudskipper Point"],[17,"smith iron scimitar",170,"2 iron bars. West Varrock, Rimmington, Mudskipper Point"],[17,"smith iron full helm",170,"2 iron bars. West Varrock, Rimmington, Mudskipper Point"],[18,"smith iron kiteshield",255,"3 iron bars. West Varrock, Rimmington, Mudskipper Point"],[18,"smith iron platelegs",255,"3 iron bars. West Varrock, Rimmington, Mudskipper Point"],[20,"smelt silver bar",70,"1 silver ore. Al Kharid, Edgeville"],[20,"smith iron platebody",425,"5 iron bars. West Varrock, Rimmington, Mudskipper Point"],[30,"smelt steel bar",85,"1 iron ore, 2 coal. Al Kharid, Edgeville"],[31,"smith steel dagger",110,"1 steel bar. West Varrock, Rimmington, Mudskipper Point"],[31,"smith steel sword",110,"1 steel bar. West Varrock, Rimmington, Mudskipper Point"],[32,"smith steel scimitar",220,"2 steel bars. West Varrock, Rimmington, Mudskipper Point"],[32,"smith steel full helm",220,"2 steel bars. West Varrock, Rimmington, Mudskipper Point"],[33,"smith steel kiteshield",330,"3 steel bars. West Varrock, Rimmington, Mudskipper Point"],[33,"smith steel platelegs",330,"3 steel bars. West Varrock, Rimmington, Mudskipper Point"],[35,"smith steel platebody",550,"5 steel bars. West Varrock, Rimmington, Mudskipper Point"],[40,"smelt gold bar",110,"1 gold ore. Al Kharid, Edgeville"],[50,"smelt mithril bar",150,"1 mithril ore, 4 coal. Al Kharid, Edgeville"],[51,"smith mithril dagger",140,"1 mithril bar. West Varrock, Rimmington, Mudskipper Point"],[51,"smith mithril sword",140,"1 mithril bar. West Varrock, Rimmington, Mudskipper Point"],[52,"smith mithril scimitar",280,"2 mithril bars. West Varrock, Rimmington, Mudskipper Point"],[52,"smith mithril full helm",280,"2 mithril bars. West Varrock, Rimmington, Mudskipper Point"],[53,"smith mithril kiteshield",420,"3 mithril bars. West Varrock, Rimmington, Mudskipper Point"],[53,"smith mithril platelegs",420,"3 mithril bars. West Varrock, Rimmington, Mudskipper Point"],[55,"smith mithril platebody",700,"5 mithril bars. West Varrock, Rimmington, Mudskipper Point"],[70,"smelt adamant bar",185,"1 adamantite ore, 6 coal. Al Kharid, Edgeville"],[71,"smith adamant dagger",175,"1 adamant bar. West Varrock, Rimmington, Mudskipper Point"],[71,"smith adamant sword",175,"1 adamant bar. West Varrock, Rimmington, Mudskipper Point"],[72,"smith adamant scimitar",350,"2 adamant bars. West Varrock, Rimmington, Mudskipper Point"],[72,"smith adamant full helm",350,"2 adamant bars. West Varrock, Rimmington, Mudskipper Point"],[73,"smith adamant kiteshield",525,"3 adamant bars. West Varrock, Rimmington, Mudskipper Point"],[73,"smith adamant platelegs",525,"3 adamant bars. West Varrock, Rimmington, Mudskipper Point"],[75,"smith adamant platebody",875,"5 adamant bars. West Varrock, Rimmington, Mudskipper Point"]]],
    "crafting": [["Some rare monster drops can also be crafted. They are left out here."],[[1,"craft leather body",125,"1 leather"],[5,"craft gold ring",75,"gold bar, at a furnace"],[8,"craft gold amulet",150,"gold bar, at a furnace"],[20,"craft sapphire ring",200,"gold bar and sapphire, at a furnace"],[20,"cut sapphire",250,"uncut sapphire"],[24,"craft sapphire amulet",325,"gold bar and sapphire, at a furnace"],[27,"craft emerald ring",275,"gold bar and emerald, at a furnace"],[27,"cut emerald",335,"uncut emerald"],[31,"craft emerald amulet",350,"gold bar and emerald, at a furnace"],[34,"craft ruby ring",350,"gold bar and ruby, at a furnace"],[34,"cut ruby",425,"uncut ruby"],[43,"craft diamond ring",425,"gold bar and diamond, at a furnace"],[43,"cut diamond",535,"uncut diamond"],[50,"craft ruby amulet",425,"gold bar and ruby, at a furnace"],[57,"craft green d'hide vambraces",310,"1 green dragon leather"],[60,"craft green d'hide chaps",620,"2 green dragon leather"],[63,"craft green d'hide body",930,"3 green dragon leather"],[70,"craft diamond amulet",500,"gold bar and diamond, at a furnace"],[73,"craft red d'hide vambraces",780,"1 red dragon leather"],[75,"craft red d'hide chaps",1560,"2 red dragon leather"],[77,"craft red d'hide body",2340,"3 red dragon leather"]]],
    "herblore": [[],[[1,"clean grimy guam",10],[1,"brew attack potion",125,"guam leaf and eye of newt"],[5,"clean grimy marrentill",20],[5,"brew antipoison",190,"marrentill and unicorn horn dust"],[11,"clean grimy tarromin",25],[12,"brew strength potion",250,"tarromin and limpwurt root"],[20,"clean grimy harralander",30],[25,"clean grimy ranarr",40],[26,"brew energy potion",335,"harralander and chocolate dust"],[30,"brew defence potion",375,"ranarr weed and white berries"],[38,"brew prayer potion",440,"ranarr weed and snape grass"],[40,"clean grimy irit",45],[45,"brew super attack",500,"irit leaf and eye of newt"],[54,"clean grimy kwuarm",55],[55,"brew super strength",625,"kwuarm and limpwurt root"],[66,"clean grimy cadantine",65],[66,"brew super defence",750,"cadantine and white berries"]]],
    "fletching": [["Bow strings are spun from flax, which grows at Seers' Village."],[[1,"fletch shortbow (u)",25,"logs"],[1,"string shortbow",25,"shortbow (u) and a bow string"],[10,"fletch longbow (u)",50,"logs"],[10,"string longbow",50,"longbow (u) and a bow string"],[20,"fletch oak shortbow (u)",80,"oak logs"],[20,"string oak shortbow",80,"oak shortbow (u) and a bow string"],[25,"fletch oak longbow (u)",125,"oak logs"],[25,"string oak longbow",125,"oak longbow (u) and a bow string"],[35,"fletch willow shortbow (u)",165,"willow logs"],[35,"string willow shortbow",165,"willow shortbow (u) and a bow string"],[40,"fletch willow longbow (u)",210,"willow logs"],[40,"string willow longbow",210,"willow longbow (u) and a bow string"],[50,"fletch maple shortbow (u)",250,"maple logs"],[50,"string maple shortbow",250,"maple shortbow (u) and a bow string"],[55,"fletch maple longbow (u)",290,"maple logs"],[55,"string maple longbow",290,"maple longbow (u) and a bow string"],[65,"fletch yew shortbow (u)",335,"yew logs"],[65,"string yew shortbow",335,"yew shortbow (u) and a bow string"],[70,"fletch yew longbow (u)",375,"yew logs"],[70,"string yew longbow",375,"yew longbow (u) and a bow string"],[80,"fletch magic shortbow (u)",415,"magic logs"],[80,"string magic shortbow",415,"magic shortbow (u) and a bow string"],[85,"fletch magic longbow (u)",455,"magic logs"],[85,"string magic longbow",455,"magic longbow (u) and a bow string"]]],
    "runecrafting": [["XP is per essence. One craftrune uses all the essence you carry.","Mine essence at Rune Essence Mine."],[[1,"air rune",25,"Air Altar"],[2,"mind rune",28,"Mind Altar"],[5,"water rune",30,"Water Altar"],[9,"earth rune",32,"Earth Altar"],[14,"fire rune",35,"Fire Altar"],[20,"body rune",38,"Body Altar"],[35,"chaos rune",42,"Chaos Temple"],[44,"nature rune",45,"Nature Altar"],[54,"law rune",48,"Law Altar"],[65,"death rune",50,"Death Altar"]]],
    "thieving": [["Members skill. Membership is free: type membership.","Plunder moves up a room each time, as far as your level allows."],[[1,"pickpocket man",40,"Al Kharid, Varrock Square, Ardougne, Canifis, Pollnivneach"],[1,"pickpocket woman",40,"Varrock Square, Ardougne"],[5,"pickpocket monk",60,"Edgeville Monastery"],[5,"steal tea stall",80,"Varrock Square"],[10,"pickpocket farmer",75,"Lumbridge Farm"],[20,"steal baker's stall",120,"Ardougne"],[21,"plunder, room 1",300,"The Plunder Pyramid"],[27,"steal seed stall",50,"Draynor Village"],[31,"plunder, room 2",450,"The Plunder Pyramid"],[35,"steal silk stall",240,"Ardougne"],[40,"pickpocket guard",235,"Varrock Palace"],[41,"plunder, room 3",625,"The Plunder Pyramid"],[51,"plunder, room 4",825,"The Plunder Pyramid"],[61,"plunder, room 5",1075,"The Plunder Pyramid"],[65,"pickpocket menaphite thug",685,"Pollnivneach"],[71,"plunder, room 6",1375,"The Plunder Pyramid"],[75,"steal gem stall",800,"Ardougne"],[81,"plunder, room 7",1750,"The Plunder Pyramid"],[91,"plunder, room 8",2250,"The Plunder Pyramid"]]],
    "agility": [["Members skill. Membership is free: type membership.","A failed lap gives half XP."],[[1,"agility at Barbarian Agility Course",40],[1,"agility at Tree Gnome Stronghold",50],[48,"agility at Marim",1900],[52,"agility at Wilderness Agility Course",240]]],
    "farming": [["Members skill. Membership is free: type membership.","XP is the average harvest. Planting gives a little more."],[[1,"plant potato seed",202,"Lumbridge Farm, Catherby, Ardougne, Falador Park"],[5,"plant onion seed",248,"Lumbridge Farm, Catherby, Ardougne, Falador Park"],[7,"plant cabbage seed",270,"Lumbridge Farm, Catherby, Ardougne, Falador Park"],[9,"plant guam seed",260,"Catherby, Ardougne, Canifis, Falador Park"],[14,"plant marrentill seed",300,"Catherby, Ardougne, Canifis, Falador Park"],[19,"plant tarromin seed",360,"Catherby, Ardougne, Canifis, Falador Park"],[20,"plant sweetcorn seed",428,"Lumbridge Farm, Catherby, Ardougne, Falador Park"],[32,"plant ranarr seed",620,"Catherby, Ardougne, Canifis, Falador Park"],[47,"plant watermelon seed",980,"Lumbridge Farm, Catherby, Ardougne, Falador Park"]]],
    "construction": [["Members skill. Membership is free: type membership.","Build in your house, reached from Rimmington. Each piece can be built once.","Planks come from the sawmill north of the Grand Exchange."],[[1,"build crude chair",290,"2 plank"],[10,"build oak bed",450,"3 oak plank"],[20,"build workbench",600,"4 oak plank"],[25,"build kitchen range",700,"4 plank, 1 steel bar"],[45,"build chapel altar",1200,"6 oak plank, 1 gold bar"],[65,"build portal chamber",2000,"8 oak plank, 20 law rune"]]],
    "hunter": [["Members skill. Membership is free: type membership.","Set traps at Feldip Hunting Grounds, then check them after a few actions."],[[1,"settrap crimson swift",170,"bird snare, ready after 12 actions"],[9,"settrap copper longtail",305,"bird snare, ready after 12 actions"],[33,"settrap barb-tailed kebbit",840,"box trap, ready after 16 actions"],[53,"settrap grey chinchompa",990,"box trap, ready after 18 actions"],[63,"settrap red chinchompa",1325,"box trap, ready after 20 actions"]]]
  };
  const CATS = { "": "All items", own: "Carrying", w: "Weapons and ammo", a: "Armour", f: "Food and potions",
    r: "Runes", t: "Tools", s: "Seeds", m: "Materials and other" };
  const FOES = { "": "All monsters", t: "Turael's tasks", v: "Vannaka's tasks", d: "Duradel's tasks", b: "Bosses" };

  const start = () => {
    root = document.documentElement;
    const input = $("cmdInput"), send = $("sendBtn"), box = $("actions"),
          nav = $("navbar"), quick = $("quickbar"), bar = $("inputbar"), termEl = $("terminal");
    const style = document.createElement("style");
    style.textContent = CSS; document.head.append(style);
    const mk = (id, text) => {
      const b = document.createElement("button");
      b.id = id; b.className = "btn"; b.textContent = text; return b;
    };
    const menu = mk("orMenu", "☰"); menu.setAttribute("aria-label", "Menu"); bar.prepend(menu);
    const load = document.createElement("div"); load.id = "orLoad";
    load.append(mk("orLoadBtn", "Load saved game")); box.before(load);
    root.classList.add("ort");

    // ---- keep the newest output in view unless the player scrolled up ----
    let vp = null, follow = true;
    const atEnd = () => !vp || vp.scrollTop + vp.clientHeight >= vp.scrollHeight - 2;
    const pin = () => { if (on() && follow && !atEnd()) vp.scrollTop = vp.scrollHeight; };
    // After a resize the terminal can keep drawing old rows although the scrollbar is
    // already at the end. A scroll event makes it re-read its position.
    const repin = () => { if (!vp || !on() || !follow) return; pin(); vp.dispatchEvent(new Event("scroll")); };
    const pinSoon = () => { requestAnimationFrame(repin); for (const t of [60, 200, 450]) setTimeout(repin, t); };
    const settle = () => setTimeout(() => { follow = atEnd(); }, 50);

    // ---- size the page to the visible area, so the keyboard shrinks it ----
    let fullH = 0, fullW = 0;
    const sync = () => {
      const vv = window.visualViewport;
      if (!vv || vv.scale > 1.01) return;
      if (vv.width !== fullW) { fullW = vv.width; fullH = 0; }
      fullH = Math.max(fullH, vv.height);
      root.style.setProperty("--orvh", vv.height + "px");
      root.style.setProperty("--ortop", vv.offsetTop + "px");
      root.classList.toggle("ork", document.activeElement === input && vv.height < fullH - 120);
    };
    if (window.visualViewport) {
      visualViewport.addEventListener("resize", sync);
      visualViewport.addEventListener("scroll", sync);
    }
    sync();
    // the page refits its terminal on window resize; ask for that when the box changes
    new ResizeObserver(() => { window.dispatchEvent(new Event("resize")); pinSoon(); }).observe(termEl);

    // ---- compass: four fixed slots, greyed out when there is no exit ----
    const DIRS = [["west", "← West"], ["north", "↑ North"], ["south", "↓ South"], ["east", "→ East"]];
    const watch = (el, fn) => {               // run fn on redraws, ignoring its own edits
      const o = new MutationObserver(() => { o.disconnect(); fn(); o.observe(el, { childList: true, subtree: true }); });
      fn(); o.observe(el, { childList: true, subtree: true });
      return o;
    };
    watch(nav, () => {
      nav.querySelectorAll(".orOff, .orBreak").forEach(e => e.remove());
      if (!nav.querySelector(".navbtn")) return;
      const br = document.createElement("i"); br.className = "orBreak"; nav.append(br);
      DIRS.forEach(([d, label], i) => {
        let b = nav.querySelector(`.navbtn[data-dir="${d}"]`);
        if (!b) {
          b = document.createElement("button"); b.className = "navbtn orOff";
          b.textContent = label; nav.append(b);
        }
        b.classList.add("orDir"); b.dataset.ord = i;
      });
    });

    // ---- rooms with many actions get pages, not a second scroll area ----
    let page = 0, sig = "", pager = null;
    const paginate = () => {
      box.querySelectorAll(".orMore").forEach(e => e.remove());
      const chips = [...box.querySelectorAll(".chip")];
      chips.forEach(c => { c.style.display = ""; });
      const now = chips.map(c => c.textContent).join("|");
      if (now !== sig) { sig = now; page = 0; }
      if (!on() || !chips.length || !box.offsetHeight) return;
      const cap = Math.max(110, Math.min(230, fullH * 0.27));
      if (box.offsetHeight <= cap) return;
      const more = mk("", "More 1/9"); more.classList.add("orMore");
      box.querySelector(".chips").append(more);
      const pages = []; let i = 0;
      while (i < chips.length) {
        chips.forEach(c => { c.style.display = "none"; });
        const pg = [];
        while (i < chips.length) {
          chips[i].style.display = "";
          if (box.offsetHeight > cap && pg.length) { chips[i].style.display = "none"; break; }
          pg.push(chips[i++]);
        }
        pages.push(pg);
      }
      page %= pages.length;
      chips.forEach(c => { c.style.display = pages[page].includes(c) ? "" : "none"; });
      more.textContent = `More ${page + 1}/${pages.length}`;
    };
    pager = watch(box, paginate);
    const repage = () => { pager.disconnect(); paginate(); pager.observe(box, { childList: true, subtree: true }); };
    window.addEventListener("orientationchange", () => setTimeout(repage, 400));

    // ---- item browser ----
    const panel = document.createElement("div"); panel.id = "orItems";
    const options = (o) => Object.entries(o).map(([v, l]) => `<option value="${v}">${l}</option>`).join("");
    panel.innerHTML = `<div class="top"><div class="tabs">${["Items", "Monsters", "Skills"].map((n) =>
        `<button data-tab="${n}">${n}</button>`).join("")}<button class="close">Close</button></div>
      <input type="search" placeholder="Search items" aria-label="Search items" autocapitalize="off"
        autocorrect="off" autocomplete="off" spellcheck="false">
      <select class="cat" aria-label="Category"></select>
      <select class="sort" aria-label="Sort"></select>
      <span class="coins"></span><span class="say" role="status"></span></div><div class="list"></div>`;
    document.body.append(panel);
    const el = (s) => panel.querySelector(s);
    const esc = (s) => String(s).replace(/[&<>"]/g, (c) => `&#${c.charCodeAt(0)};`);
    const num = (n) => n.toLocaleString("en-US");
    // the game writes its save after every command, so this is what you carry now
    const save = () => {
      const key = location.hostname.startsWith("beta.") ? "onlyrunes_save_beta" : "onlyrunes_save_v1";
      try { return JSON.parse(localStorage.getItem(key)) || {}; } catch (e) { return {}; }
    };
    const pack = () => save().inventory || {};
    const playing = () => getComputedStyle($("statusbar")).display !== "none";
    const atGE = () => playing() && $("st-loc").textContent.trim() === "Grand Exchange";
    let openItem = "";
    const details = ([name, price, , , info], have, coins) => {
      const lines = (info ? info.split("|") : []).map((l) => `<p>${esc(l)}</p>`).join("");
      const shop = `<p>Shops pay ${num(Math.max(1, Math.floor(price * 0.4)))}</p>`;
      const buy = [1, 10, 100].map((n) =>
        `<button data-t="buy" data-n="${n}"${coins < price * n ? " disabled" : ""}>Buy ${n}</button>`);
      const sell = [`<button data-t="sell" data-n="1"${have ? "" : " disabled"}>Sell 1</button>`,
        `<button data-t="sell" data-n="${have}"${have ? "" : " disabled"}>Sell all</button>`];
      return `<div class="more">${lines}${shop}` + (atGE()
        ? `<div class="trade">${buy.join("")}${sell.join("")}</div></div>`
        : "<p>Trade this at the Grand Exchange.</p></div>");
    };
    let tab = "Items";
    const chosen = { Items: "", Monsters: "", Skills: "slayer" };
    const title = (s) => s[0].toUpperCase() + s.slice(1);
    const setTab = (name) => {
      tab = name; openItem = "";
      panel.querySelectorAll("[data-tab]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.tab === tab));
      el(".cat").innerHTML = options(tab === "Items" ? CATS : tab === "Monsters" ? FOES
        : Object.fromEntries(Object.keys(SKILLS).sort().map((k) => [k, title(k)])));
      el(".cat").value = chosen[tab];
      el(".sort").innerHTML = options(tab === "Items"
        ? { name: "Name", low: "Price: low first", high: "Price: high first" }
        : tab === "Monsters" ? { low: "Level: low first", high: "Level: high first", name: "Name" }
        : { low: "Level: low first", high: "Best XP first" });
      el("input").value = "";
      el("input").placeholder = tab === "Items" ? "Search items" : tab === "Monsters" ? "Search name, place or drop" : "Search this skill";
      draw();
      note(tab === "Items" ? (atGE() ? "Tap an item to buy or sell. Both use the price shown."
          : `${ITEMS.length} items. Prices are Grand Exchange prices.`)
        : tab === "Monsters" ? `${MONSTERS.length} monsters. Quest and arena fights are left out.`
        : "XP is for one successful action.");
    };
    const words = () => el("input").value.toLowerCase().split(/\s+/).filter(Boolean);
    const row = (key, name, small, right, open, extra) =>
      `<button class="row" data-item="${esc(key)}" aria-expanded="${open}"><b>${esc(name)}<small>${esc(small)}</small></b>`
      + `<i>${esc(right)}</i></button>` + (open ? extra() : "");
    const para = (info) => info ? info.split("|").map((l) => `<p>${esc(l)}</p>`).join("") : "";
    const drawFoes = () => {
      const cat = el(".cat").value, sort = el(".sort").value, w = words();
      const hits = MONSTERS.filter((x) => (!cat || x[2].includes(cat))
        && w.every((q) => (x[0] + " " + x[4]).toLowerCase().includes(q)));
      if (sort === "high") hits.reverse();
      if (sort === "name") hits.sort((a, b) => a[0] < b[0] ? -1 : 1);
      return hits.map((x) => row(x[0], x[0], [x[2].includes("b") ? "boss" : "", x[3] ? "members" : ""].filter(Boolean).join(", "),
        "Lvl " + x[1], x[0] === openItem, () => `<div class="more">${para(x[4])}</div>`)).join("");
    };
    // same level curve as the game
    const levelOf = (xp) => {
      let sum = 0, l = 1;
      while (l < 99) { sum += Math.floor(l + 300 * 2 ** (l / 7)); if (Math.floor(sum / 4) > xp) break; l++; }
      return l;
    };
    const drawSkill = () => {
      const skill = el(".cat").value, [notes, all] = SKILLS[skill], w = words(), xp = save().skills || {};
      const mine = skill.split(", ").map((k) => [k, levelOf(xp[k] || 0)]), level = mine[0][1];
      const can = all.filter((x) => x[0] <= level);
      const best = can.length ? Math.max(...can.map((x) => x[2])) : 0;
      const hits = all.filter((x) => w.every((q) => x.join(" ").toLowerCase().includes(q)));
      if (el(".sort").value === "high") hits.sort((a, b) => b[2] - a[2]);
      return `<div class="more"><p><b>${mine.map(([k, l]) => `Your ${k} level: ${l}`).join("<br>")}</b></p>`
        + notes.map((n) => `<p>${esc(n)}</p>`).join("") + "</div>"
        + hits.map((x) => `<div class="row way${x[0] > level ? " locked" : ""}"><b>${esc(x[1])}`
          + (x[0] <= level && x[2] === best ? "<em>Most XP at your level</em>" : "")
          + (x[3] ? `<small>${esc(x[3])}</small>` : "") + `</b><i>Lvl ${x[0]}<br>${num(x[2])} XP</i></div>`).join("");
    };
    const draw = (keep) => {
      if (tab === "Items") { drawItems(keep); return; }
      const list = el(".list"), top = list.scrollTop;
      el(".coins").textContent = "";
      list.innerHTML = (tab === "Monsters" ? drawFoes() : drawSkill()) || "<p>Nothing matches.</p>";
      list.scrollTop = keep ? top : 0;
    };
    const drawItems = (keep) => {
      const inv = pack(), coins = inv.coins || 0, list = el(".list"), top = list.scrollTop;
      const w = words(), cat = el(".cat").value, sort = el(".sort").value;
      const hits = ITEMS.filter((i) => (!cat || (cat === "own" ? inv[i[0]] : i[2] === cat))
        && w.every((q) => i[0].includes(q)));
      if (sort !== "name") hits.sort((a, b) => sort === "low" ? a[1] - b[1] : b[1] - a[1]);
      el(".coins").textContent = num(coins) + " gp";
      list.innerHTML = hits.map((i) => {
        const have = inv[i[0]] || 0, open = i[0] === openItem;
        return `<button class="row" data-item="${esc(i[0])}" aria-expanded="${open}"><b>${esc(i[0])}`
          + `<small>${[have ? "have " + num(have) : "", i[3] ? "members" : ""].filter(Boolean).join(", ")}</small></b>`
          + `<i>${num(i[1])}</i></button>` + (open ? details(i, have, coins) : "");
      }).join("") || "<p>No items match.</p>";
      list.scrollTop = keep ? top : 0;
    };
    const note = (s) => { el(".say").textContent = s; };
    const showItems = (name) => {
      root.classList.remove("orm"); root.classList.add("ori"); input.blur();
      if (name || !el(".cat").options.length) setTab(name || tab); else draw(true);
    };
    const hideItems = () => { el("input").blur(); root.classList.remove("ori"); repage(); pinSoon(); };
    el("input").addEventListener("input", () => draw());
    el("input").addEventListener("keydown", (e) => { if (e.key === "Enter") e.target.blur(); });
    el(".cat").addEventListener("change", (e) => { chosen[tab] = e.target.value; draw(); });
    el(".sort").addEventListener("change", () => draw());
    el(".tabs").addEventListener("click", (e) => { const n = e.target.dataset.tab; if (n) setTab(n); });
    el(".close").addEventListener("click", hideItems);
    el(".list").addEventListener("click", (e) => {
      const b = e.target.closest("button"); if (!b) return;
      if (b.dataset.item) {
        openItem = openItem === b.dataset.item ? "" : b.dataset.item; draw(true); return;
      }
      if (!atGE()) { drawItems(true); return; }
      const n = Number(b.dataset.n), before = pack()[openItem] || 0, typed = input.value;
      input.value = `ge ${b.dataset.t} ${openItem} ${n}`; click(send); input.value = typed;
      const change = (pack()[openItem] || 0) - before, price = ITEMS.find((i) => i[0] === openItem)[1];
      note(change ? `${change > 0 ? "Bought" : "Sold"} ${num(Math.abs(change))} ${openItem} for ${num(Math.abs(change) * price)}.`
        : "The trade did not go through. Close this list to see why.");
      drawItems(true);
    });
    const itemsBtn = mk("orItemsBtn", "Look Up");
    watch(quick, () => { if (quick.firstChild && quick.lastChild !== itemsBtn) quick.append(itemsBtn); });

    // ---- presses ----
    let ours = false, lastTouch = -1e9;
    const realFocus = input.focus.bind(input);
    // the page focuses its text box after commands, which would open the keyboard
    input.focus = (o) => { if (!on() || document.activeElement === input) realFocus(o); };
    const click = (b) => { follow = true; ours = true; try { b.click(); } finally { ours = false; } pinSoon(); };
    const press = (b) => {
      if (b === menu) { root.classList.toggle("orm"); repage(); return; }
      if (b.classList.contains("orMore")) { page++; repage(); return; }
      if (b.id === "orLoadBtn") { input.value = "y"; click(send); return; }
      if (b.classList.contains("orOff")) return;
      if (b === itemsBtn) { showItems(); return; }
      if (b.dataset.cmd === "ge") { showItems("Items"); return; }
      if (quick.contains(b)) root.classList.remove("orm");
      click(b);
    };
    const REPEAT = /^(attack|spec|chop|mine|fish|pickpocket|steal|pick|agility|collect|milk|shear)\b/;
    const find = (cmd) => [...box.querySelectorAll(".act")].find(b => b.dataset.cmd === cmd);
    const areas = [load, box, nav, quick, bar];
    const buttonAt = (t) => {
      const b = t.closest && t.closest("button");
      return b && areas.some(a => a.contains(b)) ? b : null;
    };
    document.addEventListener("touchstart", (e) => {
      if (!on()) return;
      for (const t of e.changedTouches) {
        const b = buttonAt(t.target);
        if (!b) continue;
        if (e.cancelable) e.preventDefault();
        lastTouch = performance.now();
        const cmd = b.dataset.cmd, node = t.target;
        let timer = 0;
        b.classList.add("orHeld");
        // listen on the touched node: it still gets touchend after a redraw removes it
        const stop = (ev) => {
          if (![...ev.changedTouches].some(x => x.identifier === t.identifier)) return;
          clearTimeout(timer); lastTouch = performance.now(); b.classList.remove("orHeld");
          node.removeEventListener("touchend", stop);
          node.removeEventListener("touchcancel", stop);
          // iOS allows clipboard and file access on finger-up only
          if (b === send && ev.type === "touchend") press(b);
        };
        node.addEventListener("touchend", stop);
        node.addEventListener("touchcancel", stop);
        if (cmd && REPEAT.test(cmd)) {
          const again = () => {
            const live = find(cmd);
            if (!live || !on()) return;
            click(live); timer = setTimeout(again, 220);
          };
          timer = setTimeout(again, 450);
        }
        if (b !== send) press(b);
      }
    }, { passive: false, capture: true });
    // Mouse and keyboard clicks still work. A click that follows a touch is a
    // duplicate of a press already handled above, so drop it.
    document.addEventListener("click", (e) => {
      if (ours || !on()) return;
      const b = buttonAt(e.target);
      if (!b) return;
      e.preventDefault(); e.stopImmediatePropagation();
      if (performance.now() - lastTouch > 700) press(b);
    }, true);

    // ---- terminal: runs once the page has created it ----
    const wire = () => {
      vp = termEl.querySelector(".xterm-viewport");
      const rows = termEl.querySelector(".xterm-rows");
      if (!vp || !rows) { setTimeout(wire, 100); return; }
      const ta = termEl.querySelector("textarea"); if (ta) ta.disabled = true;
      window.dispatchEvent(new Event("resize")); pinSoon();
      vp.addEventListener("scroll", () => requestAnimationFrame(pin));
      let y = 0, t = 0, v = 0, raf = 0;
      const opt = { passive: true, capture: true };
      termEl.addEventListener("touchstart", (e) => {
        if (!on()) return;
        // no mouse events from this touch: the terminal would select text while scrolling
        if (e.cancelable) e.preventDefault();
        if (document.activeElement === input) input.blur();
        cancelAnimationFrame(raf); v = 0; y = e.touches[0].clientY; t = e.timeStamp;
      }, { passive: false, capture: true });
      termEl.addEventListener("touchmove", (e) => {
        const ny = e.touches[0].clientY, dt = Math.max(1, e.timeStamp - t);
        follow = false; v = 0.6 * v + 0.4 * (y - ny) / dt; y = ny; t = e.timeStamp;
      }, opt);
      termEl.addEventListener("touchend", (e) => {
        if (!on() || !v || e.timeStamp - t > 60) { settle(); return; }
        let last = performance.now(), pos = vp.scrollTop;
        const glide = (now) => {
          pos += v * (now - last); v *= Math.exp(-(now - last) / 325); last = now;
          vp.scrollTop = pos;
          if (Math.abs(v) > 0.02) raf = requestAnimationFrame(glide); else settle();
        };
        raf = requestAnimationFrame(glide);
      }, opt);
      termEl.addEventListener("wheel", () => { follow = false; settle(); }, { passive: true });
      // offer a button for the "Load it? (Y/n)" prompt
      const ask = new MutationObserver(() => check());
      const check = () => {
        const playing = getComputedStyle($("statusbar")).display !== "none";
        const lines = rows.textContent;
        load.classList.toggle("on", !playing && /Load it\? \(Y\/n\)\s*$/.test(lines.trimEnd()));
        if (playing) ask.disconnect();
      };
      ask.observe(rows, { childList: true, subtree: true, characterData: true }); check();
      new MutationObserver(check).observe($("statusbar"), { attributes: true });
    };
    wire();

    if (typeof idledeck !== "undefined") {    // passed in by IdleDeck, not a global
      idledeck.addAction("Look Up", () => showItems());
      idledeck.addAction("Toggle Touch Layout", () => {
        root.classList.toggle("ort"); root.classList.remove("orm");
        repage(); window.dispatchEvent(new Event("resize"));
      });
    }
  };

  const ready = () => $("cmdInput") && $("actions") && $("navbar") && document.head
    ? start() : setTimeout(ready, 50);
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", ready); else ready();
})();
