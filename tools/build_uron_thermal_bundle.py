"""BEAR URON Thermal: the URON pants with the shoes of the SRVV pants, and the material of the BEAR Grizzly shirt.

    python tools/build_uron_thermal_bundle.py --spt E:\\SPT

Reads only original game bundles and textures/bear_uron_thermal. Those pictures are twice as wide as the game's: the left
half is the URON's picture, the right half the SRVV's (shoes only). Both pants have the same skeleton and mesh layout, so
the shoes keep their own bone weights; only their collar follows the URON's hem.

Needs: UnityPy, Pillow, numpy
"""
import argparse
import glob
import os

import numpy as np
from PIL import Image

from bundle import ROOT, open_original, save_as, write_texture

PREFABS = "assets/content/characters/character/prefabs/"
OLD = PREFABS + "pants_bear_ops_windshirt.bundle"
SHOES = PREFABS + "pants_bear_triarius.bundle"  # called SRVV in the game
SHIRT = PREFABS + "tshirt_bear_termo.bundle"  # called Grizzly in the game
NEW = "assets/content/characters/retexture_gear_and_clothing/bear_uron_thermal.bundle"
TEXTURES = os.path.join(ROOT, "textures", "bear_uron_thermal")

# The URON's shoe and sole in its picture, in a 1400 pixel grid from the top left
URON_SHOE = [(745, 560), (790, 535), (1062, 555), (1072, 625), (935, 655), (1100, 675), (1200, 735), (1320, 850), (1300, 960), (1150, 1060), (1055, 1075), (1040, 1010), (1100, 900), (1080, 810), (1000, 745), (900, 740), (895, 660), (790, 650)]
URON_SOLE = [(735, 530), (1065, 530), (1065, 650), (735, 650)]
# The collar ends inside the hem (metres)
INSIDE, UP, REACH = 0.0015, 0.004, 0.055
WEIGHT = np.dtype([("weight", "<f4", 4), ("bone", "<u4", 4)])
LAYOUT = [(0, 0, 0, 3), (0, 12, 0, 3), (0, 24, 0, 4), (1, 0, 0, 2), (2, 0, 0, 4), (2, 16, 10, 4)]


def align(n):
    return (n + 15) // 16 * 16


def read_mesh(tree):
    """Vertices (position, normal, tangent), UV, weights and triangles."""
    data = tree["m_VertexData"]
    if [(c["stream"], c["offset"], c["format"], c["dimension"]) for c in data["m_Channels"] if c["dimension"]] != LAYOUT or len(tree["m_SubMeshes"]) != 1 or tree["m_IndexFormat"]:
        raise SystemExit(f"{tree['m_Name']} has another layout")
    n, raw = data["m_VertexCount"], bytes(data["m_DataSize"])
    second = align(n * 40)
    third = align(second + n * 8)
    vertices = np.frombuffer(raw, "<f4", n * 10).reshape(n, 10).copy()
    uv = np.frombuffer(raw, "<f4", n * 2, second).reshape(n, 2).copy()
    weights = np.frombuffer(raw, WEIGHT, n, third).copy()
    return vertices, uv, weights, np.frombuffer(bytes(tree["m_IndexBuffer"]), "<u2").reshape(-1, 3).astype(int)


def write_mesh(tree, vertices, uv, weights, triangles):
    parts = [vertices.astype("<f4").tobytes(), uv.astype("<f4").tobytes(), weights.tobytes()]
    raw = b"".join(p + bytes(align(len(p)) - len(p)) for p in parts[:2]) + parts[2]
    n = len(vertices)
    if n > 65535:
        raise SystemExit("too many vertices")
    tree["m_VertexData"].update(m_VertexCount=n, m_DataSize=raw)
    index = triangles.astype("<u2").tobytes()
    tree["m_IndexBuffer"] = list(index) if isinstance(tree["m_IndexBuffer"], list) else index
    low, high = vertices[:, :3].min(0), vertices[:, :3].max(0)
    box = {"m_Center": dict(zip("xyz", ((low + high) / 2).tolist())), "m_Extent": dict(zip("xyz", ((high - low) / 2).tolist()))}
    tree["m_SubMeshes"][0].update(indexCount=triangles.size, vertexCount=n, localAABB=box)
    tree["m_LocalAABB"] = box


def in_polygon(points, polygon):
    x, y = points.T
    inside = np.zeros(len(points), bool)
    for (x1, y1), (x2, y2) in zip(polygon, polygon[1:] + polygon[:1]):
        if y1 != y2:
            inside ^= ((y1 > y) != (y2 > y)) & (x < (x2 - x1) * (y - y1) / (y2 - y1) + x1)
    return inside


