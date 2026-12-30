"""Make bundles from finished textures: copies of game bundles with the PNG files of textures/<key> in place of theirs.

A PNG replaces the texture of the same name. The PNG files were drawn from the original textures by the scripts in
tools/art, with the print of multicam_black.py. Reads only original game bundles. Writes dist/bundles/<key> and
dist/bundles.json.

    python tools/build_texture_bundles.py --spt E:\\SPT [--only <key>]

Needs: UnityPy, Pillow, numpy
"""
import argparse
import glob
import os

import numpy as np
from PIL import Image

from bundle import ROOT, open_original, save_as, write_texture

EQUIPMENT = "assets/content/items/equipment/"
PREFABS = "assets/content/characters/character/prefabs/"
HANDS = "assets/content/hands/"
OWN_GEAR = "assets/content/items/retexture_gear_and_clothing/"
OWN_CLOTHING = "assets/content/characters/retexture_gear_and_clothing/"
OWN_HANDS = "assets/content/hands/retexture_gear_and_clothing/"
IOTV_TEXTURES = "assets/content/characters/character/vest/materials/item_equipment_armor_iotv_texture.bundle"

# How the surface shines. The share of the texture a material shows (_DefVals x) stays, the textures were made for it.
# gloss: wanted median of gloss texture x _Glossness
CLOTH = {"_Specularness": 1.0, "_ReflectColor": 0.18, "_SpecVals": (1.1, 2.0), "fresnel": 0.7, "gloss": 31.5}  # First Spear Strandhogg
TAKEDOWN = {"_Specularness": 1.25, "_Glossness": 1.0, "_ReflectColor": 0.34, "_SpecVals": (1.1, 2.0), "_DefVals": (0.85, 0.7)}  # Hazard 4 Takedown (Black), its complete material
BLACK = {"_Specularness": 1.0, "_Glossness": 0.73, "_ReflectColor": 0.2, "_SpecVals": (1.1, 2.0), "_DefVals": (0.55, 0.7)}  # Oakley Mechanism (Black), its complete material: the standard black
TIGR = {"_Specularness": 1.58, "_Glossness": 1.0, "_ReflectColor": 0.24, "_SpecVals": (1.1, 2.0), "_DefVals": (0.8, 0.7)}  # BEAR TIGR (top), its complete material
TIGR_NEUTRAL = {**TIGR, "reflect_tint": (1.0175, 1.0, 0.9675)}  # the reflected sky of the game's cubemap is blue (linear 40:47:64); a quarter of the full correction (1.07, 1.0, 0.87)
LEGIONNAIRE_MC = {"_Specularness": 1.0, "_Glossness": 1.0, "_ReflectColor": 0.24, "_SpecVals": (1.1, 2.0), "_DefVals": (0.9, 0.7)}  # USEC Legionnaire MC (pants), its complete material
WEDGE = {"_Specularness": 1.4, "_Glossness": 1.0, "_ReflectColor": 0.277, "_SpecVals": (1.1, 2.0), "_DefVals": (0.9, 0.7)}  # Wedge's jacket, its complete material
HELMET = {"_ReflectColor": 0.27}  # less than light paint
CLOTHING = {"_ReflectColor": 0.3}
NOTHING = {}

