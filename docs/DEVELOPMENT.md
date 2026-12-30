# Development

The mod reads the JSON files in `gear` and `clothing` when the server starts and adds what is in them. It loads before SPT's post-database step, so mods that change items later also change these.

- `src`: the server mod (C#, .NET 10)
- `gear`, `clothing`: one file for each piece
- `tools`: Python scripts that build the bundles and the JSON files

The finished textures and bundles are based on game files, so they are not in the repository. The bundles are in the release zip. `tools\build_texture_bundles.py` expects its textures in `textures\<key>`.

The stats come from the original at the time a file was made and don't follow later changes to it.

## Looks

- MultiCam Black is one drawn print (`tools\multicam_black.py`) with the colours of the game's First Spear Strandhogg plate carrier (MultiCam Black), 10% darker. Webbing, straps, velcro and hard parts are black.
- 6B45 armored rig (Assault): its orange front strap is dark olive drab.
- Plain black on the BlackRock, shemaghs and beanie has the cloth colour of the Azimut SS Zhuk chest harness (Black).
- Plain black on the backpacks and vests (Blackjack 50, Trooper 35, 6Sh118, CPC MOD.1, 6B45, Stich Defense mod.2, Osprey MK4A) has the cloth, straps, shine and material values of the Oakley Mechanism backpack (Black). Folds, wear and stitches are the original's. Buckles are darker than the straps. After that the backpacks were made 20% lighter and the cloth and straps of the vests 15%, without touching the deep shadows and creases. The shade painted on the lower half of the Trooper 35 is evened out.
- Black vests: straps with a warm colour keep it, darker. Buckles have the black of the CPC MOD.1's inner rubber. Magazines, radios and other attached gear keep the original look, except the magazines of the Stich Defense mod.2, which have the colour and shine of those on the original CPC MOD.1.
- CPC MOD.1 in MultiCam Black: the print also covers the straps.
- Velcro patches on the clothing and the helmets are plain, never camo.
- GPNVG-18: the black of the L3Harris PVS-31A, with its white phosphor colour for the image and the glow. The front lenses are new domes with the glass of the Vudu scope's rear lens in other colours. `NoiseIntensity` is 0.015 (original 0.02) and `MaskSize` 1.1 (original 0.99).
- PVS-31A (Red Fiction): the original with its lens paint in red on both sides, the same glass domes on the front lenses in red, and a red light. The image colour is the original's. `NoiseIntensity` is 0.015 (original 0.02) and `MaskSize` 1.435 (original 1.25), which halves the dark edge.
- The shemaghs exist with the model of the Shemagh (Green), `shemagh_1`, and that of the Shemagh (Tan), `shemagh_2`.
- Peltor ComTac VI: smaller print, on the coyote parts only. Condor glasses: only the green parts are black.

| Clothing | Copy of | Look |
|---|---|---|
| Rifleman-N | Rifleman (pants) | olive cloth in the black of the Classic top, 5% darker; boots 15% darker |
| Instructor II | Instructor (top) | green sleeves in the grey of its T-shirt, gloves 25% darker than that, blue of the watch in dark olive drab; also on the arms in first person |
| Darkstone | Sandstone (top) | sand cloth in the black of the Classic top, 32% lighter, buttons and zipper darker; also on the arms in first person |
| K5 | K4 (pants) | grey-blue cloth in the neutral black of Rifleman-N, brown shoe leather in the black of the toe cap |
| Legionnaire MultiCam Black | Legionnaire Olive (top) | print on the camo, plain black velcro, gloves in neutral black without the stains, lighter skin in their holes, back of the rolled sleeve dark grey |
| TIGR MultiCam Black | TIGR (top) | print on the camo, plain cloth and green glove parts dark grey, the glove parts 15% darker than the cloth, grey velcro, dark zipper pull |
| Predator Upper MultiCam Black | Predator Upper | print on the camo, plain cloth dark grey, plain black velcro, right arm strap and left arm map band black |
| Senezh MultiCam Black | Senezh (pants) | print on the camo, with the cloth of the TIGR; black boots |
| Standard MultiCam Black | Standard (pants) | print on the camo, with the cloth of the Legionnaire pants; black boots, parts around the knee dark grey, straps, holster and belt in the strap colour of the Titan Aramid |
| BOSS Jeans | the boss Glukhar's pants | whole model 10% darker; waist and hips reshaped to the player's body, waistband 2.7 cm higher |
| Champion Lower MultiCam Black | Champion Lower | print on the cloth, with the cloth and material values of the TIGR; no signs on the knee pads, belt, knee pads and boots 15% darker |
| Champion Lower Black | Champion Lower | the same in plain black, slightly warmer against the blue of the game's reflections (`reflect_tint`) |
| Tactical Shorts (Clean) | shorts that no trader sells | no tattoos, no blood, cloth in the shade of Instructor II, socks with three black stripes and no print, shoes 30% darker |
| Grizzly Thermal | Grizzly upper | blue mesh in neutral dark grey, no dirt on cloth and gloves, reflections as weak as those of the URON pants |
| URON Thermal | URON pants | neutral grey, the shirt's mesh above the knees and on the back of the waist, darker belt, shine of the shirt, shoes of the SRVV pants made darker (`tools/build_uron_thermal_bundle.py`) |
| Deadly Black Frog | Deadly Frog (jacket) | wool in plain black, pocket and collar lining dark grey, zippers and armband like the map armband of the Predator Upper, undershirt and ring dark olive drab; in first person the wool is darker and less shiny |
| Black Legionnaire | Legionnaire MultiCam (pants) | plain black cloth, holster straps worn like the harness, buckles nearly black, boots black with brown leather, olive laces and matte rubber |
| Tushonka Jersey | Telnik (shirt) | plain black, three white stripes, own logo on the chest, name and number on the back, placed by position on the 3D model; fonts Alfa Slab One and Sofia Sans Condensed (SIL Open Font License) |
| N-2C Aviator Jacket | the boss Wedge's upper | pale fur, matte black zippers, buttons and studs, dark blue shirt and collar, black glove with a suede palm and stitched seams (all painted by position on the 3D model); in first person the arms of `hands_wild_bomber`, painted to match |

## Prices that differ from the original

- If the original has an offer in roubles and a barter, the copy has only the one in roubles. An offer from Ref doesn't count for this. The Altyn face shield keeps both of its barters.
- GPNVG-18: without the original's three barters.
- PVS-31A (Red Fiction): the offers of our GPNVG-18, set by hand. No trader sells the original.
- ULACH: Ragman's offer (209,300 roubles) set by hand, next to the original's offer from Ref.
- Predator Upper: without the standing the original asks for (`--no-standing`).
- Tushonka Jersey: free at loyalty level 1, needs the achievement What Not To Wear. `achievementRequirements` and the empty `itemRequirements` are set by hand in its file.
- N-2C Aviator Jacket: 50,000 dollars at loyalty level 4 and level 42, needs the achievement Who Dares Wins, set by hand in its file.
- CPC MOD.1: Ragman's offer (314,700 roubles) set by hand, next to the original's offer from Ref.
- Gzhel-K: price of the 6B45 body armor (EMR).
- Titan Aramid: offer of the Ops-Core FAST MT Super High Cut helmet (Urban Tan).
- IOTV High Mobility Kit: 316,500 roubles. SPT 5 has a price of 4 billion roubles for the original.
- Altyn helmet cover: price set by hand. Altyn face shield: without the trade for three original face shields.

## Add a piece

1. Either put the finished textures in `textures\<key>\` and add the piece to the table in `tools\build_texture_bundles.py`, or write a `tools\build_..._bundle.py` that recolours the original bundle and saves it under a new key in `assets/content/items/retexture_gear_and_clothing/`.
2. Write its JSON file with `tools\make_item.py`, for example:

       python tools\make_item.py gear --spt C:\SPT --source 66b6295178bbc0200425f995 --key stich_defense_mod2_black --name "Stich Profi Stich Defense mod.2 plate carrier (Black)" --bundle assets/content/items/retexture_gear_and_clothing/rig_stich_defence_mod_2_black/item_equipment_rig_stich_defence_mod_2_black.bundle --replace "MultiCam camouflage version=Black version"

Trader offers are optional: `--copy-offers <loyalty level>` takes those of the original (`original` instead of a number keeps their own levels), `--skip-offer <item id>` leaves out the ones that ask for that item, `--trader-offer <trader id>:<loyalty level>:<price>:<RUB|USD|EUR|GP>:<stock>:<buy limit>` writes one by hand. In the file, `cost` lists what the trader asks for and `without` the slots that are empty in that offer. `--flea-price <roubles>` sets the flea price and allows the item on the flea. `--set <property>=<JSON>` gives the copy another value for a property of the original.

`tools\make_multicam_black_items.py` writes the files of most MultiCam Black pieces.

For clothing, `--suit-offer <trader id>:<player level>:<loyalty level>:<roubles>` or `--copy-suit-offer` writes `traderOffer`. `--no-standing` leaves out the standing of a copied offer. `--model <id>` gives the copy the model of other clothing, for example a boss's, and `--description` another description.

Ids are made from `--key`. Never change those, profiles store the ids.

## Build

Build against the oldest supported server (SPT 5.0.0, the `SptRuntime` path in the project file). A mod built against a newer server does not load on an older one.

    dotnet build src -c Release
    python tools\build_stich_mod2_bundle.py --spt C:\SPT
    python tools\build_multicam_black_bundles.py --spt C:\SPT
    python tools\build_texture_bundles.py --spt C:\SPT
    python tools\build_gpnvg_bundle.py --spt C:\SPT
    python tools\build_pvs31a_bundle.py --spt C:\SPT
    python tools\build_rifleman_bundle.py --spt C:\SPT
    python tools\build_usec_bundles.py --spt C:\SPT
    python tools\build_instructor_bundles.py --spt C:\SPT
    python tools\build_boss_jeans_bundle.py --spt C:\SPT
    python tools\build_uron_thermal_bundle.py --spt C:\SPT

The Python commands need UnityPy, Pillow, numpy and scipy. They write `dist\bundles` and `dist\bundles.json`.

Install: `RetextureGearAndClothing.dll`, `gear`, `clothing`, `bundles` and `bundles.json` go in `SPT_Runtime\user\mods\RetextureGearAndClothing`.

`tools\TestDump` is a helper mod for a test copy of the server. Never install it on the real server.

## Change or remove a piece

There is no config file. Edit or delete the piece's JSON file in `gear` or `clothing` and restart the server. SPT 5 sets items of a missing mod aside in the profile and gives them back if the mod returns, as long as `purgeDisabledModdedContent` in SPT's `core.json` is `false`.

## Item ids

| Item | Id | Copy of |
|---|---|---|
| 6B43 Zabralo-Sh body armor (MultiCam Black) | `6b2df0005b52b27e2ddb4bba` | 6B43 Zabralo-Sh body armor (EMR) |
| 6B45 armored rig (Assault, MultiCam Black) | `6b2df000269b79347756b4b1` | 6B45 armored rig (Assault, EMR) |
| 6B45 body armor (Black) | `6b2df000d24094c6f22f1c28` | 6B45 body armor (EMR) |
| 6B45 body armor (MultiCam Black) | `6b2df00008aecc5860e9f8cd` | 6B45 body armor (EMR) |
| 6Sh118 raid backpack (Black) | `6b2df00019551bbc931b712a` | 6Sh118 raid backpack (EMR) |
| 6Sh118 raid backpack (MultiCam Black) | `6b2df0007ef32c3c50b3cd30` | 6Sh118 raid backpack (EMR) |
| Altyn helmet cover (MultiCam Black) | `6b2df000d30f199b6c289bec` | Altyn helmet cover (Black) |
| Altyn helmet face shield (MultiCam Black) | `6b2df0000f339c21aefb6173` | Altyn helmet face shield |
| Ars Arma CPC MOD.1 plate carrier (Black) | `6b2df000f8dd9a2316249df8` | Ars Arma CPC MOD.1 plate carrier (A-TACS FG) |
| Ars Arma CPC MOD.1 plate carrier (MultiCam Black) | `6b2df0001c6ecc212f91e5bd` | Ars Arma CPC MOD.1 plate carrier (A-TACS FG) |
| Atlant Armour Titan Aramid helmet (MultiCam Black) | `6b2df0002a3df03acff39c1c` | Atlant Armour Titan Aramid helmet (MultiCam) |
| BNTI Gzhel-K body armor (MultiCam Black) | `6b2df000fcc0aab835d9ac21` | BNTI Gzhel-K body armor |
| BlackRock chest rig (Black) | `6b2df000f570f5a14afeeb43` | BlackRock chest rig (Gray) |
| BlackRock chest rig (MultiCam Black) | `6b2df0003eb0668d70c5e7b6` | BlackRock chest rig (Gray) |
| CQC Osprey MK4A plate carrier (Protection, Black) | `6b2df000e38adf7f9403ce80` | CQC Osprey MK4A plate carrier (Protection, MTP) |
| CQC Osprey MK4A plate carrier (Protection, MultiCam Black) | `6b2df0007ae8bbd886e8ceb9` | CQC Osprey MK4A plate carrier (Protection, MTP) |
| Diamond Age Bastion helmet (MultiCam Black) | `6b2df0002d45e0c7f364ed32` | Diamond Age Bastion helmet (Black) |
| Galvion Caiman Hybrid Ballistic Applique (MultiCam Black) | `6b2df000158400a2d77bc9b0` | Galvion Caiman Hybrid Ballistic Applique (MultiCam) |
| Galvion Caiman Hybrid Ballistic Mandible Guard (MultiCam Black) | `6b2df00066096a5ecbef1dcd` | Galvion Caiman Hybrid Ballistic Mandible Guard (MultiCam) |
| Galvion Caiman Hybrid helmet (MultiCam Black) | `6b2df000010d7e0cecf383f7` | Galvion Caiman Hybrid helmet (MultiCam) |
| HighCom Striker ULACH IIIA helmet (MultiCam Black) | `6b2df000eedf96527fbb7bf6` | HighCom Striker ULACH IIIA helmet (Green Stripes) |
| IOTV Gen4 body armor (Full Protection Kit, MultiCam Black) | `6b2df00015725b325ffc9e31` | IOTV Gen4 body armor (Full Protection Kit, MultiCam) |
| IOTV Gen4 body armor (High Mobility Kit, MultiCam Black) | `6b2df0003ccb3d816b04e60b` | IOTV Gen4 body armor (High Mobility Kit, MultiCam) |
| L3Harris GPNVG-18 night vision goggles (Black) | `6b2df000cbc3c1b327aa69f4` | L3Harris GPNVG-18 night vision goggles |
| L3Harris PVS-31A (Red Fiction) | `6b2df00082d4f5899830b24c` | L3Harris PVS-31A night vision goggles |
| Mystery Ranch Blackjack 50 backpack (Black) | `6b2df00058b2cc58b7a23bbb` | Mystery Ranch Blackjack 50 backpack (MultiCam) |
| Mystery Ranch Blackjack 50 backpack (MultiCam Black) | `6b2df0001c33bbbabfc7a170` | Mystery Ranch Blackjack 50 backpack (MultiCam) |
| NPP KlASS Condor glasses (Black) | `6b2df000742133a66519626a` | NPP KlASS Condor glasses |
| Peltor ComTac VI headset (MultiCam Black) | `6b2df0003cc50f55982675c6` | Peltor ComTac VI headset (Coyote Brown) |
| Shemagh (Black) | `6b2df00015bdfba060c1e02b` | Shemagh (Tan) |
| Shemagh (Black) | `6b2df000978b89da822249c1` | Shemagh (Green) |
| Shemagh (MultiCam Black) | `6b2df0001b853ed897d28a11` | Shemagh (Green) |
| Shemagh (MultiCam Black) | `6b2df00040ebd27e5cd61d6c` | Shemagh (Tan) |
| Stich Profi Stich Defense mod.2 plate carrier (Black) | `6b2df00026aaaf44456764b7` | Stich Profi Stich Defense mod.2 plate carrier (MultiCam) |
| Tactical fleece beanie (Black) | `6b2df000cc5f4e818d7aae6a` | Tactical fleece beanie (Tan) |
| Tactical fleece beanie (MultiCam Black) | `6b2df0002837c1155fbfaea1` | Tactical fleece beanie (Tan) |
| Tasmanian Tiger Trooper 35 backpack (Black) | `6b2df000c389a9eb39bd08c2` | Tasmanian Tiger Trooper 35 backpack (Khaki) |
| Tasmanian Tiger Trooper 35 backpack (MultiCam Black) | `6b2df0002e969bb300686d52` | Tasmanian Tiger Trooper 35 backpack (Khaki) |
