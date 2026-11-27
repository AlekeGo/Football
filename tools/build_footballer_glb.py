"""Pack the CC0 Quaternius Universal Base Characters (male + hair) into single-file GLBs.

Textures are downscaled so the viewer stays light inside Streamlit.
Usage: python -I tools/build_footballer_glb.py
"""
import io
import json
import os
import struct

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACK = os.path.join(ROOT, "assets", "models", "Universal Base Characters[Standard]")
OUT = os.path.join(ROOT, "assets", "models")
BODY = os.path.join(PACK, "Base Characters", "Godot - UE", "Superhero_Male_FullBody.gltf")
HAIR = os.path.join(PACK, "Hairstyles", "Rigged to Head Bone", "glTF (Godot -Unreal)", "Hair_SimpleParted.gltf")
LIGHT_SKIN = os.path.join(PACK, "Base Characters", "Textures", "T_Superhero_Male_Ligh.png")


def encode(path, size, fmt):
    img = Image.open(path)
    img.thumbnail((size, size), Image.LANCZOS)
    buf = io.BytesIO()
    if fmt == "JPEG":
        img.convert("RGB").save(buf, "JPEG", quality=90)
        return buf.getvalue(), "image/jpeg"
    img.save(buf, "PNG", optimize=True)
    return buf.getvalue(), "image/png"


def pack(gltf_path, out_name, overrides=None, size=1024):
    base = os.path.dirname(gltf_path)
    g = json.load(open(gltf_path, encoding="utf-8"))
    blob = bytearray(open(os.path.join(base, g["buffers"][0]["uri"]), "rb").read())
    for im in g["images"]:
        path = os.path.join(base, im["uri"])
        if overrides and im["uri"] in overrides:
            path = overrides[im["uri"]]
        if not os.path.exists(path):
            path = path.replace("_png.png", ".png")
        name = im["uri"].lower()
        fmt = "PNG" if ("hair" in name or "eye" in name) else "JPEG"
        data, mime = encode(path, size, fmt)
        while len(blob) % 4:
            blob.append(0)
        g["bufferViews"].append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(data)})
        blob += data
        im.pop("uri")
        im["bufferView"] = len(g["bufferViews"]) - 1
        im["mimeType"] = mime
    while len(blob) % 4:
        blob.append(0)
    g["buffers"] = [{"byteLength": len(blob)}]
    js = json.dumps(g, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    total = 12 + 8 + len(js) + 8 + len(blob)
    out = os.path.join(OUT, out_name)
    with open(out, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total))
        f.write(struct.pack("<II", len(js), 0x4E4F534A) + js)
        f.write(struct.pack("<II", len(blob), 0x004E4942) + bytes(blob))
    print(out, round(total / 1e6, 2), "MB")


if __name__ == "__main__":
    pack(BODY, "footballer.glb", overrides={"T_Superhero_Male_Dark.png": LIGHT_SKIN})
    pack(HAIR, "footballer_hair.glb")
