"""L3Harris PVS-31A (Red Fiction): the game's goggles with red lenses, coated like those of our GPNVG-18, and a red light.

    python tools/build_pvs31a_bundle.py --spt E:\\SPT

- textures/pvs31a_red/nvg_l3_pvs31a_diff.png is the original's with the lens paint in red. Front and eye side share that paint.
- Two domes in front of the painted front lenses get the red glass, on the near and the far model.
- The light in the tubes and on the wearer's face is red, as strong as the original's.
Reads only original game bundles.
"""
import argparse
import os

import numpy as np
from PIL import Image

from build_gpnvg_bundle import WHITE_PHOSPHOR as SOURCE, Mesh, add_lens_material, by_name, domes, world_matrices
from bundle import ROOT, open_original, save_as, write_texture

KEY = "pvs31a_red"
OWN = f"assets/content/items/retexture_gear_and_clothing/{KEY}/{KEY}.bundle"
TEXTURE = "nvg_l3_pvs31a_diff"
DEVICES = [f"nvg_l3_pvs31a_device_{side}_LOD{lod}" for side in ("01", "02") for lod in (0, 1)]

LENS_PAINT = (0.282, 0.259, 0.391, 0.386)  # uv of the painted lenses, repeated outside 0-1
LENS_COLOURS = {"_MainColor": (1.0, 0.27, 0.18), "_FresnelColor": (0.62, 0.05, 0.10)}
RADIUS = 0.0123  # metres; the tube is 0.012 wide inside, so the edge ends in its wall
LIGHT = {"r": 1.0, "g": 0.06, "b": 0.04}
LAYOUT = np.dtype([("position", "<f4", 3), ("normal", "<f2", 4), ("tangent", "<f2", 4), ("colour", "u1", 4), ("uv", "<f4", 2)])
CHANNELS = {0: (0, 0), 1: (12, 1), 2: (20, 1), 3: (28, 2), 4: (32, 0)}  # channel: offset, format


def front_lens(mesh, front):
    """Centre of the painted front lens."""
    uv = mesh.uv % 1
    inside = ((uv > np.array(LENS_PAINT[:2]) - .001) & (uv < np.array(LENS_PAINT[2:]) + .001)).all(1)
    faces = mesh.triangles[inside[mesh.triangles].all(1)]
    lens = np.unique(faces[mesh.normals[faces].mean(1) @ front > .9])
    points = mesh.vertices[lens]
    if len(lens) != 6 or np.ptp(points @ front) > .0005:
        raise SystemExit(f"expected a flat lens of 6 vertices, found {len(lens)}")
    return (points.min(0) + points.max(0)) / 2


def add_lens(obj, turn):
    """Add the dome to a tube's mesh as its second submesh. The original's vertices stay as they are, byte for byte.

    turn: from the mesh to the goggles, whose front is +z.
    """
    mesh, tree, raw = Mesh(obj), obj.read_typetree(), obj.read()
    data = tree["m_VertexData"]
    used = {i: (c["offset"], c["format"]) for i, c in enumerate(data["m_Channels"]) if c["dimension"]}
    if used != CHANNELS:
        raise SystemExit(f"{tree['m_Name']} has another vertex layout: {used}")
    front = np.array([0., 0., 1.])
    vertices, normals, tangents, light, triangles = domes([(turn @ front_lens(mesh, front @ turn), front)], RADIUS)
    vertices, normals, tangents = vertices @ turn, normals @ turn, tangents @ turn
    facing = lambda v, n, t: np.sign((np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]) * n[t].mean(1)).sum(1).sum())
    if facing(vertices, normals, triangles) != facing(mesh.vertices, mesh.normals, mesh.triangles):
        triangles = triangles[:, ::-1]

    from UnityPy.helpers.ResourceReader import get_resource_data
    stream = raw.m_StreamData
    original = bytes(get_resource_data(stream.path, obj.assets_file, stream.offset, stream.size))
    old = data["m_VertexCount"]
    if len(original) != old * LAYOUT.itemsize:
        raise SystemExit(f"{tree['m_Name']}: {len(original)} bytes for {old} vertices")
    new = np.zeros(len(vertices), LAYOUT)
    new["position"], new["normal"][:, :3], new["tangent"][:, :3], new["tangent"][:, 3] = vertices, normals, tangents, 1
    new["colour"] = 255
    new["colour"][:, :3] = light[:, None]
    data["m_VertexCount"], data["m_DataSize"] = old + len(vertices), original + new.tobytes()
    tree["m_StreamData"].update(offset=0, size=0, path="")

    indices = (triangles + old).ravel().astype("<u2").tobytes()
    first, before = tree["m_SubMeshes"][0], bytes(tree["m_IndexBuffer"])
    tree["m_IndexBuffer"] = type(tree["m_IndexBuffer"])(before + indices)
    low, high = vertices.min(0), vertices.max(0)
    box = {"m_Center": dict(zip("xyz", ((low + high) / 2).tolist())), "m_Extent": dict(zip("xyz", ((high - low) / 2).tolist()))}
    tree["m_SubMeshes"].append({**first, "firstByte": len(before), "indexCount": triangles.size, "firstVertex": old, "vertexCount": len(vertices), "localAABB": box})
    obj.save_typetree(tree)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spt", default=r"E:\SPT")
    spt = ap.parse_args().spt
    env = open_original(spt, SOURCE)
    world = world_matrices(env)
    picture = os.path.join(ROOT, "textures", KEY, TEXTURE + ".png")
    write_texture(by_name(env, "Texture2D", TEXTURE).read(), np.asarray(Image.open(picture).convert("RGBA")) / 255)
    light = by_name(env, "Light")
    tree = light.read_typetree()
    tree["m_Color"].update(LIGHT)
    light.save_typetree(tree)
    for name in DEVICES:
        turn = world[name][:3, :3]
        if np.abs(world[name][:3, 3]).max() > 1e-5 or not np.allclose(turn @ turn.T, np.eye(3), atol=1e-4):
            raise SystemExit(f"{name} is moved or scaled now")
        add_lens(by_name(env, "Mesh", name), turn)
    add_lens_material(env, spt, KEY, DEVICES, LENS_COLOURS)
    save_as(env, spt, SOURCE, OWN)


if __name__ == "__main__":
    main()
