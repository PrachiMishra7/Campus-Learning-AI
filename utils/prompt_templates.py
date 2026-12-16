"""All LLM prompts live here so they are easy to read and tune."""

GROUNDING = ("Use ONLY the provided document as your source. Do not invent facts. "
             "If something is not in the document, write 'Not mentioned in the document.'")

SYSTEM_STUDY = "You are an expert university tutor. " + GROUNDING

SUMMARY_MODES = {
    "Quick Summary": "Write a quick summary of about 150-200 words: a short overview of the main ideas.",
    "Detailed Summary": "Write a detailed topic-wise summary. For each topic use a '## Topic' heading, then explain it, "
                        "list important definitions, key concepts and relevant examples from the document.",
    "Exam-Oriented Notes": "Write exam-oriented notes with headings: ## Important Points, ## Definitions, ## Formulas "
                           "(only if present), ## Key Terminology, ## Potential 5-Mark Topics, ## Potential 10-Mark Topics.",
    "Bullet-Point Revision Notes": "Write short, easy-to-revise bullet points ('- ') grouped under '## ' headings.",
    "Unit-Wise Summary": "Divide the content into meaningful units/sections. For each, write '## Unit title' followed "
                         "by a concise summary and the key points.",
}


def summary_prompt(mode, text):
    return f"{SUMMARY_MODES[mode]}\n\nDOCUMENT:\n\"\"\"\n{text}\n\"\"\""


def condense_prompt(text, idx, total):
    return (f"This is part {idx} of {total} of a study document. Extract the key topics, definitions, formulas, "
            f"examples and facts as compact notes (max 250 words).\n\nDOCUMENT PART:\n\"\"\"\n{text}\n\"\"\"")


def quiz_prompt(text, n, difficulty, qtype):
    fmt = {
        "Multiple-choice questions": ('"type":"mcq","question":"...","options":["..","..","..",".."],'
                                      '"answer":"<must equal exactly one option text>","explanation":"...","topic":"..."'),
        "True or False": '"type":"tf","question":"statement","options":["True","False"],"answer":"True or False","explanation":"...","topic":"..."',
        "Short-answer questions": '"type":"short","question":"...","answer":"model answer in 1-3 sentences","keywords":["3-5 key terms"],"explanation":"...","topic":"..."',
    }[qtype]
    return (f"Create exactly {n} {qtype} at {difficulty} difficulty testing conceptual understanding of the subject matter. "
            f"Do NOT ask meta-questions about document structure (e.g. never ask 'Which question asks...' or 'In which line/section...'). Cover different topics. "
            f"Return JSON: {{\"questions\":[{{{fmt}}}]}}\n\nDOCUMENT:\n\"\"\"\n{text}\n\"\"\"")


def syllabus_prompt(text, n_units):
    return (f"From this syllabus extract the units and their topics (about {n_units} units). Return JSON: "
            "{\"units\":[{\"unit\":1,\"title\":\"...\",\"topics\":[\"short topic name\",...]}]}. "
            "Topic names must be short (2-6 words).\n\nSYLLABUS:\n\"\"\"\n" + text + "\n\"\"\"")


def questions_prompt(text, label):
    return ("Extract every exam question from this question paper. Return JSON: "
            "{\"year\":\"exam year or session if visible else empty\",\"questions\":[{\"text\":\"full question\",\"marks\":5}]}. "
            f"marks must be an integer (use 0 if unknown). Paper label: {label}.\n\nPAPER:\n\"\"\"\n{text}\n\"\"\"")


def paper_prompt(meta, analysis_text, syllabus_text, has_history):
    basis = ("Base it on the previous-paper trend analysis (frequent topics deserve more weight; include some "
             "not-recently-asked topics for coverage)." if has_history else
             "No previous papers were uploaded, so this is SYLLABUS-BASED practice with balanced unit coverage.")
    return (f"Create a practice end-semester question paper.\nSubject: {meta['subject']} ({meta['code']}); "
            f"Total marks: {meta['total_marks']}; Duration: {meta['duration']}.\n"
            f"Section A: {meta['n_a']} questions of {meta['marks_a']} marks each. "
            f"Section B: {meta['n_b']} questions of {meta['marks_b']} marks each.\n"
            f"Marks distribution note: {meta.get('distribution') or 'standard'}.\n{basis}\n\n"
            f"ANALYSIS:\n{analysis_text}\n\nSYLLABUS TOPICS:\n{syllabus_text}\n\n"
            "Return JSON: {\"sections\":[{\"name\":\"Section A\",\"instructions\":\"...\",\"questions\":[{\"no\":1,"
            "\"text\":\"...\",\"marks\":2,\"unit\":1,\"topic\":\"...\",\"answer\":\"concise model answer\"}]}],"
            "\"important_questions\":[{\"text\":\"...\",\"unit\":1}]} . Give 5 important_questions.")


def unitwise_prompt(unit, marks, n, syllabus_text):
    return (f"Write {n} practice questions of {marks} marks each for Unit {unit['unit']} - {unit['title']} "
            f"(topics: {', '.join(unit['topics'])}). Return JSON: {{\"questions\":[{{\"no\":1,\"text\":\"...\","
            f"\"marks\":{marks},\"unit\":{unit['unit']},\"topic\":\"...\",\"answer\":\"concise model answer\"}}]}}")


def infographic_prompt(text, topic):
    focus = f"Focus on the custom topic: {topic}.\n" if topic else ""
    return (f"{focus}Convert the document into an educational infographic plan. Return JSON: "
            "{\"title\":\"...\",\"subtitle\":\"...\",\"sections\":[{\"heading\":\"max 5 words\",\"description\":\"max 28 words\","
            "\"key_fact\":\"max 14 words\"}],\"keywords\":[\"6-8 keywords\"],\"process_flow\":[\"3-5 short steps or empty list\"],"
            "\"takeaway\":\"max 25 words\",\"illustration_prompt\":\"a visual scene description with no text, for an image model\"}. "
            f"Use 4-6 sections. {GROUNDING}\n\nDOCUMENT:\n\"\"\"\n{text}\n\"\"\"")


def trailer_prompt(text, title, subtitle, duration, style, n_scenes):
    return (f"Write a {duration}-second cinematic educational trailer ({style} style) for this document, split into exactly "
            f"{n_scenes} scenes: opening hook, topic introduction, 3-5 major concepts, closing statement. "
            "Return JSON: {\"title\":\"...\",\"subtitle\":\"...\",\"scenes\":[{\"number\":1,\"duration\":5,"
            "\"text\":\"headline max 8 words\",\"caption\":\"one short sentence max 20 words\","
            "\"visual_description\":\"image idea, no text\",\"background_style\":\"...\","
            "\"transition\":\"crossfade|fade|slide\"}]}. "
            f"Durations must sum to {duration}. {('Preferred title: ' + title) if title else ''} "
            f"{('Preferred subtitle: ' + subtitle) if subtitle else ''} {GROUNDING}\n\nDOCUMENT:\n\"\"\"\n{text}\n\"\"\"")
