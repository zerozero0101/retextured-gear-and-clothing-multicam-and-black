"""Make the black Stich Defense mod.2 bundle: a copy of the game's Stich Defense mod.2 (MultiCam) bundle with black cloth.

Reads only the original game bundle. Writes dist/bundles/<key> and dist/bundles.json.

    python tools/build_stich_mod2_bundle.py --spt E:\\SPT

Needs: UnityPy, Pillow, numpy, scipy
"""
import argparse

import numpy as np

import recolor
from bundle import open_original, save_as, write_texture

OLD_KEY = "assets/content/items/equipment/rig_stich_defence_mod_2/item_equipment_rig_stich_defence_mod_2.bundle"
NEW_KEY = "assets/content/items/retexture_gear_and_clothing/rig_stich_defence_mod_2_black/item_equipment_rig_stich_defence_mod_2_black.bundle"
BODY, ATTACHMENTS = "rig_stich_defence_mod_2_d", "rig_stich_defence_mod_2_attachment_d"
MESH = "AR_plate_carrier_stich_defense_mod2_lod0"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spt", default=r"E:\SPT")
    spt = ap.parse_args().spt
    env = open_original(spt, OLD_KEY)

    # Textures
    islands = recolor.uv_islands(next(o.read() for o in env.objects if o.type.name == "Mesh" and o.read().m_Name == MESH))
    done = []
    for obj in env.objects:
        if obj.type.name != "Texture2D":
            continue
        tex = obj.read()
        if tex.m_Name in (BODY, ATTACHMENTS):
            pixels = np.asarray(tex.image.convert("RGBA")).astype(float) / 255
            result = recolor.body(pixels) if tex.m_Name == BODY else recolor.attachments(pixels, islands)
            write_texture(tex, result)
            done.append(tex.m_Name)
    if len(done) != 2:
        raise SystemExit(f"expected two textures, changed {done}")

    save_as(env, spt, OLD_KEY, NEW_KEY)


if __name__ == "__main__":
    main()
