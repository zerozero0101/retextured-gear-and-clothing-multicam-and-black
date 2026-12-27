"""GPNVG-18 (Black): the game's goggles with our textures, white phosphor light, and coated front lenses.

    python tools/build_gpnvg_bundle.py --spt E:\\SPT

- textures/gpnvg18_black/*.png replace the textures of the same name, the materials shine like the PVS-31A's.
- The light in the tubes and on the wearer's face gets the colour of the PVS-31A, which is white phosphor.
- The original's front lenses are flat paint. Four domes in front of them get a copy of the Vudu's rear glass: its shader
  and material, in other colours. They are a second submesh of the eye side glass, which moves with the tubes.
Reads only original game bundles.
"""
import argparse
import copy
import glob
import os

import numpy as np
from PIL import Image

from bundle import ROOT, open_original, save_as, write_texture

KEY = "gpnvg18_black"
NVG = "assets/content/items/equipment/customizable/"
SOURCE = NVG + "gpnvg/nvg_l3_gpnvg-18_anvis.bundle"
WHITE_PHOSPHOR = NVG + "nvg_l3_pvs31a/nvg_l3_pvs31a.bundle"
VUDU = "assets/content/items/mods/scopes/scope_30mm_eotech_vudu_1_6x24.bundle"
OWN = f"assets/content/items/retexture_gear_and_clothing/{KEY}/{KEY}.bundle"

BODY = "nvg_l3_gpnvg-18_anvis_LOD0"
GLASS = "Object005"
LENS_PAINT = (0.131, 0.45, 0.212, 0.524)  # uv of the painted front lens, all four use it
SHADER_ID, LENS_ID = 7401180001800180001, 7401180001800180002

# Main colour tints the reflection (seen from the front), fresnel colour is added towards the edge
LENS_COLOURS = {"_MainColor": (0.15, 0.27, 0.85), "_FresnelColor": (0.20, 0.12, 0.52)}
RADIUS, EDGE, APEX = 0.0129, 0.0012, 0.0046  # metres; edge and apex above the painted lens, below the rim (0.0059)
RINGS = (0.3, 0.55, 0.75, 0.9, 1.0)
SEGMENTS, TILT = 24, 52  # degrees the normals lean outwards at the edge: more than the dome's, for a rounder reflection
BLACK_STRAP = {"_Specularness": 0.7, "_Glossness": 0.6, "_ReflectColor": 0.15}


def by_name(env, kind, name=None):
    return next(o for o in env.objects if o.type.name == kind and (name is None or o.peek_name() == name))


def world_matrices(env):
    trees = {o.path_id: o.read_typetree() for o in env.objects if o.type.name == "Transform"}

    def matrix(path_id):
        t = trees[path_id]
        x, y, z, w = (t["m_LocalRotation"][k] for k in "xyzw")
        rotation = np.array([
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
        ])
        m = np.eye(4)
        m[:3, :3] = rotation * [t["m_LocalScale"][k] for k in "xyz"]
        m[:3, 3] = [t["m_LocalPosition"][k] for k in "xyz"]
        parent = t["m_Father"]["m_PathID"]
        return matrix(parent) @ m if parent in trees else m

    names = {o.path_id: o.peek_name() for o in env.objects if o.type.name == "GameObject"}
    return {names[t["m_GameObject"]["m_PathID"]]: matrix(i) for i, t in trees.items()}


def lens_axes(mesh, world):
    """Apex and direction of the four painted lenses, in world space."""
    vertices = (np.c_[mesh.vertices, np.ones(len(mesh.vertices))] @ world.T)[:, :3]
    uv = mesh.uv
    inside = (uv[:, 0] > LENS_PAINT[0] - .001) & (uv[:, 1] > LENS_PAINT[1] - .001) & (uv[:, 0] < LENS_PAINT[2] + .001) & (uv[:, 1] < LENS_PAINT[3] + .001)
    triangles = mesh.triangles[inside[mesh.triangles].all(1)]
    groups = []
    for triangle in triangles:
        touching = [g for g in groups if g & set(triangle.tolist())]
        groups = [g for g in groups if g not in touching] + [set(triangle.tolist()).union(*touching)]
    if [len(g) for g in groups] != [7] * 4:
        raise SystemExit(f"expected four lenses of 7 vertices, found {[len(g) for g in groups]}")
    axes = []
    for group in groups:
        own = triangles[[t[0] in group for t in triangles]]
        direction = np.cross(vertices[own[:, 1]] - vertices[own[:, 0]], vertices[own[:, 2]] - vertices[own[:, 0]]).sum(0)
        direction /= np.linalg.norm(direction)
        centre = next(i for i in group if (own == i).any(1).all())
        points = vertices[list(group)]
        base = vertices[centre] - direction * ((vertices[centre] - points) @ direction).max()
        axes.append((base, direction * np.sign(direction[2])))  # the front is +z
    return axes


