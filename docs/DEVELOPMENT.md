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
- Plain black has the cloth colour of the Azimut SS Zhuk chest harness (Black).
- Shemagh 1 has the model of the Shemagh (Green), Shemagh 2 that of the Shemagh (Tan).

| Clothing | Copy of | Look |
|---|---|---|
| BEAR Rifleman-N | BEAR Rifleman (pants) | olive cloth in the black of the BEAR Classic top, 5% darker; boots 15% darker |
| BEAR Instructor II | BEAR Instructor (top) | green sleeves in the grey of its T-shirt, gloves 25% darker than that, blue of the watch in dark olive drab; also on the arms in first person |
| USEC Darkstone | USEC Sandstone (top) | sand cloth in the black of the BEAR Classic top, 32% lighter, buttons and zipper darker; also on the arms in first person |
| USEC K5 | USEC K4 (pants) | grey-blue cloth in the neutral black of BEAR Rifleman-N, brown shoe leather in the black of the toe cap |
| USEC Legionnaire MultiCam Black | USEC Legionnaire Olive (top) | print on the camo, gloves as they were, back of the rolled sleeve dark grey |
| BEAR TIGR MultiCam Black | BEAR TIGR (top) | print on the camo, plain cloth and green glove parts dark grey |
| Predator Upper MultiCam Black | Predator Upper | print on the camo, plain cloth dark grey, right arm strap and left arm map band black |
| BEAR Senezh MultiCam Black | BEAR Senezh (pants) | print on the camo, boots in the black of BEAR Standard |
| USEC Standard MultiCam Black | USEC Standard (pants) | print on the camo, black boots, parts around the knee dark grey, straps, holster and belt in the strap colour of the Titan Aramid |

## Prices that differ from the original

- Gzhel-K: price of the 6B45 body armor (EMR).
- Titan Aramid: offer of the Ops-Core FAST MT Super High Cut helmet (Urban Tan).
- IOTV High Mobility Kit: 316,500 roubles. SPT 5 has a price of 4 billion roubles for the original.
- Altyn helmet cover: price set by hand. Altyn face shield: without the trade for three original face shields.

## Add a piece

1. Either put the finished textures in `textures\<key>\` and add the piece to the table in `tools\build_texture_bundles.py`, or write a `tools\build_..._bundle.py` that recolours the original bundle and saves it under a new key in `assets/content/items/retexture_gear_and_clothing/`.
2. Write its JSON file with `tools\make_item.py`, for example:

       python tools\make_item.py gear --spt C:\SPT --source 66b6295178bbc0200425f995 --key stich_defense_mod2_black --name "Stich Profi Stich Defense mod.2 plate carrier (Black)" --bundle assets/content/items/retexture_gear_and_clothing/rig_stich_defence_mod_2_black/item_equipment_rig_stich_defence_mod_2_black.bundle --replace "MultiCam camouflage version=Black version"

Trader offers are optional: `--copy-offers <loyalty level>` takes those of the original, `--skip-offer <item id>` leaves out the ones that ask for that item, `--trader-offer <trader id>:<loyalty level>:<price>:<RUB|USD|EUR>:<stock>:<buy limit>` writes one by hand. In the file, `cost` lists what the trader asks for and `without` the slots that are empty in that offer. `--flea-price <roubles>` sets the flea price and allows the item on the flea.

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