def middles(vertices, uv, triangles):
    u = uv[triangles].mean(1) % 1
    return vertices[triangles, :3].mean(1), u, np.stack([u[:, 0], 1 - u[:, 1]], 1) * 1400


def weld(vertices):
    positions, same = np.unique(vertices[:, :3].round(5), axis=0, return_inverse=True)
    return positions.astype(float), same.ravel()


def open_edges(same, triangles):
    t = same[triangles]
    edges, count = np.unique(np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1), axis=0, return_counts=True)
    return edges[count == 1]


def smooth_normals(positions, same, triangles):
    t = same[triangles]
    face = np.cross(positions[t[:, 1]] - positions[t[:, 0]], positions[t[:, 2]] - positions[t[:, 0]])
    normals = np.zeros_like(positions)
    for corner in range(3):
        np.add.at(normals, t[:, corner], face)
    return normals / (np.linalg.norm(normals, axis=1, keepdims=True) + 1e-12)


def turn(vectors, before, after):
    """Turn each vector like the shortest turn from one direction to the other."""
    axis = np.cross(before, after)
    cos = (before * after).sum(1, keepdims=True)
    return vectors * cos + np.cross(axis, vectors) + axis * (axis * vectors).sum(1, keepdims=True) / (1 + cos)


def dense(weights):
    table = np.zeros((len(weights), 12))
    for i in range(4):
        np.add.at(table, (np.arange(len(weights)), weights["bone"][:, i]), weights["weight"][:, i])
    return table


def sparse(table):
    bones = np.argsort(-table, 1)[:, :4]
    values = np.take_along_axis(table, bones, 1)
    out = np.zeros(len(table), WEIGHT)
    out["weight"], out["bone"] = values / values.sum(1, keepdims=True), np.where(values > 0, bones, 0)
    return out


def fit_shoes(vertices, weights, triangles, hem_from, hem_weights, hem_triangles):
    """Move the shoes' collar onto the hem the old shoes had, fading out below it."""
    hem, hem_same = weld(hem_from)
    hem_edges = open_edges(hem_same, hem_triangles)
    hem_table = np.zeros((len(hem), 12))
    hem_table[hem_same] = dense(hem_weights)
    positions, same = weld(vertices)
    collar_edges = open_edges(same, triangles)
    table = np.zeros((len(positions), 12))
    table[same] = dense(weights)
    moved, new_table = positions.copy(), table.copy()
    used = np.unique(same[triangles])
    for side in (1, -1):
        edges = [e for e in hem_edges if hem[e[0], 0] * side > 0]
        steps = np.linspace(0, 1, 30)[:, None]
        line = np.concatenate([hem[a] + (hem[b] - hem[a]) * steps for a, b in edges])
        line_table = np.concatenate([hem_table[a] + (hem_table[b] - hem_table[a]) * steps for a, b in edges])
        middle = line.mean(0)
        angles = np.arctan2(line[:, 1] - middle[1], line[:, 0] - middle[0])
        collar = np.unique(collar_edges)
        collar = collar[positions[collar, 0] * side > 0]
        shift, bones = [], []
        for i in collar:
            angle = np.arctan2(positions[i, 1] - middle[1], positions[i, 0] - middle[0])
            nearest = np.abs(np.angle(np.exp(1j * (angles - angle)))).argmin()
            goal = line[nearest].copy()
            out = goal[:2] - middle[:2]
            goal[:2] -= out / np.linalg.norm(out) * INSIDE
            goal[2] += UP
            shift.append(goal - positions[i])
            bones.append(line_table[nearest])
        shift, bones = np.array(shift), np.array(bones)
        print(f"  collar moved by {np.linalg.norm(shift, axis=1).max() * 100:.1f} cm at most, {len(collar)} points")
        for i in used[positions[used, 0] * side > 0]:
            distance = np.linalg.norm(positions[collar] - positions[i], axis=1)
            share = max(0.0, 1 - distance.min() / REACH)
            share = share * share * (3 - 2 * share)
            near = 1 / np.maximum(distance, 1e-6) ** 3
            near /= near.sum()
            moved[i] = positions[i] + share * near @ shift
            new_table[i] = (1 - share) * table[i] + share * near @ bones
    before, after = smooth_normals(positions, same, triangles)[same], smooth_normals(moved, same, triangles)[same]
    touched = np.linalg.norm(moved - positions, axis=1)[same] > 1e-6
    result = vertices.astype(float).copy()
    result[touched, :3] = moved[same][touched]
    for part in (slice(3, 6), slice(6, 9)):
        turned = turn(result[touched, part], before[touched], after[touched])
        result[touched, part] = turned / np.linalg.norm(turned, axis=1, keepdims=True)
    new_weights = weights.copy()
    new_weights[touched] = sparse(new_table[same][touched])
    return result, new_weights


