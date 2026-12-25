"""Make the MultiCam Black bundles: copies of the game's Gzhel-K and Titan Aramid (MultiCam) bundles with new textures.

Reads only original game bundles. Writes dist/bundles/<key> and dist/bundles.json.

    python tools/build_multicam_black_bundles.py --spt E:\\SPT

Needs: UnityPy, Pillow, numpy, scipy
"""
import argparse

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from UnityPy.helpers.MeshHelper import MeshHandler

import multicam_black as mcb
from bundle import open_original, save_as, write_texture

EQUIPMENT = "assets/content/items/equipment/"
OWN = "assets/content/items/retexture_gear_and_clothing/"
GZHEL = (EQUIPMENT + "armor_gjel/item_equipment_armor_gjel.bundle", OWN + "armor_gjel_multicam_black/item_equipment_armor_gjel_multicam_black.bundle")
TITAN = (
    EQUIPMENT + "helmet_atlant_armor_titan/item_equipment_helmet_atlant_armor_titan_multicam_bp03.bundle",
    OWN + "helmet_atlant_armor_titan_multicam_black/item_equipment_helmet_atlant_armor_titan_multicam_black.bundle",
)
# The coordinates below were read from the textures at 1400 x 1400
VIEW = 1400


def boxes(*rects):
    mask = np.zeros((1024, 1024), bool)
    for rect in rects:
        x0, y0, x1, y1 = (int(round(v * 1024 / VIEW)) for v in rect)
        mask[y0:y1, x0:x1] = True
    return mask


def mesh(env, name):
    m = next(o.read() for o in env.objects if o.type.name == "Mesh" and o.read().m_Name == name)
    h = MeshHandler(m)
    h.process()
    return np.array(h.m_Vertices)[:, :3], np.array(h.m_UV0)[:, :2], np.concatenate([np.array(t) for t in h.get_triangles()])


def gzhel(textures, env):
    a, gloss = textures["armor_gjel_dif"], textures["armor_gjel_gloss"].copy()
    u, v, rng = mcb.lay_on_islands(*mesh(env, GZHEL_MESH), seed=3)
    # Webbing is sewn on, so each row gets its own piece of the print
    for row in [(248, 72, 686, 112), (248, 146, 686, 184), (248, 219, 682, 257), (246, 295, 682, 333), (192, 380, 740, 418), (192, 458, 740, 496),
                (244, 802, 660, 845), (252, 888, 654, 930), (242, 960, 656, 1001), (244, 1034, 656, 1076)]:
        m, offset = boxes(row), rng.uniform(0, mcb.SIZE, 2)
        u[m] += offset[0]
        v[m] += offset[1]
    cloth_print = mcb.sample(mcb.make_print(), u, v)
    light = a[..., :3].mean(2)

    # Plain: belt. Black: buckle, velcro (warmer than the cloth). Kept: the dark lining
    belt = boxes((0, 1316, 1400, 1400), (0, 1150, 342, 1244))
    warm = nd.gaussian_filter(a[..., 0] - a[..., 2], 3) > 0
    hard = boxes((60, 1135, 175, 1250), (330, 645, 590, 705), (590, 675, 745, 740), (905, 900, 1115, 945), (340, 1128, 392, 1240), (518, 1128, 568, 1240),
                 (655, 1108, 915, 1156), (1038, 1108, 1142, 1160), (186, 722, 320, 792), (586, 722, 722, 792))
    hard = nd.gaussian_filter((hard & warm).astype(float), 0.7)
    lining = boxes((940, 8, 1400, 492), (0, 640, 112, 1108)) & (nd.minimum_filter(nd.gaussian_filter(light, 3), 15) < 60)
    lining = nd.gaussian_filter(lining.astype(float), 1)
    cloth_print = np.where(belt[..., None], np.array([36.5, 36.3, 36.2]) * 0.93, cloth_print)
    cloth = (lining < 0.1) & (hard < 0.1) & ~belt & (light > 60) & (light < 140)

    out = cloth_print * np.minimum(light / np.median(light[cloth]), 1.9)[..., None]
    out *= mcb.CLOTH / np.median(out[cloth].mean(1)) * mcb.DARKER
    neutral = light[..., None] * np.array([1, 1, 1.01])
    out = out * (1 - hard[..., None]) + neutral * 0.42 * hard[..., None]
    out = out * (1 - lining[..., None]) + neutral * 0.8 * lining[..., None]
    # Shine of the Strandhogg's cloth: strength in the alpha channel, sharpness in the gloss texture
    alpha = a[..., 3] * 31 / np.median(a[..., 3][cloth])
    gloss[..., :3] *= 63 / np.median(gloss[..., 0][cloth])
    return {"armor_gjel_dif": np.dstack([out, alpha]), "armor_gjel_gloss": gloss}


