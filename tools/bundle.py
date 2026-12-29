"""Shared by the bundle builders: write textures, and save a changed copy of a game bundle under its own key."""
import hashlib
import json
import os

import numpy as np
import UnityPy
from PIL import Image
from UnityPy.enums import TextureFormat
from UnityPy.export.Texture2DConverter import image_to_texture2d

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")


def windows_folder(spt):
    return os.path.join(spt, "EscapeFromTarkov_Data", "StreamingAssets", "Windows")


def open_original(spt, key):
    return UnityPy.load(os.path.join(windows_folder(spt), *key.split("/")))


def write_texture(tex, pixels):
    """BC7 with all mip levels down to 1x1, from an RGBA array of 0-1.

    Not Texture2D.set_image: it shrinks with Pillow, which multiplies the colours by alpha and rounds them.
    Alpha is gloss here and very low, so that fills the smaller levels with coloured noise.
    """
    data = b""
    for _ in range(tex.m_MipCount):
        h, w = pixels.shape[:2]
        level = (np.clip(pixels, 0, 1) * 255 + 0.5).astype(np.uint8)
        level = np.pad(level, ((0, -h % 4), (0, -w % 4), (0, 0)), "edge")
        encoded, _ = image_to_texture2d(Image.fromarray(level, "RGBA"), TextureFormat.BC7)
        data += encoded
        if h > 1 or w > 1:
            down, across = min(h, 2), min(w, 2)
            pixels = pixels.reshape(h // down, down, w // across, across, 4).mean((1, 3))
    tex.image_data = data
    tex.m_CompleteImageSize = len(data)
    tex.m_TextureFormat = TextureFormat.BC7
    # The pixels are in the asset now, not in the bundle's resource file
    tex.m_StreamData.path = ""
    tex.m_StreamData.offset = tex.m_StreamData.size = 0
    tex.save()


def replace_strings(node, old, new):
    changed = False
    for k, v in list(node.items() if isinstance(node, dict) else enumerate(node)):
        if isinstance(v, str) and old in v:
            node[k] = v.replace(old, new)
            changed = True
        elif isinstance(v, (dict, list)):
            changed |= replace_strings(v, old, new)
    return changed


def internal_name(key):
    return "CAB-" + hashlib.md5(key.encode()).hexdigest()


def save_as(env, spt, old_key, new_key, extra_dependencies=(), replaced_dependencies=None):
    """Write the edited copy to dist/bundles/<new_key> and list it in dist/bundles.json.

    replaced_dependencies: {game bundle key: key of an own copy of it}, so this bundle takes its assets from the copy.
    With an unchanged file name only the folder changes, for every asset in the bundle.
    """
    # Reload: object trees are read from the bundle's bytes, not from the edits above
    env = UnityPy.load(env.file.save(packer="none"))
    bundle = env.file

    # Own bundle key and internal name, so it loads next to the original
    cabs = [n for n in bundle.files if n.startswith("CAB-") and "." not in n]
    if len(cabs) != 1:
        raise SystemExit(f"expected one CAB, found {cabs}")
    old_cab, new_cab = cabs[0], internal_name(new_key)
    renamed = {}
    for name, f in bundle.files.items():
        if hasattr(f, "name"):
            f.name = name.replace(old_cab, new_cab)
        renamed[name.replace(old_cab, new_cab)] = f
    bundle.files = renamed

    replaced_dependencies = replaced_dependencies or {}
    replaced_cabs = {}
    for old_dependency, new_dependency in replaced_dependencies.items():
        (name,) = [n for n in open_original(spt, old_dependency).file.files if n.startswith("CAB-") and "." not in n]
        found = [e for f in bundle.files.values() for e in getattr(f, "externals", []) if name.lower() in e.path.lower()]
        if not found:
            raise SystemExit(f"{old_key} does not use {old_dependency}")
        replaced_cabs[name.lower()] = internal_name(new_dependency).lower()
        for external in found:
            external.path = external.path.replace(name, internal_name(new_dependency)).replace(name.lower(), internal_name(new_dependency).lower())

    old_prefix, new_prefix = old_key[: -len(".bundle")], new_key[: -len(".bundle")]
    if os.path.basename(old_key) == os.path.basename(new_key):
        old_prefix, new_prefix = os.path.dirname(old_key), os.path.dirname(new_key)
    for obj in env.objects:
        if obj.type.name not in ("AssetBundle", "Texture2D", "Mesh", "AudioClip"):
            continue
        tree = obj.read_typetree()
        changed = replace_strings(tree, old_cab, new_cab)
        if obj.type.name == "AssetBundle":
            tree["m_Name"] = tree["m_AssetBundleName"] = new_key
            tree["m_Container"] = [(k.lower().replace(old_prefix, new_prefix), v) for k, v in tree["m_Container"]]
            tree["m_Dependencies"] = [replaced_cabs.get(name, name) for name in tree["m_Dependencies"]]
            changed = True
        if changed:
            obj.save_typetree(tree)

    out = os.path.join(DIST, "bundles", *new_key.split("/"))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "wb") as f:
        f.write(bundle.save(packer="lz4"))

    with open(os.path.join(windows_folder(spt), "Windows.json"), encoding="utf-8-sig") as f:
        dependencies = json.load(f)[old_key]["Dependencies"] + list(extra_dependencies)
    dependencies = [replaced_dependencies.get(key, key) for key in dependencies]
    path = os.path.join(DIST, "bundles.json")
    entries = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            entries = {entry["key"]: entry for entry in json.load(f)["manifest"]}
    entries[new_key] = {"key": new_key, "dependencyKeys": dependencies}
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"manifest": list(entries.values())}, f, indent=2)
    print(f"{out} ({os.path.getsize(out) // 1024} KB), {len(dependencies)} dependencies")