# key: game bundle, surface, materials that keep their own
PIECES = {
    "osprey_mk4a_p_multicam_black": (EQUIPMENT + "rig_custom_osprey_defence/item_equipment_rig_custom_osprey_defence.bundle", CLOTH, ("tourniquet", "magazine")),
    "6b43_multicam_black": (EQUIPMENT + "armor_6b34/item_equipment_armor_6b34.bundle", CLOTH, ()),
    "6b45_assault_multicam_black": (EQUIPMENT + "armor_6b45/item_equipment_armor_6b45_03.bundle", CLOTH, ()),
    "6b45_multicam_black": (EQUIPMENT + "armor_6b45/item_equipment_armor_6b45.bundle", CLOTH, ()),
    "iotv_gen4_textures_multicam_black": (IOTV_TEXTURES, NOTHING, ()),
    "iotv_gen4_full_multicam_black": (EQUIPMENT + "armor_iotv/item_equipment_armor_iotv.bundle", CLOTH, ()),
    "iotv_gen4_mobility_multicam_black": (EQUIPMENT + "armor_iotv_2/item_equipment_armor_iotv_2.bundle", CLOTH, ()),
    "caiman_multicam_black": (EQUIPMENT + "helmet_galvion_caiman/item_equipment_helmet_galvion_caiman_multicam_bp2.bundle", HELMET, ()),
    "caiman_applique_multicam_black": (EQUIPMENT + "helmet_galvion_applique/item_equipment_helmet_galvion_applique_multicam_bp2.bundle", HELMET, ()),
    "caiman_mandible_multicam_black": (EQUIPMENT + "helmet_galvion_mandible/item_equipment_helmet_galvion_mandible_multicam_bp2.bundle", HELMET, ()),
    "ulach_multicam_black": (EQUIPMENT + "helmet_ulach/item_equipment_helmet_ulach_bp2_green_dot.bundle", HELMET, ()),
    "altyn_cover_multicam_black": (EQUIPMENT + "helmet_altyn_style_cover/item_equipment_helmet_altyn_style_cover_black_bp_04.bundle", HELMET, ()),
    "altyn_shield_multicam_black": (EQUIPMENT + "helmet_altyn_shield/item_equipment_helmet_altyn_shield.bundle", HELMET, ("item_equipment_helmet_altyn_shield_glass",)),
    "blackjack_50_multicam_black": (EQUIPMENT + "backpack_blackjack/item_equipment_backpack_blackjack.bundle", CLOTH, ()),
    "trooper_35_multicam_black": (EQUIPMENT + "backpack_trooper_35/item_equipment_backpack_trooper_35.bundle", CLOTH, ()),
    "6sh118_multicam_black": (EQUIPMENT + "backpack_6sh118/item_equipment_backpack_6sh118.bundle", CLOTH, ()),
    # Plain black: textures, gloss textures and materials like the Mechanism (BLACK) or the Takedown (Black)
    "blackjack_50_black": (EQUIPMENT + "backpack_blackjack/item_equipment_backpack_blackjack.bundle", BLACK, ()),
    "trooper_35_black": (EQUIPMENT + "backpack_trooper_35/item_equipment_backpack_trooper_35.bundle", BLACK, ()),
    "6sh118_black": (EQUIPMENT + "backpack_6sh118/item_equipment_backpack_6sh118.bundle", BLACK, ()),
    "6b45_black": (EQUIPMENT + "armor_6b45/item_equipment_armor_6b45.bundle", BLACK, ()),
    "osprey_mk4a_p_black": (EQUIPMENT + "rig_custom_osprey_defence/item_equipment_rig_custom_osprey_defence.bundle", BLACK, ("tourniquet", "magazine")),
    "stich_defense_mod2_black": (EQUIPMENT + "rig_stich_defence_mod_2/item_equipment_rig_stich_defence_mod_2.bundle", BLACK, ("item_equipment_rig_stich_defence_mod_3_patch",)),
    "cpc_mod1_black": (EQUIPMENT + "rig_arscpc/cr_arscpc.bundle", BLACK, ()),
    "cpc_mod1_multicam_black": (EQUIPMENT + "rig_arscpc/cr_arscpc.bundle", BLACK, ()),  # the black one with the print on its cloth and straps
    # Its shine is in the diffuse texture and very weak, so only the reflection is lowered: to the Strandhogg's and the Zhuk's
    "blackrock_multicam_black": (EQUIPMENT + "rig_blackrock/item_equipment_rig_blackrock.bundle", {"_ReflectColor": 0.18}, ()),
    "blackrock_black": (EQUIPMENT + "rig_blackrock/item_equipment_rig_blackrock.bundle", {"_ReflectColor": 0.44}, ()),
    "fleece_beanie_multicam_black": (EQUIPMENT + "head_fleece/item_equipment_head_fleece.bundle", HELMET, ()),
    "fleece_beanie_black": (EQUIPMENT + "head_fleece/item_equipment_head_fleece.bundle", HELMET, ()),
    "shemagh_1_multicam_black": (EQUIPMENT + "facecover_shemagh/item_equipment_facecover_shemagh.bundle", HELMET, ()),
    "shemagh_1_black": (EQUIPMENT + "facecover_shemagh/item_equipment_facecover_shemagh.bundle", HELMET, ()),
    "shemagh_2_multicam_black": (EQUIPMENT + "facecover_shemagh_02/item_equipment_facecover_shemagh_02.bundle", HELMET, ()),
    "shemagh_2_black": (EQUIPMENT + "facecover_shemagh_02/item_equipment_facecover_shemagh_02.bundle", HELMET, ()),
    "da_bastion_multicam_black": (EQUIPMENT + "helmet_diamond_age_bastion/item_equipment_helmet_diamond_age_bastion.bundle", HELMET, ()),
    # Most of these two looks like the original, so they keep its surface
    "comtac_6_multicam_black": (EQUIPMENT + "headset_comtac_6/item_equipment_headset_comtac_6.bundle", NOTHING, ()),
    "condor_black": (EQUIPMENT + "glasses_npp/item_equipment_glasses_npp.bundle", NOTHING, ()),
    "usec_legionnaire_multicam_black": (PREFABS + "top_usec_clawgear_olive_drab.bundle", CLOTHING, ()),
    "usec_legionnaire_multicam_black_arms": (HANDS + "hands_usec_clawgear/hands_usec_clawgear_olive_drab.skin.bundle", NOTHING, ()),
    "bear_tigr_multicam_black": (PREFABS + "tshirt_bear_tiger.bundle", CLOTHING, ()),
    "bear_tigr_multicam_black_arms": (HANDS + "hands_bear_tiger/hands_bear_tiger.bundle", NOTHING, ()),
    "predator_multicam_black": (PREFABS + "top_boss_blackknight_quest.bundle", NOTHING, ()),  # skin has the same material
    "predator_multicam_black_arms": (HANDS + "hands_boss_blackknight_quest/hands_boss_blackknight_quest.skin.bundle", NOTHING, ()),
    "usec_deadly_frog_black": (PREFABS + "top_usec_deadly_frog.bundle", NOTHING, ()),  # wool keeps the game's surface; darker zippers and an armband like the Predator's
    "usec_deadly_frog_black_arms": (HANDS + "hands_usec_deadly_frog/hands_usec_deadly_frog.skin.bundle", NOTHING, ()),
    "usec_legionnaire_pants_black": (PREFABS + "pants_usec_raider_multicam.bundle", NOTHING, ()),  # plain black, brown toe caps, olive laces
    "wedge_jacket": (PREFABS + "top_boss_wedge.bundle", NOTHING, ()),  # pale fur, black zippers, blue shirt, black gloves
    "wedge_jacket_arms": (HANDS + "hands_wild_bomber/hands_wild_bomber.skin.bundle", WEDGE, ()),  # there are no arms of this jacket: the bomber's, painted like it, with the glove
    "tushonka_jersey_black": (PREFABS + "tshirt_bear_telnik.bundle", NOTHING, ()),  # plain black, three stripes, chest logo, name and 10 on the back
    "tushonka_jersey_black_arms": (HANDS + "hands_bear_telnik/hands_bear_telnik.skin.bundle", NOTHING, ()),
    "bear_senezh_multicam_black": (PREFABS + "pants_bear_sso.bundle", TIGR, ()),  # cloth redrawn like the BEAR TIGR: colour, normal and gloss
    # Cloth redrawn like the BEAR TIGR, plain knee pads, darker belt, pads and boots: colour, normal and gloss
    "champion_lower_multicam_black": (PREFABS + "pants_arena_champion.bundle", TIGR, ()),
    "champion_lower_black": (PREFABS + "pants_arena_champion.bundle", TIGR_NEUTRAL, ()),
    "tactical_shorts": (PREFABS + "pants_bp_bd_shorts.bundle", NOTHING, ()),  # unused in the game; no tattoos, striped socks, clean darker shoes
    "bear_grizzly_thermal": (PREFABS + "tshirt_bear_termo.bundle", NOTHING, ()),  # blue mesh in dark grey, brown dirt cleaned
    "bear_grizzly_thermal_arms": (HANDS + "hands_bear_termo/hands_bear_termo.skin.bundle", NOTHING, ()),
    "usec_standard_multicam_black": (PREFABS + "pants_usec_cryeac.bundle", LEGIONNAIRE_MC, ()),  # cloth redrawn like the USEC Legionnaire MC pants: colour, normal and gloss
}
NAMED = {
    "stich_defense_mod2_black": OWN_GEAR + "rig_stich_defence_mod_2_black/item_equipment_rig_stich_defence_mod_2_black.bundle",  # named before the others
    "gpnvg18_black": OWN_GEAR + "gpnvg18_black/gpnvg18_black.bundle",  # made by build_gpnvg_bundle.py
    "pvs31a_red": OWN_GEAR + "pvs31a_red/pvs31a_red.bundle",  # made by build_pvs31a_bundle.py
}
REPLACED = {"iotv_gen4_full_multicam_black": "iotv_gen4_textures_multicam_black", "iotv_gen4_mobility_multicam_black": "iotv_gen4_textures_multicam_black"}


