"""Illustration source: Hugging Face image API when configured, otherwise a local procedural fallback.
The app never claims an AI image was generated when the API failed - callers receive a status note."""
import io
import math
import random

import requests
from PIL import Image, ImageDraw, ImageFilter

import config


def _gradient(size, c1, c2):
    import numpy as np
    w, h = size
    t = np.linspace(0, 1, h)[:, None, None]
    arr = (np.array(c1)[None, None, :] * (1 - t) + np.array(c2)[None, None, :] * t)
    arr = np.repeat(arr, w, axis=1).astype("uint8")
    return Image.fromarray(arr, "RGB")


def procedural_illustration(size, colors, seed=0, accent=(120, 160, 255)):
    """Offline artwork: gradient + glowing knowledge-network nodes. Deterministic per seed."""
    rnd = random.Random(seed)
    img = _gradient(size, colors[0], colors[1]).convert("RGBA")
    w, h = size
    glow = Image.new("RGBA", size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    pts = [(rnd.randint(int(w * .05), int(w * .95)), rnd.randint(int(h * .08), int(h * .92))) for _ in range(14)]
    for i, p in enumerate(pts):
        near = sorted(pts, key=lambda q: math.dist(p, q))[1:3]
        for q in near:
            gd.line([p, q], fill=accent + (110,), width=max(2, w // 300))
    for p in pts:
        r = rnd.randint(max(6, w // 90), max(12, w // 40))
        gd.ellipse([p[0] - r * 2, p[1] - r * 2, p[0] + r * 2, p[1] + r * 2], fill=accent + (40,))
        gd.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=accent + (210,))
    glow = glow.filter(ImageFilter.GaussianBlur(1.2))
    return Image.alpha_composite(img, glow).convert("RGB")


def ai_available() -> bool:
    return config.key_set(config.IMAGE_API_KEY)


def generate_illustration(prompt, size=(1024, 576), colors=((15, 20, 60), (70, 40, 130)), seed=0,
                          accent=(120, 160, 255)):
    """Return (PIL.Image, note). note says honestly where the image came from."""
    if not ai_available():
        return (procedural_illustration(size, colors, seed, accent),
                "Local generated artwork (set IMAGE_API_KEY to use an AI image model).")
    try:
        r = requests.post(
            f"https://router.huggingface.co/hf-inference/models/{config.IMAGE_MODEL}",
            headers={"Authorization": f"Bearer {config.IMAGE_API_KEY}"},
            json={"inputs": prompt + ", flat vector educational illustration, no text, no letters"}, timeout=90)
        if r.status_code != 200 or not r.headers.get("content-type", "").startswith("image"):
            raise RuntimeError(f"HTTP {r.status_code}: {r.text[:120]}")
        img = Image.open(io.BytesIO(r.content)).convert("RGB")
        return img, f"AI illustration via {config.IMAGE_MODEL}."
    except Exception as e:
        return (procedural_illustration(size, colors, seed, accent),
                f"Image API failed ({str(e)[:100]}). Used local generated artwork instead.")


def cover_resize(img, size):
    """Resize + center-crop an image to exactly `size`."""
    w, h = size
    s = max(w / img.width, h / img.height)
    img = img.resize((int(img.width * s) + 1, int(img.height * s) + 1), Image.LANCZOS)
    l, t = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((l, t, l + w, t + h))
