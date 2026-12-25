"""Make the BEAR Instructor II bundles: the BEAR Instructor top and its first-person arms with the green sleeves in the grey
of its own T-shirt, gloves 25% darker than that, and the blue of the watch in dark olive drab. Reads only original game bundles.

    python tools/build_instructor_bundles.py --spt E:\\SPT

Needs: UnityPy, Pillow, numpy, scipy
"""
import argparse

import numpy as np
from scipy.ndimage import gaussian_filter, median_filter

from build_rifleman_bundle import LUMA, pixels, small_spots
from build_usec_bundles import paint, pieces, yellowness
from bundle import open_original, save_as, write_texture

TOP = (
    "assets/content/characters/character/prefabs/tshirt_bear_instructor.bundle",
    "assets/content/characters/convenience/tshirt_bear_instructor_grey.bundle",
)
ARMS = (
    "assets/content/hands/hands_bear_instructor/hands_bear_instructor.skin.bundle",
    "assets/content/hands/convenience/hands_bear_instructor_grey.skin.bundle",
)
GLOVES_DARKEN = 0.75
OLIVE_DRAB = np.array([58, 56, 36]) / 255

# Numbers from uv_islands
TOP_SHIRT = [17, 49]  # Short sleeves, right next to the green
TOP_SLEEVES = [18, 91, 108, 228]
TOP_GLOVES = [20, 79, 82, 107, 115, 157, 158, 216, 217, 218, 220, 221, 222, 223, 224, 225, 226, 227, 229, 230, 231]
ARMS_SHIRT = [83]
ARMS_SLEEVES = [30, 43, 91]
ARMS_NO_GLOVES = [11, 21, 26, 79, 70, 71] + ARMS_SHIRT + ARMS_SLEEVES  # Shirt, skin showing through the glove, sleeves


def grey(rgba, islands, filled, shirt, sleeves, gloves):
    rgb = rgba[..., :3]
    light = rgb @ LUMA
    target = np.median(rgb[np.isin(islands, shirt)], 0)

    # The elbow mesh on the same pieces is not green
    size = 5 * rgba.shape[0] // 1024
    green = np.clip((median_filter(yellowness(rgb), size) - 0.1) / 0.06, 0, 1) > 0.5
    green &= ~small_spots(green, 60 * size)  # Dirt on the mesh
    green = gaussian_filter((green & np.isin(filled, sleeves)).astype(float), 0.7) * np.isin(filled, sleeves)
    result = paint(rgba, green, np.median(light[(green > 0.95) & (islands > 0)]), target)
    return paint(result, np.isin(filled, gloves), np.median(light[np.isin(islands, gloves)]), target * GLOVES_DARKEN)


def olive_watch(rgba):
    rgb = rgba[..., :3]
    blue = (rgb[..., 2] - rgb[..., 0]) / np.maximum(rgb[..., 2], 0.04)
    blue = np.clip((blue - 0.3) / 0.2, 0, 1) * (rgb[..., 2] > 0.05)
    return paint(rgba, blue, np.median((rgb @ LUMA)[blue > 0.95]), OLIVE_DRAB)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spt", default=r"E:\SPT")
    spt = ap.parse_args().spt

    env = open_original(spt, TOP[0])
    tex, rgba = pixels(env, "Top_Bear_Instructor_d")
    islands, filled = pieces(env, "Tshirt_bear_Instructor_lod0", 0, rgba.shape[0])
    write_texture(tex, olive_watch(grey(rgba, islands, filled, TOP_SHIRT, TOP_SLEEVES, TOP_GLOVES)))
    save_as(env, spt, *TOP)

    env = open_original(spt, ARMS[0])
    tex, rgba = pixels(env, "Hands_bear_instructor_d")
    islands, filled = pieces(env, "Hands_Bear_Instructor_LP", 0, rgba.shape[0])
    gloves = np.setdiff1d(np.unique(islands), [0] + ARMS_NO_GLOVES)
    write_texture(tex, grey(rgba, islands, filled, ARMS_SHIRT, ARMS_SLEEVES, gloves))
    tex, rgba = pixels(env, "Watch_G-Shock_GA-2000-1A2_d")
    write_texture(tex, olive_watch(rgba))
    save_as(env, spt, *ARMS)


if __name__ == "__main__":
    main()
