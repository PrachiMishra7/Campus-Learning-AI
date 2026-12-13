"""Render the trailer MP4 with Pillow frames + MoviePy (no paid video API needed)."""
import glob
import numpy as np
from PIL import Image, ImageDraw

import config
from services import image_service
from utils.helpers import get_font, wrap_text

W, H, FPS, TR = 1280, 720, 24, 0.6
STYLES = {
    "Cinematic Academic": dict(bg=((10, 14, 40), (70, 30, 110)), accent=(240, 190, 90), text=(250, 248, 240), ov=((0, 0, 0), .42), letterbox=True, lower=False, grid=False),
    "Futuristic Technology": dict(bg=((4, 8, 28), (30, 6, 70)), accent=(0, 230, 255), text=(235, 250, 255), ov=((0, 0, 0), .5), letterbox=False, lower=False, grid=True),
    "Minimal Educational": dict(bg=((240, 244, 255), (205, 216, 248)), accent=(90, 70, 220), text=(25, 25, 60), ov=((255, 255, 255), .55), letterbox=False, lower=False, grid=False),
    "Documentary Style": dict(bg=((40, 40, 44), (96, 84, 72)), accent=(232, 200, 150), text=(255, 255, 255), ov=((0, 0, 0), .38), letterbox=False, lower=True, grid=False),
}


def _scene_bg(sc, st, idx):
    art, note = image_service.generate_illustration(sc.get("visual_description", "education"), (int(W * 1.15), int(H * 1.15)),
                                                    st["bg"], seed=idx * 7 + 3, accent=st["accent"])
    art = image_service.cover_resize(art, (int(W * 1.15), int(H * 1.15))).convert("RGBA")
    art = Image.alpha_composite(art, Image.new("RGBA", art.size, st["ov"][0] + (int(255 * st["ov"][1]),)))
    if st["grid"]:
        d = ImageDraw.Draw(art)
        for x in range(0, art.width, 64):
            d.line([(x, 0), (x, art.height)], fill=st["accent"] + (28,), width=1)
        for y in range(0, art.height, 64):
            d.line([(0, y), (art.width, y)], fill=st["accent"] + (28,), width=1)
    return art.convert("RGB"), note


def _text_layer(sc, st, i, n, title_scene):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    fh = get_font(78 if title_scene else 60, True)
    fc = get_font(34)
    hl = wrap_text(sc.get("text", ""), fh, W - 220)[:3]
    cl = wrap_text(sc.get("caption", ""), fc, W - 260)[:3]
    hh, ch = len(hl) * (92 if title_scene else 72), len(cl) * 46
    block = hh + ch + 30
    y = H - block - 120 if st["lower"] else (H - block) // 2
    if st["lower"]:
        d.rectangle([0, y - 28, W, y + block + 24], fill=(0, 0, 0, 150))
        d.rectangle([90, y - 28, 100, y + block + 24], fill=st["accent"] + (255,))
    x = 120
    for l in hl:
        d.text((x, y), l, font=fh, fill=st["text"] + (255,))
        y += 92 if title_scene else 72
    d.rectangle([x, y + 4, x + 120, y + 10], fill=st["accent"] + (255,))
    y += 30
    for l in cl:
        d.text((x, y), l, font=fc, fill=st["text"] + (235,))
        y += 46
    d.text((W - 120, 70 if not st["letterbox"] else 80), f"{i + 1:02d}/{n:02d}", font=get_font(24, True), fill=st["accent"] + (255,), anchor="ra")
    return layer


def _blend(a, b, p, kind):
    if kind == "slide":
        sh, out = int(W * p), np.empty_like(a)
        out[:, :W - sh], out[:, W - sh:] = a[:, sh:], b[:, :sh]
        return out
    if kind == "fade":
        return (a * (1 - 2 * p)).astype("uint8") if p < .5 else (b * (2 * p - 1)).astype("uint8")
    return (a * (1 - p) + b * p).astype("uint8")