def domes(axes, radius=RADIUS):
    """Vertices, normals, tangents, brightness (black at the edge, as on the Vudu) and triangles of all lenses, in world space."""
    vertices, normals, tangents, light, triangles = [], [], [], [], []
    for base, axis in axes:
        side = np.cross(axis, [0, 1, 0])
        side /= np.linalg.norm(side)
        up = np.cross(axis, side)
        first = len(vertices)
        for ring in (0,) + RINGS:
            for i in range(SEGMENTS if ring else 1):
                a = 2 * np.pi * i / SEGMENTS
                out = side * np.cos(a) + up * np.sin(a)
                tilt = np.radians(TILT) * ring ** 1.2
                vertices.append(base + out * radius * ring + axis * (EDGE + (APEX - EDGE) * (1 - ring ** 2)))
                normals.append(axis * np.cos(tilt) + out * np.sin(tilt))
                tangents.append(side)
                light.append(0 if ring == 1 else 255)
        ring_start = lambda r: first + 1 + (r - 1) * SEGMENTS
        for i in range(SEGMENTS):
            j = (i + 1) % SEGMENTS
            triangles.append((first, ring_start(1) + i, ring_start(1) + j))
            for r in range(1, len(RINGS)):
                a, b, c, d = ring_start(r) + i, ring_start(r) + j, ring_start(r + 1) + i, ring_start(r + 1) + j
                triangles += [(a, c, d), (a, d, b)]
    return np.array(vertices), np.array(normals), np.array(tangents), np.array(light), np.array(triangles)


class Mesh:
    def __init__(self, obj):
        from UnityPy.helpers.MeshHelper import MeshHandler
        handler = MeshHandler(obj.read())
        handler.process()
        self.vertices = np.array(handler.m_Vertices)[:, :3]
        self.uv = np.array(handler.m_UV0)[:, :2]
        self.normals = np.array(handler.m_Normals)[:, :3]
        self.tangents = np.array(handler.m_Tangents)
        self.submeshes = [np.array(t).reshape(-1, 3) for t in handler.get_triangles()]
        self.triangles = self.submeshes[0]


def add_lenses(env):
    """Put the domes into the glass mesh as its second submesh."""
    obj = next(o for o in env.objects if o.type.name == "Mesh" and o.peek_name() == GLASS)
    body = Mesh(next(o for o in env.objects if o.type.name == "Mesh" and o.peek_name() == BODY))
    glass, tree, world = Mesh(obj), obj.read_typetree(), world_matrices(env)
    vertices, normals, tangents, light, triangles = domes(lens_axes(body, world[BODY]))

    to_local = np.linalg.inv(world[GLASS])
    vertices = (np.c_[vertices, np.ones(len(vertices))] @ to_local.T)[:, :3]
    turn = to_local[:3, :3] / np.cbrt(abs(np.linalg.det(to_local[:3, :3])))
    normals, tangents = normals @ turn.T, tangents @ turn.T
    # Same side out as the original's triangles
    facing = lambda v, n, t: np.sign((np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]) * n[t].mean(1)).sum(1).sum())
    if facing(vertices, normals, triangles) != facing(glass.vertices, glass.normals, glass.triangles):
        triangles = triangles[:, ::-1]

    old = len(glass.vertices)
    count = old + len(vertices)
    layout = np.dtype([("position", "<f4", 3), ("normal", "<f4", 3), ("tangent", "<f4", 4), ("colour", "u1", 4), ("uv", "<f4", 2)])
    buffer = np.zeros(count, layout)
    buffer["position"] = np.r_[glass.vertices, vertices]
    buffer["normal"] = np.r_[glass.normals, normals]
    buffer["tangent"] = np.r_[glass.tangents, np.c_[tangents, np.ones(len(tangents))]]
    buffer["colour"] = 255
    buffer["colour"][old:, :3] = light[:, None]
    buffer["uv"][:old] = glass.uv
    data = tree["m_VertexData"]
    for channel, (offset, kind, dimension) in {0: (0, 0, 3), 1: (12, 0, 3), 2: (24, 0, 4), 3: (40, 2, 4), 4: (44, 0, 2)}.items():
        data["m_Channels"][channel] = {"stream": 0, "offset": offset, "format": kind, "dimension": dimension}
    data["m_VertexCount"], data["m_DataSize"] = count, buffer.tobytes()

    indices = np.r_[np.frombuffer(bytes(tree["m_IndexBuffer"]), "<u2"), (triangles + old).ravel().astype("<u2")]
    tree["m_IndexBuffer"] = type(tree["m_IndexBuffer"])(indices.astype("<u2").tobytes())

    def box(points):
        low, high = points.min(0), points.max(0)
        return {"m_Center": dict(zip("xyz", ((low + high) / 2).tolist())), "m_Extent": dict(zip("xyz", ((high - low) / 2).tolist()))}

    first = tree["m_SubMeshes"][0]
    tree["m_SubMeshes"].append({**first, "firstByte": first["indexCount"] * 2, "indexCount": triangles.size, "firstVertex": old, "vertexCount": len(vertices), "localAABB": box(vertices)})
    tree["m_LocalAABB"] = box(buffer["position"].astype(float))
    obj.save_typetree(tree)


