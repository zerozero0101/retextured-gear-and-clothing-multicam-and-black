"""Make the USEC Darkstone and USEC K5 bundles. Reads only original game bundles.

USEC Darkstone: the USEC Sandstone top and its first-person arms, sand cloth in the black of the BEAR Classic top
made lighter. Buttons and zipper stay darker.
USEC K5: the USEC K4 pants, grey-blue cloth in the black of BEAR Rifleman-N, coyote leather of the shoes in the
black of their toe cap.

    python tools/build_usec_bundles.py --spt E:\\SPT

Needs: UnityPy, Pillow, numpy, scipy
"""
import argparse

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt, gaussian_filter, median_filter

import recolor
from build_rifleman_bundle import DARKEN, LUMA, TOP_CLOTH, TOP_KEY, pixels
from bundle import open_original, save_as, write_texture

PREFABS = "assets/content/characters/character/prefabs/"
OWN = "assets/content/characters/convenience/"
TOP = (PREFABS + "top_usec_beltstaff.bundle", OWN + "top_usec_beltstaff_black.bundle")
ARMS = (
    "assets/content/hands/hands_usec_beltstaff/hands_usec_beltstaff.skin.bundle",
    "assets/content/hands/convenience/hands_usec_beltstaff_black.skin.bundle",
)
PANTS = (PREFABS + "pants_usec_cereum.bundle", OWN + "pants_usec_cereum_black.bundle")
CLASSIC_ARMS_KEY = "assets/content/hands/bear/hands_bear_turtleneck_black.bundle"
CLASSIC_SLEEVE = np.s_[40:900, 40:480]  # Rows and columns of the 2048 px texture
LIGHTEN = 1.2 * 1.1  # The user asked for 20% lighter than the Classic black, then 10% more

# Sandstone buttons and zipper, in pixels of the 1024 px texture
TOP_BUTTONS = [
    (582, 131), (23, 139), (23, 171), (910, 574), (910, 670), (958, 703), (959, 799), (324, 889), (137, 895), (140, 618),
]
TOP_ZIPPER = np.s_[675:, 234:248]
ARMS_BUTTONS = [69, 125, 142, 153, 141, 192, 205, 213]  # Faces and rims, numbers from uv_islands

# K4, numbers from uv_islands. Buckles, knee pads, plastic parts and brown webbing are not listed and keep their colours
K4_CLOTH = [
    1, 2, 6, 7, 9, 15, 19, 22, 23, 25, 26, 38, 39, 40, 41, 42, 44, 45, 47, 51, 52, 55, 57, 58, 61, 65, 66, 68, 70, 72, 75, 77,
    82, 84, 85, 86, 87, 88, 90, 91, 92, 95, 97, 98, 100, 101, 105, 110, 111, 113, 118, 123, 124, 125, 126,
]
K4_MAIN_CLOTH = [1, 2, 23, 26, 57, 77, 101, 110]
K4_SHOE = 128
# Polygons in pixels of the 1024 px texture
K4_STRAPS = [  # Painted on the trouser legs
    [(64, 310), (138, 302), (140, 294), (270, 268), (276, 312), (222, 330), (160, 337), (64, 338)],
    [(327, 789), (387, 791), (387, 779), (414, 779), (414, 792), (546, 806), (546, 838), (414, 824), (414, 831), (387, 831), (387, 819), (327, 816)],
]
K4_BUTTONS = [(28, 316), (45, 533), (971, 569)]
K4_SHOE_LEATHER = [
    (315, 101), (396, 82), (404, 110), (404, 215), (445, 240), (476, 260), (597, 265), (597, 303), (550, 296), (510, 286),
    (475, 273), (424, 264), (375, 242), (311, 229), (280, 178), (280, 148), (310, 110),
]
K4_TOE_CAP = np.s_[132:190, 271:285]


def polygons(shape, points):
    image = Image.new("L", shape[::-1])
    for polygon in points:
        ImageDraw.Draw(image).polygon(polygon, fill=1)
    return np.asarray(image).astype(bool)


def pieces(env, mesh_name, submesh, size):
    """UV island of every pixel. The bleed between pieces belongs to the nearest one."""
    mesh = next(m for m in (o.read() for o in env.objects if o.type.name == "Mesh") if m.m_Name == mesh_name)
    islands = recolor.uv_islands(mesh, submesh, size)
    nearest = distance_transform_edt(islands == 0, return_distances=False, return_indices=True)
    return islands, islands[tuple(nearest)]


def circles(shape, centres, radius):
    y, x = np.indices(shape)
    return np.any([np.hypot(x - cx, y - cy) <= radius for cx, cy in centres], 0)