GZHEL_MESH = "AR_Gjel_lod0"
TITAN_MESH = "item_equipment_helmet_atlant_armor_titan_LOD0"
TITAN_BODY = "item_equipment_helmet_atlant_armor_titan_LOD0_diff_multicam_bp03"
TITAN_RAILS = "item_equipment_helmet_atlant_armor_titan_rail_shroud_LOD0_diff_multicam_bp03"
TITAN_VELCRO = "helmet_crye_airframe_velcro_LOD0_diff_tan"
TITAN_REFLECTION = 0.27  # as the pouches of the Strandhogg, the helmet's own 0.58 is for its light paint
VELCRO = [
    [(790, 170), (1075, 166), (1152, 412), (1088, 432), (1000, 310), (862, 310), (783, 432), (705, 408)],
    [(870, 373), (995, 373), (1017, 430), (1007, 508), (995, 512), (980, 602), (883, 602), (865, 510), (848, 430)],
    [(462, 701), (580, 701), (592, 795), (610, 860), (582, 937), (463, 937), (433, 870), (445, 800)],
    [(137, 832), (232, 808), (280, 922), (277, 955), (322, 1080), (245, 1115), (178, 985), (165, 960)],
    [(812, 810), (907, 835), (880, 960), (867, 990), (795, 1115), (720, 1080), (765, 950), (768, 920)],
    [(292, 1145), (378, 1195), (342, 1290), (300, 1312), (219, 1235)],
    [(746, 1145), (823, 1220), (712, 1312), (664, 1190)],
]


