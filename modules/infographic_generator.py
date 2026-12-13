"""Module 3 - LLM content plan + AI/local illustration + Pillow composition (accurate text rendering)."""
from PIL import Image, ImageDraw

from services import image_service, llm_service
from utils import prompt_templates as pt
from utils.helpers import get_font, wrap_text
from utils.text_chunker import sample_context

THEMES = {
    "Minimal Academic": dict(bg=((250, 250, 252), (232, 236, 245)), card=(255, 255, 255), text=(30, 34, 60), muted=(100, 108, 140),
                             accent=(52, 80, 200), accent2=(30, 34, 60), on_accent=(255, 255, 255), art=((225, 232, 250), (190, 205, 245))),
    "Modern Gradient": dict(bg=((20, 16, 70), (110, 50, 190)), card=(38, 32, 100), text=(245, 245, 255), muted=(190, 190, 235),
                            accent=(120, 190, 255), accent2=(150, 90, 255), on_accent=(255, 255, 255), art=((25, 30, 100), (120, 60, 200))),
    "Scientific Illustration": dict(bg=((8, 40, 60), (14, 90, 100)), card=(12, 60, 80), text=(230, 252, 250), muted=(160, 215, 215),
                                    accent=(80, 230, 200), accent2=(40, 150, 170), on_accent=(5, 30, 40), art=((10, 60, 80), (20, 130, 120))),
    "Corporate Professional": dict(bg=((236, 239, 244), (210, 216, 228)), card=(255, 255, 255), text=(20, 40, 80), muted=(90, 100, 125),
                                   accent=(15, 80, 160), accent2=(20, 40, 80), on_accent=(255, 255, 255), art=((200, 212, 232), (150, 175, 215))),
    "Colorful Educational": dict(bg=((255, 244, 214), (255, 214, 232)), card=(255, 255, 255), text=(60, 30, 80), muted=(120, 90, 140),
                                 accent=(255, 107, 107), accent2=(80, 120, 255), on_accent=(255, 255, 255), art=((255, 205, 130), (255, 150, 180))),
}
ASPECTS = {"Portrait 9:16": (1080, 1920), "Square 1:1": (1080, 1080), "Landscape 16:9": (1920, 1080)}
_COLS = {"Portrait 9:16": 1, "Square 1:1": 2, "Landscape 16:9": 3}
_BANNER = {"Portrait 9:16": 0.17, "Square 1:1": 0.15, "Landscape 16:9": 0.17}


def build_plan(text, topic=""):
    """Step 1+2: LLM extracts concepts and returns the infographic content plan."""
    d = llm_service.chat_json(pt.infographic_prompt(sample_context(text, 11000), topic), pt.SYSTEM_STUDY, 0.4, 2500)
    secs = [s for s in d.get("sections", []) if s.get("heading")][:6]
    if len(secs) < 3:
        raise llm_service.LLMError("The model returned too few sections. Please try again.")
    d["sections"] = secs
    d.setdefault("keywords", [])
    d.setdefault("process_flow", [])
    return d


def _gradient(size, c1, c2):
    import numpy as np
    w, h = size
    t = np.linspace(0, 1, h)[:, None, None]
    arr = np.repeat(np.array(c1)[None, None] * (1 - t) + np.array(c2)[None, None] * t, w, axis=1).astype("uint8")
    return Image.fromarray(arr, "RGB")


def get_illustration(plan, theme_name, aspect):
    th = THEMES[theme_name]
    W, H = ASPECTS[aspect]
    size = (W - 120, int(H * _BANNER[aspect]))
    prompt = f"{plan.get('illustration_prompt', plan.get('title', 'education'))}, {theme_name} style, wide banner"
    return image_service.generate_illustration(prompt, (max(size[0], 512), max(size[1], 256)), th["art"], seed=len(plan["title"]),
                                               accent=th["accent"])


def _rounded(img, radius):
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, *img.size], radius, fill=255)
    out = img.convert("RGBA")
    out.putalpha(m)
    return out