def add_object(env, original, path_id, data):
    """A new object of the original's type, which may come from another bundle."""
    file = next(f for f in env.file.files.values() if hasattr(f, "objects"))
    types = [t.class_id for t in file.types]
    if original.class_id not in types:
        file.types.append(copy.copy(original.serialized_type))
        types.append(original.class_id)
    if path_id in file.objects:
        raise SystemExit(f"{path_id} is taken")
    new = copy.copy(original)
    new.assets_file, new.path_id, new.type_id = file, path_id, types.index(original.class_id)
    new.serialized_type = file.types[new.type_id]
    new.set_raw_data(data)
    file.objects[path_id] = new
    return new


def add_lens_material(env, spt, key=KEY, renderers=(GLASS,), colours=LENS_COLOURS):
    """A copy of the Vudu's glass as the second material of these renderers."""
    vudu = open_original(spt, VUDU)
    shader = by_name(vudu, "Shader")
    add_object(env, shader, SHADER_ID, shader.get_raw_data())
    material = next(o for o in vudu.objects if o.type.name == "Material" and o.peek_name().endswith("glass_LOD0"))
    tree = material.read_typetree()
    tree["m_Name"] = f"{key}_front_lens"
    if tree["m_Shader"] != {"m_FileID": 0, "m_PathID": shader.path_id}:
        raise SystemExit("the Vudu's glass has another shader now")
    tree["m_Shader"] = {"m_FileID": 0, "m_PathID": SHADER_ID}
    # The reflection picture is in the game's cube map bundle, which both bundles use
    there, here = (next(f for f in e.file.files.values() if hasattr(f, "externals")).externals for e in (vudu, env))
    for _, value in tree["m_SavedProperties"]["m_TexEnvs"]:
        if value["m_Texture"]["m_PathID"]:
            wanted = there[value["m_Texture"]["m_FileID"] - 1].path
            value["m_Texture"]["m_FileID"] = [e.path for e in here].index(wanted) + 1
    for name, value in tree["m_SavedProperties"]["m_Colors"]:
        if name in colours:
            value.update(zip("rgb", colours[name]))
    own = next(o for o in env.objects if o.type.name == "Material")
    add_object(env, own, LENS_ID, b"").save_typetree(tree)

    game_objects = [o.path_id for o in env.objects if o.type.name == "GameObject" and o.peek_name() in renderers]
    for obj in env.objects:
        if obj.type.name == "MeshRenderer":
            renderer = obj.read_typetree()
            if renderer["m_GameObject"]["m_PathID"] in game_objects:
                renderer["m_Materials"].append({"m_FileID": 0, "m_PathID": LENS_ID})
                obj.save_typetree(renderer)
        elif obj.type.name == "AssetBundle":
            bundle = obj.read_typetree()
            bundle["m_PreloadTable"] += [{"m_FileID": 0, "m_PathID": i} for i in (SHADER_ID, LENS_ID)]
            ((_, prefab),) = bundle["m_Container"]
            prefab["preloadSize"] += 2
            obj.save_typetree(bundle)


def set_numbers(tree, source):
    """Take the PVS-31A's surface."""
    saved, wanted = tree["m_SavedProperties"], source["m_SavedProperties"]
    floats, colours = dict(wanted["m_Floats"]), dict(wanted["m_Colors"])
    saved["m_Floats"] = [(k, floats[k] if k in ("_Specularness", "_Glossness") else v) for k, v in saved["m_Floats"]]
    saved["m_Colors"] = [(k, colours[k] if k in ("_Color", "_DefVals", "_ReflectColor", "_SpecColor", "_SpecVals") else v) for k, v in saved["m_Colors"]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spt", default=r"E:\SPT")
    spt = ap.parse_args().spt
    env, white = open_original(spt, SOURCE), open_original(spt, WHITE_PHOSPHOR)
    surface, light = by_name(white, "Material").read_typetree(), by_name(white, "Light").read_typetree()

    new = {os.path.basename(p)[: -len(".png")]: p for p in glob.glob(os.path.join(ROOT, "textures", KEY, "*.png"))}
    for obj in env.objects:
        if obj.type.name == "Texture2D" and obj.peek_name() in new:
            write_texture(obj.read(), np.asarray(Image.open(new.pop(obj.peek_name())).convert("RGBA")) / 255)
        elif obj.type.name == "Material" and "gpnvg" in obj.peek_name():
            tree = obj.read_typetree()
            set_numbers(tree, copy.deepcopy(surface))
            if "tape" in tree["m_Name"]:  # white strap, now black cloth
                saved = tree["m_SavedProperties"]
                saved["m_Floats"] = [(k, BLACK_STRAP.get(k, v)) for k, v in saved["m_Floats"]]
                dict(saved["m_Colors"])["_ReflectColor"].update(dict.fromkeys("rgb", BLACK_STRAP["_ReflectColor"]))
            obj.save_typetree(tree)
        elif obj.type.name == "Light":
            tree = obj.read_typetree()
            tree["m_Color"] = light["m_Color"]
            obj.save_typetree(tree)
    if new:
        raise SystemExit(f"not in the bundle: {set(new)}")
    add_lenses(env)
    add_lens_material(env, spt)
    save_as(env, spt, SOURCE, OWN)


if __name__ == "__main__":
    main()
