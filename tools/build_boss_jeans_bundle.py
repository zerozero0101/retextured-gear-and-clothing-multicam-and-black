"""BOSS Jeans: Glukhar's pants, darker, with the waist and hips reshaped to fit the player's body.

    python tools/build_boss_jeans_bundle.py --spt E:\\SPT

Glukhar's waist is wider than the player's and ends lower, so it stands out under the uppers. The legs have the player's
size already. The new waist follows the game's own pants (Ranger Jeans, Standard, Red Team, Senezh, Combat).
"""
import argparse

import numpy as np
from scipy.interpolate import PchipInterpolator

from bundle import open_original, save_as

OLD = "assets/content/characters/character/prefabs/pants_boss_glukhar.bundle"
NEW = "assets/content/characters/convenience/pants_boss_jeans.bundle"

# Height in metres: how much of the original's width and of its depth behind the body's middle stay
HEIGHT = [0.0, 0.80, 0.90, 0.94, 0.97, 1.00, 1.02, 1.07]
WIDTH = [1.0, 1.0, 0.985, 0.965, 0.950, 0.928, 0.925, 0.925]
BACK = [1.0, 1.0, 0.970, 0.955, 0.940, 0.880, 0.848, 0.848]
MIDDLE = -0.02
RAISE = 0.027  # the waistband ends that much higher, from RAISE_FROM up to RAISE_TO
RAISE_FROM, RAISE_TO = 0.86, 1.03
BRIGHTNESS = 0.9
BOUND_FIELDS = ("x", "y", "z")

width = PchipInterpolator(HEIGHT, WIDTH)
back = PchipInterpolator(HEIGHT, BACK)


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def fit(v):
    x, y, z = v.T
    behind = smooth((y - MIDDLE + 0.05) / 0.10)
    depth = 1 + (back(np.clip(z, 0, 1.07)) - 1) * behind
    return np.stack([x * width(np.clip(z, 0, 1.07)), MIDDLE + (y - MIDDLE) * depth, z + RAISE * smooth((z - RAISE_FROM) / (RAISE_TO - RAISE_FROM))], 1)


def jacobian(v, h=1e-4):
    return np.stack([(fit(v + h * axis) - fit(v - h * axis)) / (2 * h) for axis in np.eye(3)], 2)


def unit(v):
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def reshape(mesh):
    """Position, normal and tangent are the first 40 bytes of each vertex in the first stream."""
    count = mesh["m_VertexData"]["m_VertexCount"]
    channels = [(c["stream"], c["offset"], c["format"], c["dimension"]) for c in mesh["m_VertexData"]["m_Channels"][:3]]
    if channels != [(0, 0, 0, 3), (0, 12, 0, 3), (0, 24, 0, 4)] or mesh["m_MeshCompression"]:
        raise SystemExit("the mesh has another layout")
    data = bytearray(mesh["m_VertexData"]["m_DataSize"])
    stream = np.frombuffer(data, np.float32, count * 10).reshape(count, 10)
    v = stream[:, :3].astype(float)
    j = jacobian(v)
    new = fit(v)
    normal = unit(np.einsum("nij,nj->ni", np.linalg.inv(j).transpose(0, 2, 1), stream[:, 3:6].astype(float)))
    tangent = np.einsum("nij,nj->ni", j, stream[:, 6:9].astype(float))
    tangent = unit(tangent - normal * (tangent * normal).sum(1, keepdims=True))
    stream[:, :3], stream[:, 3:6], stream[:, 6:9] = new, normal, tangent
    mesh["m_VertexData"]["m_DataSize"] = bytes(data)

    low, high = new.min(0), new.max(0)
    for boxes in [mesh["m_LocalAABB"]] + [s["localAABB"] for s in mesh["m_SubMeshes"]]:
        boxes["m_Center"] = dict(zip(BOUND_FIELDS, ((low + high) / 2).tolist()))
        boxes["m_Extent"] = dict(zip(BOUND_FIELDS, ((high - low) / 2).tolist()))
    # Room for the raised waistband
    for box in mesh["m_BonesAABB"]:
        for axis in BOUND_FIELDS:
            box["m_Min"][axis] -= RAISE
            box["m_Max"][axis] += RAISE


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--spt", default=r"E:\SPT")
    args = ap.parse_args()
    env = open_original(args.spt, OLD)
    for obj in env.objects:
        if obj.type.name == "Mesh":
            tree = obj.read_typetree()
            reshape(tree)
            obj.save_typetree(tree)
        elif obj.type.name == "Material":
            tree = obj.read_typetree()
            (values,) = [value for name, value in tree["m_SavedProperties"]["m_Colors"] if name == "_DefVals"]
            values["r"] *= BRIGHTNESS**2.2  # share of the colour picture that is shown, in linear light
            obj.save_typetree(tree)
    save_as(env, args.spt, OLD, NEW)
