"""Make the BEAR Rifleman-N bundle: a copy of the game's BEAR Rifleman pants with the olive cloth in the black of the
BEAR Classic top and darker boots. Reads only original game bundles.

    python tools/build_rifleman_bundle.py --spt E:\\SPT

Needs: UnityPy, Pillow, numpy, scipy
"""
import argparse

import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter, label, median_filter

import recolor
from bundle import open_original, save_as, write_texture

PREFABS = "assets/content/characters/character/prefabs/"
OLD_KEY = PREFABS + "pants_rt_1.bundle"
NEW_KEY = "assets/content/characters/convenience/pants_rt_1_black_boots.bundle"
TOP_KEY = PREFABS + "tshirt_bear_turtleneck_black.bundle"
LUMA = np.array([0.2126, 0.7152, 0.0722])
DARKEN = 0.95  # The user asked for 5% darker than the top
BOOTS_DARKEN = 0.85  # 15% darker than the original boots
BOOTS = [43, 66, 83]  # Sole edge, sole and upper, numbers from uv_islands

# Areas of the 1024 px texture, as rows and columns
TOP_CLOTH = np.s_[737:972, 61:409]  # Plain cloth on the top's back
DUSTY_KNEE = np.s_[341:455, 438:569]  # Grey dust hides the olive here
DUSTY_SEAT = np.s_[870:961, 22:136]
LABEL = np.s_[188:216, 937:959]  # Small label on the cargo pocket, keeps its colours


def pixels(env, name):
    tex = next(t for t in (o.read() for o in env.objects if o.type.name == "Texture2D") if t.m_Name == name)
    return tex, np.asarray(tex.image.convert("RGBA")).astype(float) / 255


def small_spots(mask, size):
    spots, _ = label(mask)
    return mask & (np.bincount(spots.ravel())[spots] < size)


def cloth_mask(rgb):
    """Olive has much less blue than red and green, the black gear on the same texture does not."""
    light = rgb @ LUMA
    olive = (np.minimum(rgb[..., 0], rgb[..., 1]) - rgb[..., 2]) / np.maximum(light, 0.03)
    mask = np.clip((median_filter(olive, 5) - 0.13) / 0.12, 0, 1) > 0.5
    mask &= ~small_spots(mask, 300)
    mask |= small_spots(~mask, 4500) & (gaussian_filter(mask.astype(float), 30) > 0.8)
    mask[DUSTY_KNEE] = mask[DUSTY_SEAT] = True
    slivers = np.clip((median_filter(olive, 3) - 0.2) / 0.1, 0, 1) * (light > 0.06)  # Olive left between straps and buckles
    mask[LABEL] = slivers[LABEL] = 0
    return np.maximum(gaussian_filter(mask.astype(float), 0.7), slivers)


def blacken(rgba, black):
    rgb = rgba[..., :3]
    light = rgb @ LUMA
    mask = cloth_mask(rgb)
    shade = light / np.median(light[mask > 0.95])
    shade = np.where(shade > 1, 1 + (shade - 1) * 0.7, shade)  # Pale dust and wear stand out more on black
    mask = mask[..., None]
    return np.dstack([rgb * (1 - mask) + shade[..., None] * black * mask, rgba[..., 3]])


def darken_boots(rgba, mesh):
    islands = recolor.uv_islands(mesh, 0)
    # Up to 8 px around a piece belong to the nearest one, so the smaller texture levels show no lighter rim
    distance, nearest = distance_transform_edt(islands == 0, return_indices=True)
    boots = np.isin(islands[tuple(nearest)], BOOTS) & (distance <= 8)
    return np.dstack([rgba[..., :3] * np.where(boots, BOOTS_DARKEN, 1)[..., None], rgba[..., 3]])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spt", default=r"E:\SPT")
    spt = ap.parse_args().spt

    _, top = pixels(open_original(spt, TOP_KEY), "Tshirt_bear_turtleneck_black_d")
    black = np.median(top[TOP_CLOTH].reshape(-1, 4)[:, :3], 0) * DARKEN

    env = open_original(spt, OLD_KEY)
    tex, rgba = pixels(env, "Pants_RT_1_d")
    mesh = next(m for m in (o.read() for o in env.objects if o.type.name == "Mesh") if m.m_Name == "Pants_RT_1_LOD0")
    write_texture(tex, darken_boots(blacken(rgba, black), mesh))
    save_as(env, spt, OLD_KEY, NEW_KEY)


if __name__ == "__main__":
    main()
