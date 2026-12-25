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
- Plain black has the cloth colour of the Azimut SS Zhuk chest harness (Black), except for the next five.
- 6B45 body armor, CPC MOD.1, Blackjack 50, Trooper 35 and 6Sh118 in plain black have the cloth colour, shine and material values of the Hazard 4 Takedown sling backpack (Black), 10% darker. The straps of the two vests have the strap colour of the Stich Defense mod.2 (Black), 10% darker. Buckles, rings and other hard parts are darker than the straps.
- The shemaghs exist with the model of the Shemagh (Green), `shemagh_1`, and that of the Shemagh (Tan), `shemagh_2`.
- Peltor ComTac VI: print on the coyote parts only. Condor glasses: only the green parts are black.

| Clothing | Copy of | Look |
|---|---|---|
| BEAR Rifleman-N | BEAR Rifleman (pants) | olive cloth in the black of the BEAR Classic top, 5% darker; boots 15% darker |
| BEAR Instructor II | BEAR Instructor (top) | green sleeves in the grey of its T-shirt, gloves 25% darker than that, blue of the watch in dark olive drab; also on the arms in first person |
| USEC Darkstone | USEC Sandstone (top) | sand cloth in the black of the BEAR Classic top, 32% lighter, buttons and zipper darker; also on the arms in first person |
| USEC K5 | USEC K4 (pants) | grey-blue cloth in the neutral black of BEAR Rifleman-N, brown shoe leather in the black of the toe cap |
| USEC Legionnaire MultiCam Black | USEC Legionnaire Olive (top) | print on the camo, gloves in neutral black without the stains, lighter skin in their holes, back of the rolled sleeve dark grey |
| BEAR TIGR MultiCam Black | BEAR TIGR (top) | print on the camo, plain cloth and green glove parts dark grey, the glove parts 15% darker than the cloth |
| Predator Upper MultiCam Black | Predator Upper | print on the camo, plain cloth dark grey, right arm strap and left arm map band black |
| BEAR Senezh MultiCam Black | BEAR Senezh (pants) | print on the camo, boots in the black of BEAR Standard |
| USEC Standard MultiCam Black | USEC Standard (pants) | print on the camo, black boots, parts around the knee dark grey, straps, holster and belt in the strap colour of the Titan Aramid |

## Prices that differ from the original

- If the original has an offer in roubles and a barter, the copy has only the one in roubles. An offer from Ref doesn't count for this. The Altyn face shield keeps both of its barters.
- CPC MOD.1: Ragman's offer (314,700 roubles) set by hand, next to the original's offer from Ref.
- Gzhel-K: price of the 6B45 body armor (EMR).
- Titan Aramid: offer of the Ops-Core FAST MT Super High Cut helmet (Urban Tan).
- IOTV High Mobility Kit: 316,500 roubles. SPT 5 has a price of 4 billion roubles for the original.
- Altyn helmet cover: price set by hand. Altyn face shield: without the trade for three original face shields.

## Add a piece

1. Either put the finished textures in `textures\<key>\` and add the piece to the table in `tools\build_texture_bundles.py`, or write a `tools\build_..._bundle.py` that recolours the original bundle and saves it under a new key in `assets/content/items/retexture_gear_and_clothing/`.
2. Write its JSON file with `tools\make_item.py`, for example:

       python tools\make_item.py gear --spt C:\SPT --source 66b6295178bbc0200425f995 --key stich_defense_mod2_black --name "Stich Profi Stich Defense mod.2 plate carrier (Black)" --bundle assets/content/items/retexture_gear_and_clothing/rig_stich_defence_mod_2_black/item_equipment_rig_stich_defence_mod_2_black.bundle --replace "MultiCam camouflage version=Black version"

Trader offers are optional: `--copy-offers <loyalty level>` takes those of the original (`original` instead of a number keeps their own levels), `--skip-offer <item id>` leaves out the ones that ask for that item, `--trader-offer <trader id>:<loyalty level>:<price>:<RUB|USD|EUR>:<stock>:<buy limit>` writes one by hand. In the file, `cost` lists what the trader asks for and `without` the slots that are empty in that offer. `--flea-price <roubles>` sets the flea price and allows the item on the flea.

`tools\make_multicam_black_items.py` writes the files of most MultiCam Black pieces.

For clothing, `--suit-offer <trader id>:<player level>:<loyalty level>:<roubles>` or `--copy-suit-offer` writes `traderOffer`.

Ids are made from `--key`. Never change those, profiles store the ids.

## Build

    dotnet build src -c Release
    python tools\build_stich_mod2_bundle.py --spt C:\SPT
    python tools\build_multicam_black_bundles.py --spt C:\SPT
    python tools\build_texture_bundles.py --spt C:\SPT
    python tools\build_rifleman_bundle.py --spt C:\SPT
    python tools\build_usec_bundles.py --spt C:\SPT
    python tools\build_instructor_bundles.py --spt C:\SPT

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
| Atlant Armour Titan Aramid helmet (MultiCam Black) | `6b2df0002a3df03acff39c1c` | Atlant Armour Titan Aramid helmet (MultiCam) |
| BNTI Gzhel-K body armor (MultiCam Black) | `6b2df000fcc0aab835d9ac21` | BNTI Gzhel-K body armor |
| BlackRock chest rig (Black) | `6b2df000f570f5a14afeeb43` | BlackRock chest rig (Gray) |
| BlackRock chest rig (MultiCam Black) | `6b2df0003eb0668d70c5e7b6` | BlackRock chest rig (Gray) |
| CQC Osprey MK4A plate carrier (Protection, MultiCam Black) | `6b2df0007ae8bbd886e8ceb9` | CQC Osprey MK4A plate carrier (Protection, MTP) |
| Diamond Age Bastion helmet (MultiCam Black) | `6b2df0002d45e0c7f364ed32` | Diamond Age Bastion helmet (Black) |
| Galvion Caiman Hybrid Ballistic Applique (MultiCam Black) | `6b2df000158400a2d77bc9b0` | Galvion Caiman Hybrid Ballistic Applique (MultiCam) |
| Galvion Caiman Hybrid Ballistic Mandible Guard (MultiCam Black) | `6b2df00066096a5ecbef1dcd` | Galvion Caiman Hybrid Ballistic Mandible Guard (MultiCam) |
| Galvion Caiman Hybrid helmet (MultiCam Black) | `6b2df000010d7e0cecf383f7` | Galvion Caiman Hybrid helmet (MultiCam) |
| HighCom Striker ULACH IIIA helmet (MultiCam Black) | `6b2df000eedf96527fbb7bf6` | HighCom Striker ULACH IIIA helmet (Green Stripes) |
| IOTV Gen4 body armor (Full Protection Kit, MultiCam Black) | `6b2df00015725b325ffc9e31` | IOTV Gen4 body armor (Full Protection Kit, MultiCam) |
| IOTV Gen4 body armor (High Mobility Kit, MultiCam Black) | `6b2df0003ccb3d816b04e60b` | IOTV Gen4 body armor (High Mobility Kit, MultiCam) |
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