def own_key(key):
    if key in NAMED:
        return NAMED[key]
    source = PIECES[key][0]
    if source.startswith(HANDS):
        return f"{OWN_HANDS}{key}{'.skin' if source.endswith('.skin.bundle') else ''}.bundle"
    if source.startswith(PREFABS):
        return f"{OWN_CLOTHING}{key}.bundle"
    return f"{OWN_GEAR}{key}/{key}.bundle"


def set_surface(tree, surface, gloss_median):
    """Numbers only go down to the wanted ones, except for CLOTH, BLACK, TAKEDOWN, TIGR and LEGIONNAIRE_MC, which are complete materials."""
    saved = tree["m_SavedProperties"]
    floats, colours = dict(saved["m_Floats"]), dict(saved["m_Colors"])
    exact = "_DefVals" in surface
    reflection = surface["_ReflectColor"] if exact else min(surface["_ReflectColor"], colours["_ReflectColor"]["r"])
    colours["_ReflectColor"].update({c: reflection * t for c, t in zip("rgb", surface.get("reflect_tint", (1.0, 1.0, 1.0)))})
    if "gloss" in surface:
        floats["_Specularness"] = surface["_Specularness"]
        floats["_Glossness"] = min(surface["gloss"] / gloss_median, 2.0)
        colours["_SpecVals"].update(r=surface["_SpecVals"][0], g=surface["_SpecVals"][1])
        colours["_DefVals"]["g"] = surface["fresnel"]
    if exact:
        floats.update({name: surface[name] for name in ("_Specularness", "_Glossness")})
        for name in ("_SpecVals", "_DefVals"):
            colours[name].update(r=surface[name][0], g=surface[name][1])
        colours["_SpecColor"].update(r=1.0, g=1.0, b=1.0)
    saved["m_Floats"], saved["m_Colors"] = list(floats.items()), list(colours.items())