def _try(plan, th, aspect, art, s):
    W, H = ASPECTS[aspect]
    u = s * min(W, H) / 1080
    img = _gradient((W, H), *th["bg"])
    d = ImageDraw.Draw(img)
    m, gap = int(56 * u), int(22 * u)
    cw = W - 2 * m
    y = m
    ft, fs, fh, fb, ff = (get_font(int(sz * u), b) for sz, b in ((62, True), (30, False), (33, True), (25, False), (23, True)))
    for line in wrap_text(plan["title"], ft, cw):
        d.text((m, y), line, font=ft, fill=th["text"])
        y += int(74 * u)
    for line in wrap_text(plan.get("subtitle", ""), fs, cw):
        d.text((m, y), line, font=fs, fill=th["muted"])
        y += int(40 * u)
    d.rectangle([m, y + 6, m + int(140 * u), y + 6 + int(8 * u)], fill=th["accent"])
    y += int(34 * u)
    bh = int(H * _BANNER[aspect] * min(1, s + .15))
    if art is not None and bh > 40:
        banner = image_service.cover_resize(art, (cw, bh))
        img.paste(_rounded(banner, int(26 * u)), (m, y), _rounded(banner, int(26 * u)))
        y += bh + gap
    # footer (takeaway + keywords) measured first so cards can't collide with it
    ftk = get_font(int(27 * u), True)
    tk_lines = wrap_text("Takeaway: " + plan.get("takeaway", ""), ftk, cw - int(48 * u))
    tk_h = len(tk_lines) * int(36 * u) + int(36 * u)
    chips, cx, cy, ch = [], m, 0, int(44 * u)
    fk = get_font(int(22 * u), True)
    for k in plan.get("keywords", [])[:8]:
        w = int(fk.getlength(k)) + int(34 * u)
        if cx + w > m + cw:
            cx, cy = m, cy + ch + int(10 * u)
        chips.append((k, cx, cy, w))
        cx += w + int(10 * u)
    chips_h = (cy + ch) if chips else 0
    flow = plan.get("process_flow", [])[:5]
    flow_h = int(64 * u) if flow else 0
    foot_h = tk_h + (chips_h + gap if chips else 0) + (flow_h + gap if flow else 0)
    foot_top = H - m - foot_h
    # cards
    cols = _COLS[aspect]
    secs = plan["sections"]
    card_w = (cw - gap * (cols - 1)) // cols
    pad, badge = int(22 * u), int(50 * u)
    rows = [secs[i:i + cols] for i in range(0, len(secs), cols)]
    heights = []
    for row in rows:
        hh = 0
        for sc in row:
            n = (len(wrap_text(sc["heading"], fh, card_w - 2 * pad - badge - 14)) * int(40 * u)
                 + len(wrap_text(sc.get("description", ""), fb, card_w - 2 * pad)) * int(33 * u)
                 + len(wrap_text(sc.get("key_fact", ""), ff, card_w - 2 * pad - 20)) * int(30 * u) + 3 * pad)
            hh = max(hh, n, badge + 2 * pad)
        heights.append(hh)
    total = sum(heights) + gap * (len(rows) - 1)
    if y + total > foot_top - gap:
        return img, False
    extra = (foot_top - gap - y - total) // max(1, len(rows))  # spread free space so layout fills the canvas
    for ri, row in enumerate(rows):
        rh = heights[ri] + extra
        for ci, sc in enumerate(row):
            x = m + ci * (card_w + gap)
            d.rounded_rectangle([x, y, x + card_w, y + rh], int(24 * u), fill=th["card"])
            d.ellipse([x + pad, y + pad, x + pad + badge, y + pad + badge], fill=th["accent"])
            num = str(ri * cols + ci + 1)
            fnum = get_font(int(26 * u), True)
            d.text((x + pad + badge / 2, y + pad + badge / 2), num, font=fnum, fill=th["on_accent"], anchor="mm")
            ty = y + pad
            for line in wrap_text(sc["heading"], fh, card_w - 2 * pad - badge - 14):
                d.text((x + pad + badge + 14, ty + 2), line, font=fh, fill=th["text"])
                ty += int(40 * u)
            ty = max(ty, y + pad + badge) + int(8 * u)
            for line in wrap_text(sc.get("description", ""), fb, card_w - 2 * pad):
                d.text((x + pad, ty), line, font=fb, fill=th["muted"] if th["card"][0] > 200 else th["text"])
                ty += int(33 * u)
            ty += int(10 * u)
            kl = wrap_text(sc.get("key_fact", ""), ff, card_w - 2 * pad - 20)
            d.rectangle([x + pad, ty, x + pad + 6, ty + len(kl) * int(30 * u)], fill=th["accent2"])
            for line in kl:
                d.text((x + pad + 20, ty), line, font=ff, fill=th["accent2"] if th["card"][0] > 200 else th["accent"])
                ty += int(30 * u)
        y += rh + gap
    fy = foot_top
    if flow:
        fx, fp = m, get_font(int(22 * u), True)
        d.text((m, fy), "PROCESS", font=get_font(int(18 * u), True), fill=th["muted"])
        fy += int(22 * u)
        sw = (cw - (len(flow) - 1) * int(34 * u)) // len(flow)
        for i, st in enumerate(flow):
            x = m + i * (sw + int(34 * u))
            d.rounded_rectangle([x, fy, x + sw, fy + int(38 * u)], int(12 * u), fill=th["accent2"])
            label = st if fp.getlength(st) < sw - 14 else st[:max(3, int((sw - 20) / (11 * u)))] + "."
            d.text((x + sw / 2, fy + int(19 * u)), label, font=fp, fill=th["on_accent"], anchor="mm")
            if i < len(flow) - 1:
                ax = x + sw + int(6 * u)
                d.polygon([(ax, fy + int(9 * u)), (ax + int(20 * u), fy + int(19 * u)), (ax, fy + int(29 * u))], fill=th["accent"])
        fy += flow_h - int(22 * u) + gap
    for k, cx, cy, w in chips:
        d.rounded_rectangle([cx, fy + cy, cx + w, fy + cy + ch], ch // 2, outline=th["accent"], width=3)
        d.text((cx + w / 2, fy + cy + ch / 2), k, font=fk, fill=th["text"], anchor="mm")
    if chips:
        fy += chips_h + gap
    d.rounded_rectangle([m, fy, m + cw, H - m], int(24 * u), fill=th["accent2"] if th["accent2"] != th["text"] else th["accent"])
    ty = fy + int(18 * u)
    for line in tk_lines:
        d.text((m + int(24 * u), ty), line, font=ftk, fill=th["on_accent"])
        ty += int(36 * u)
    return img, True


def render_infographic(plan, theme_name, aspect, art=None):
    """Step 3: compose final infographic with Pillow, auto-shrinking text until everything fits."""
    th = THEMES[theme_name]
    img = None
    for s in (1.0, .92, .84, .76, .68, .6, .52, .45, .38):
        img, ok = _try(plan, th, aspect, art, s)
        if ok:
            return img
    return img