def top_trim(filled):
    trim = circles(filled.shape, TOP_BUTTONS, 8)
    trim[TOP_ZIPPER] = True
    return trim


def arms_trim(filled):
    return np.isin(filled, ARMS_BUTTONS)


def paint(rgba, mask, median, black):
    """Give the masked part a new median colour, one for all or one per pixel. Everything keeps its brightness compared to that median."""
    rgb = rgba[..., :3]
    shade = rgb @ LUMA / median
    shade = np.where(shade > 1, 1 + (shade - 1) * 0.7, shade)  # Pale wear stands out more on black
    mask = np.asarray(mask, float)[..., None]
    return np.dstack([rgb * (1 - mask) + shade[..., None] * black * mask, rgba[..., 3]])


def yellowness(rgb):
    return (np.minimum(rgb[..., 0], rgb[..., 1]) - rgb[..., 2]) / np.maximum(rgb @ LUMA, 0.02)


def blacken_sand(rgba, islands, filled, black):
    """Whole pieces, so buttons, zipper and stitches stay as much darker or lighter than the cloth as they were."""
    rgb = rgba[..., :3]
    sand, large = [], []
    for number in np.unique(islands)[1:]:
        inside = islands == number
        median = np.median(rgb[inside], 0)
        # Sand cloth and brown buttons. Skin has far less green, the gloves and the watch are grey or nearly black
        if yellowness(median) >= 0.16 and median @ LUMA > 0.06:
            sand.append(number)
            if inside.mean() > 0.03:
                large.append(number)
    cloth = np.median(rgb[np.isin(islands, large)] @ LUMA)
    sandy_bleed = (islands == 0) & (yellowness(rgb) > 0.2)  # Around the USEC patch, would show in the smaller texture levels
    return paint(rgba, np.isin(filled, sand) | sandy_bleed, cloth, black)


def k5(rgba, islands, filled, black):
    rgb = rgba[..., :3]
    light = rgb @ LUMA
    cloth = np.isin(filled, K4_CLOTH) & ~polygons(light.shape, K4_STRAPS)
    cloth &= ~circles(light.shape, K4_BUTTONS, 7)
    result = paint(rgba, cloth, np.median(light[np.isin(islands, K4_MAIN_CLOTH) & cloth]), black)

    brown = (rgb[..., 0] - rgb[..., 2]) / np.maximum(light, 0.03)
    laces = (rgb[..., 0] > 2.2 * rgb[..., 1]) & (light > 0.03)
    toe_cap = np.median(rgb[K4_TOE_CAP].reshape(-1, 3), 0)
    pale = light > 1.5 * (toe_cap @ LUMA)  # Tan scuffs along the toe cap, less brown than the leather
    leather = np.clip((median_filter(brown, 3) - np.where(pale, 0.1, 0.25)) / np.where(pale, 0.1, 0.3), 0, 1) * ~laces
    leather *= polygons(light.shape, [K4_SHOE_LEATHER]) & (filled == K4_SHOE)
    return paint(result, gaussian_filter(leather, 0.4), np.median(light[leather > 0.9]), toe_cap)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spt", default=r"E:\SPT")
    spt = ap.parse_args().spt

    _, classic = pixels(open_original(spt, TOP_KEY), "Tshirt_bear_turtleneck_black_d")
    classic = np.median(classic[TOP_CLOTH].reshape(-1, 4)[:, :3], 0)
    _, classic_arms = pixels(open_original(spt, CLASSIC_ARMS_KEY), "hands_bear_turtleneck_black_d")
    classic_arms = np.median(classic_arms[CLASSIC_SLEEVE].reshape(-1, 4)[:, :3], 0)

    top = ("Top_USEC_Beltstaff_d", "Top_usec_Beltstaff_base_lod0", blacken_sand)
    arms = ("Hands_USEC_Beltstaff_d", "Hands_USEC_Beltstaff", blacken_sand)
    pants = ("Pants_usec_cereum_d", "Pants_usec_cerium_lod0", k5)
    for (old_key, new_key), (texture, mesh, recolour), black, trim in (
        (TOP, top, classic, top_trim),
        (ARMS, arms, classic_arms, arms_trim),
        (PANTS, pants, classic * DARKEN, None),
    ):
        env = open_original(spt, old_key)
        tex, rgba = pixels(env, texture)
        islands, filled = pieces(env, mesh, 0, rgba.shape[0])
        if trim:
            black = black * np.where(trim(filled), 1, LIGHTEN)[..., None]
        write_texture(tex, recolour(rgba, islands, filled, black))
        save_as(env, spt, old_key, new_key)


if __name__ == "__main__":
    main()