def titan(textures, env):
    # Same brightness on screen as the vest: this material shows 0.7 of the texture
    target = mcb.CLOTH * mcb.DARKER * mcb.DIFFUSE / 0.7

    def black(light, bright):
        value = np.minimum(light, target * 0.95 * (light / bright) ** 0.75)
        return value[..., None] * np.array([1, 1, 1.005])

    def velcro_black(light, power):
        return target * 0.8 * light**power

    a = textures[TITAN_BODY]
    light = a[..., :3].mean(2) + 0.5
    _, _, ids = mcb.uv_islands(*mesh(env, TITAN_MESH))
    areas = np.bincount(ids.ravel())
    areas[0] = 0
    back, front = (ids == i for i in np.argsort(-areas)[:2])  # the two halves of the shell are the largest islands
    shell = back | front
    drawing = Image.new("L", (VIEW, VIEW), 0)
    for polygon in VELCRO:
        ImageDraw.Draw(drawing).polygon(polygon, fill=255)
    velcro = (np.asarray(drawing.resize((1024, 1024))) > 127) & shell
    velcro_wide = nd.binary_dilation(velcro, iterations=5) & shell

    # Painted shadows, without the old camouflage: only what changes slowly
    weight = (shell & ~velcro_wide).astype(float)
    slow = nd.gaussian_filter(light * weight, 28) / np.maximum(nd.gaussian_filter(weight, 28), 1e-4)
    shade = np.zeros_like(light)
    shade[front] = np.clip(slow[front] / np.percentile(slow[front & ~velcro_wide], 70), 0, 1.08)
    shade[back] = np.clip(slow[back] / np.percentile(slow[back & ~velcro_wide], 50), 0.85, 1.05)
    # Fine detail only at the rim and the two screws, elsewhere it would show the old camouflage
    yy, xx = np.mgrid[:1024, :1024]
    keep = np.clip((34 - nd.distance_transform_edt(shell)) / 8, 0, 1)
    for x, y in [(255, 560), (507, 557)]:
        keep = np.maximum(keep, np.clip((17 - np.hypot(xx - x, yy - y)) / 3, 0, 1))
    detail = np.clip((light - nd.median_filter(light, 7)) / np.maximum(slow, 20), -0.18, 0.25) * keep * 0.8
    detail += np.random.default_rng(1).normal(0, 0.03, detail.shape)

    pattern, scale = mcb.make_print(), mcb.PIXELS_PER_METRE / 1768  # the shell has 1768 pixels per metre
    paint = np.where(front[..., None], mcb.sample(pattern, xx * scale + 350, yy * scale + 900), mcb.sample(pattern, xx * scale + 1300, yy * scale + 200))
    paint *= target / np.median(paint[shell].mean(1))
    paint *= (shade * (1 + 0.8 * detail))[..., None]
    patches = velcro_black(np.clip(light / np.median(light[velcro]), 0.5, 1.6), 1)[..., None] * np.ones(3)

    in_shell, in_velcro = (nd.gaussian_filter(m.astype(float), s)[..., None] for m, s in ((shell, 0.7), (velcro_wide, 0.8)))
    body = paint * (1 - in_velcro) + patches * in_velcro
    body = body * in_shell + black(light, 100) * (1 - in_shell)

    b, c = textures[TITAN_RAILS], textures[TITAN_VELCRO]
    rails, loops = b[..., :3].mean(2) + 0.5, c[..., :3].mean(2) + 0.5
    rails = black(rails, np.median(rails[rails > 60]))
    loops = velcro_black(loops / np.median(loops), 1.1)[..., None] * np.array([1, 1, 1.005])
    # Less shine, it was set for light paint
    return {name: np.dstack([rgb, textures[name][..., 3] * 0.7]) for name, rgb in ((TITAN_BODY, body), (TITAN_RAILS, rails), (TITAN_VELCRO, loops))}


# The Strandhogg's cloth material
STRANDHOGG = {
    "floats": {"_Specularness": 1.0, "_Glossness": 0.5},
    "colours": {"_ReflectColor": (0.18, 0.18, 0.18, 0.5), "_DefVals": (0.8, 0.7, 0, 0), "_SpecVals": (1.1, 2.0, 0, 0)},
}
LESS_REFLECTION = {"floats": {}, "colours": {"_ReflectColor": (TITAN_REFLECTION,) * 3 + (0.5,)}}


def build(spt, keys, retexture, material):
    env = open_original(spt, keys[0])
    textures = {o.read().m_Name: np.asarray(o.read().image.convert("RGBA")).astype(float) for o in env.objects if o.type.name == "Texture2D"}
    new = retexture(textures, env)
    done = set()
    for obj in env.objects:
        if obj.type.name == "Texture2D" and obj.read().m_Name in new:
            tex = obj.read()
            write_texture(tex, new[tex.m_Name] / 255)
            done.add(tex.m_Name)
        elif obj.type.name == "Material":
            tree = obj.read_typetree()
            saved = tree["m_SavedProperties"]
            for group, values in (("m_Floats", material["floats"]), ("m_Colors", material["colours"])):
                names = [name for name, _ in saved[group]]
                if not set(values) <= set(names):
                    raise SystemExit(f"{tree['m_Name']} has no {set(values) - set(names)}")
                saved[group] = [(n, (dict(zip("rgba", map(float, values[n]))) if group == "m_Colors" else values[n]) if n in values else v) for n, v in saved[group]]
            obj.save_typetree(tree)
    if done != set(new):
        raise SystemExit(f"not found: {set(new) - done}")
    save_as(env, spt, *keys)
    return new


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spt", default=r"E:\SPT")
    spt = ap.parse_args().spt
    build(spt, GZHEL, gzhel, STRANDHOGG)
    build(spt, TITAN, titan, LESS_REFLECTION)


if __name__ == "__main__":
    main()