def pick(triangles, *arrays):
    used, index = np.unique(triangles, return_inverse=True)
    return (index.reshape(-1, 3), *(a[used] for a in arrays))


def join(pants, shoes):
    vertices, uv, weights, triangles = read_mesh(pants)
    middle, _, picture = middles(vertices, uv, triangles)
    old_shoes = (in_polygon(picture, URON_SHOE) & (middle[:, 2] < 0.16)) | (in_polygon(picture, URON_SOLE) & (middle[:, 2] < 0.05))
    other, other_uv, other_weights, other_triangles = read_mesh(shoes)
    middle, u, _ = middles(other, other_uv, other_triangles)
    new_shoes = (u[:, 0] > 0.525) & (u[:, 1] > 0.825) & (middle[:, 2] < 0.2)
    if pants["m_BoneNameHashes"] != shoes["m_BoneNameHashes"]:
        raise SystemExit("other bones")

    fitted, fitted_weights = fit_shoes(other, other_weights, other_triangles[new_shoes], vertices, weights, triangles[old_shoes])
    # Each picture gets its half of the new one
    uv = np.stack([(uv[:, 0] % 1) / 2, uv[:, 1]], 1)
    other_uv = np.stack([(other_uv[:, 0] % 1) / 2 + 0.5, other_uv[:, 1]], 1)
    t1, v1, u1, w1 = pick(triangles[~old_shoes], vertices, uv, weights)
    t2, v2, u2, w2 = pick(other_triangles[new_shoes], fitted, other_uv, fitted_weights)
    write_mesh(pants, np.concatenate([v1, v2]), np.concatenate([u1, u2]), np.concatenate([w1, w2]), np.concatenate([t1, t2 + len(v1)]))
    for own, others in zip(pants["m_BonesAABB"], shoes["m_BonesAABB"]):
        for axis in "xyz":
            own["m_Min"][axis] = min(own["m_Min"][axis], others["m_Min"][axis]) - UP
            own["m_Max"][axis] = max(own["m_Max"][axis], others["m_Max"][axis]) + UP
    print(f"  {pants['m_Name']}: {old_shoes.sum()} triangles out, {new_shoes.sum()} in, {len(v1) + len(v2)} vertices")


def level(name):
    return name.lower()[-4:]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--spt", default=r"E:\SPT")
    args = ap.parse_args()
    shoes = {level(t["m_Name"]): t for t in (o.read_typetree() for o in open_original(args.spt, SHOES).objects if o.type.name == "Mesh")}
    (shirt,) = [o.read_typetree() for o in open_original(args.spt, SHIRT).objects if o.type.name == "Material"]
    shirt_floats, shirt_colours = (dict(shirt["m_SavedProperties"][k]) for k in ("m_Floats", "m_Colors"))
    new = {os.path.basename(p)[: -len(".png")]: p for p in glob.glob(os.path.join(TEXTURES, "*.png"))}
    env = open_original(args.spt, OLD)
    done = set()
    for obj in env.objects:
        if obj.type.name == "Mesh":
            tree = obj.read_typetree()
            join(tree, shoes[level(tree["m_Name"])])
            obj.save_typetree(tree)
        elif obj.type.name == "Texture2D":
            tex = obj.read()
            pixels = np.asarray(Image.open(new[tex.m_Name]).convert("RGBA")) / 255
            tex.m_Height, tex.m_Width = pixels.shape[:2]
            tex.m_MipCount = int(np.log2(max(pixels.shape[:2]))) + 1
            write_texture(tex, pixels)
            done.add(tex.m_Name)
        elif obj.type.name == "Material":
            tree = obj.read_typetree()
            saved = tree["m_SavedProperties"]
            floats, colours = dict(saved["m_Floats"]), dict(saved["m_Colors"])
            floats.update({k: shirt_floats[k] for k in ("_Specularness", "_Glossness")})
            colours.update({k: shirt_colours[k] for k in ("_ReflectColor", "_SpecColor", "_SpecVals", "_DefVals")})
            saved["m_Floats"], saved["m_Colors"] = list(floats.items()), list(colours.items())
            obj.save_typetree(tree)
    if done != set(new) or len(done) != 3:
        raise SystemExit(f"textures: {done} of {set(new)}")
    save_as(env, args.spt, OLD, NEW)
