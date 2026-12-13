"""Module 4 - trailer script + scene plan (LLM) and MP4 rendering (MoviePy/Pillow)."""
from services import llm_service, video_service
from utils import prompt_templates as pt
from utils.text_chunker import sample_context

SCENES_FOR = {15: 3, 30: 5, 45: 7, 60: 9}


def build_trailer_plan(text, title, subtitle, duration, style):
    n = SCENES_FOR.get(duration, 5)
    d = llm_service.chat_json(pt.trailer_prompt(sample_context(text, 11000), title, subtitle, duration, style, n),
                              pt.SYSTEM_STUDY, 0.6, 3000)
    scenes = [s for s in d.get("scenes", []) if s.get("text")]
    if len(scenes) < 3:
        raise llm_service.LLMError("The model returned too few scenes. Please try again.")
    raw = [max(2.5, float(s.get("duration", duration / len(scenes)) or 3)) for s in scenes]
    k = duration / sum(raw)
    for i, (s, r) in enumerate(zip(scenes, raw), 1):
        s["number"], s["duration"] = i, round(max(2.0, r * k), 2)
        s["transition"] = s.get("transition") if s.get("transition") in ("crossfade", "fade", "slide") else "crossfade"
    if title:
        scenes[0]["text"] = title
    if subtitle:
        scenes[0]["caption"] = subtitle
    return {"title": title or d.get("title", "Learning Trailer"), "subtitle": subtitle or d.get("subtitle", ""),
            "scenes": scenes, "duration": round(sum(s["duration"] for s in scenes), 1)}


def script_text(plan):
    out = [f"TRAILER: {plan['title']}", plan.get("subtitle", ""), f"Duration: {plan['duration']}s", ""]
    for s in plan["scenes"]:
        out += [f"Scene {s['number']} ({s['duration']}s, {s['transition']})", f"  On screen : {s['text']}",
                f"  Caption   : {s.get('caption', '')}", f"  Visual    : {s.get('visual_description', '')}",
                f"  Background: {s.get('background_style', '')}", ""]
    return "\n".join(out)


def render(plan, style, out_path, progress=None):
    return video_service.render_trailer(plan["scenes"], style, out_path, progress)