def render_trailer(scenes, style_name, out_path, progress=None):
    """Render scenes -> MP4. Returns (path, notes list). Raises on failure (caller shows the error)."""
    from moviepy.editor import AudioFileClip, VideoClip
    st, notes = STYLES[style_name], []
    n = len(scenes)
    bgs = []
    for i, sc in enumerate(scenes):
        bg, note = _scene_bg(sc, st, i)
        bgs.append(bg)
        if i == 0:
            notes.append(note)
        if progress:
            progress(0.15 * (i + 1) / n, f"Preparing scene {i + 1}/{n}")
    layers = [_text_layer(sc, st, i, n, i == 0) for i, sc in enumerate(scenes)]
    starts = np.concatenate([[0], np.cumsum([s["duration"] for s in scenes])])
    total = float(starts[-1])

    def scene_frame(i, lt):
        d, bg = scenes[i]["duration"], bgs[i]
        prog = min(max(lt / d, 0), 1)
        z = 1 + 0.15 * prog
        cw, ch = bg.width / z, bg.height / z
        dx = (prog - .5) * (bg.width - cw) * (1 if i % 2 == 0 else -1)
        l = int(min(max((bg.width - cw) / 2 + dx, 0), bg.width - cw))
        t = int((bg.height - ch) / 2)
        fr = bg.crop((l, t, l + int(cw), t + int(ch))).resize((W, H), Image.BILINEAR).convert("RGBA")
        f = max(0.0, min(1.0, lt / 0.6, (d - lt) / 0.5 if d - lt < 0.5 else 1.0))
        lay = layers[i].copy()
        lay.putalpha(lay.getchannel("A").point(lambda p: int(p * f)))
        fr = Image.alpha_composite(fr, lay).convert("RGB")
        if st["letterbox"]:
            ImageDraw.Draw(fr).rectangle([0, 0, W, 54], fill=(0, 0, 0))
            ImageDraw.Draw(fr).rectangle([0, H - 54, W, H], fill=(0, 0, 0))
        return np.asarray(fr)

    def make_frame(t):
        i = min(int(np.searchsorted(starts, t, side="right") - 1), n - 1)
        lt = t - starts[i]
        d = scenes[i]["duration"]
        fr = scene_frame(i, lt)
        if i + 1 < n and lt > d - TR:
            p = (lt - (d - TR)) / TR
            fr = _blend(fr, scene_frame(i + 1, 0.0), p, scenes[i].get("transition", "crossfade"))
        return fr

    clip = VideoClip(make_frame, duration=total)
    music = sorted(glob.glob(str(config.ASSETS_DIR / "music" / "*.mp3")) + glob.glob(str(config.ASSETS_DIR / "music" / "*.wav")))
    if music:
        try:
            from moviepy.audio.fx.all import audio_loop
            a = AudioFileClip(music[0])
            a = audio_loop(a, duration=total) if a.duration < total else a.subclip(0, total)
            clip = clip.set_audio(a.audio_fadeout(1.5).volumex(0.35))
            notes.append("Background music added from assets/music.")
        except Exception as e:
            notes.append(f"Music skipped ({e}).")
    else:
        notes.append("No audio file in assets/music - video is silent (add a licensed .mp3 to enable music).")

    logger = "bar"
    try:
        from proglog import ProgressBarLogger

        class _Log(ProgressBarLogger):
            def bars_callback(self, bar, attr, value, old_value=None):
                if bar == "t" and attr == "index" and progress and self.bars[bar]["total"]:
                    progress(0.15 + 0.85 * min(value / self.bars[bar]["total"], 1.0), "Rendering video frames")

        logger = _Log()
    except Exception:
        logger = None
    clip.write_videofile(str(out_path), fps=FPS, codec="libx264", audio_codec="aac", preset="ultrafast",
                         ffmpeg_params=["-pix_fmt", "yuv420p"], logger=logger, threads=2)
    clip.close()
    return out_path, notes