def median_gloss(env, tree):
    """Of the texture's painted part. The IOTV's gloss texture is in its texture bundle."""
    path = dict(tree["m_SavedProperties"]["m_TexEnvs"])["_SpecMap"]["m_Texture"]
    texture = next((o.read() for o in env.objects if path["m_FileID"] == 0 and o.path_id == path["m_PathID"]), None)
    if texture is None:
        return None
    values = np.asarray(texture.image.convert("RGB"))[..., 0]
    return float(np.median(values[values > 4]))


def build(spt, key):
    source, surface, keep = PIECES[key]
    env = open_original(spt, source)
    new = {os.path.basename(p)[: -len(".png")]: p for p in glob.glob(os.path.join(ROOT, "textures", key, "*.png"))}
    if not new and key not in REPLACED:
        raise SystemExit(f"no textures for {key}")
    shared_gloss = None
    if key in REPLACED:
        textures = open_original(spt, IOTV_TEXTURES)
        gloss = next(o.read() for o in textures.objects if o.type.name == "Texture2D" and o.read().m_Name.endswith("_g"))
        shared_gloss = float(np.median(np.asarray(gloss.image.convert("RGB"))[..., 0]))
    done = set()
    for obj in env.objects:
        if obj.type.name == "Texture2D" and obj.read().m_Name in new:
            tex = obj.read()
            pixels = np.asarray(Image.open(new[tex.m_Name]).convert("RGBA")) / 255
            if pixels.shape[1] != tex.m_Width:
                tex.m_Height, tex.m_Width = pixels.shape[:2]
                tex.m_MipCount = int(np.log2(tex.m_Width)) + 1
            write_texture(tex, pixels)
            done.add(tex.m_Name)
        elif obj.type.name == "Material" and surface:
            tree = obj.read_typetree()
            names = {name for name, value in tree["m_SavedProperties"]["m_TexEnvs"] if value["m_Texture"]["m_PathID"]}
            if tree["m_Name"] in keep or "_SpecMap" not in names:
                continue
            set_surface(tree, surface, median_gloss(env, tree) or shared_gloss)
            obj.save_typetree(tree)
    if done != set(new):
        raise SystemExit(f"{key}: not in the bundle: {set(new) - done}")
    save_as(env, spt, source, own_key(key), replaced_dependencies={IOTV_TEXTURES: own_key(REPLACED[key])} if key in REPLACED else None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spt", default=r"E:\SPT")
    ap.add_argument("--only", action="append")
    args = ap.parse_args()
    for key in args.only or PIECES:
        build(args.spt, key)


if __name__ == "__main__":
    main()
