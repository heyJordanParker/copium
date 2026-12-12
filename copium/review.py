import json
import re
from datetime import UTC, datetime
from html import escape
from pathlib import Path
from urllib.parse import urlparse
from xml.etree.ElementTree import ParseError

from copium.constructor import read_snapshot
from copium.drafts import read_jsonl
from copium.render import parse_page, render_page

QUESTIONS = [
    {"name": "score", "kind": "rating", "values": [1, 2, 3, 4, 5, 6, 7], "page": "required"},
    {"name": "vs_original", "kind": "label", "values": ["worse", "about_the_same", "better"], "page": "required"},
    {"name": "flags", "kind": "multi_label", "values": ["ignores_the_plan", "makes_things_up"], "page": "optional"},
    {"name": "comment", "kind": "text", "page": "optional"},
]
PIECE_LABELS = (("audience", "Audience"), ("awareness", "Awareness"), ("offer", "Offer"), ("angle", "Angle"))
PART_TAGS = {
    "pre_head": ("p", "pre-head"),
    "headline": ("h1", None),
    "deck": ("p", "deck"),
    "subhead": ("h2", None),
    "body_copy": ("p", None),
    "caption": ("p", "caption"),
    "call_to_action": ("p", "cta"),
    "ps": ("p", "ps"),
}


def sections(text):
    try:
        parsed = parse_page(text)
    except ParseError:
        parsed = []
    if parsed and all(section["type"] is not None for section in parsed):
        return parsed, True
    return [{"type": None, "parts": text_parts(text)}], False


def section_text(section):
    return render_page([section]) if section["type"] is not None else "\n\n".join(part["text"] for part in section["parts"])


def words(value):
    return value.replace("_", " ")


def plain(value):
    text = str(value).replace("_", " ").replace("-", " ")
    return text[:1].upper() + text[1:]


def lines_html(text):
    return "<br>".join(escape(line) for line in text.split("\n"))


def part_html(part):
    kind, text = part["type"], lines_html(part["text"])
    if kind in ("testimonial", "pull_quote"):
        by = f"<footer>{escape(part['by'])}</footer>" if part.get("by") else ""
        return f'<blockquote class="{kind.replace("_", "-")}"><p>{text}</p>{by}</blockquote>'
    tag, css = PART_TAGS.get(kind, ("p", None))
    text = f"<strong>{text}</strong>" if kind == "call_to_action" else text
    return f"<{tag}{f' class=\"{css}\"' if css else ''}>{text}</{tag}>"


def parts_html(parts):
    out, bullets = [], []
    for part in [*parts, None]:
        if part is not None and part["type"] == "bullet":
            bullets.append(part)
            continue
        if bullets:
            tag = "ol" if bullets[0].get("number") is not None else "ul"
            items = "".join(f"<li{f' value=\"{b['number']}\"' if b.get('number') is not None else ''}>{lines_html(b['text'])}</li>" for b in bullets)
            out.append(f"<{tag}>{items}</{tag}>")
            bullets = []
        if part is not None:
            out.append(part_html(part))
    return "".join(out)


def text_parts(text):
    return [{"type": "body_copy", "text": paragraph.strip()} for paragraph in text.split("\n\n") if paragraph.strip()]


def records(dataset):
    manifest = dataset / "dataset.json"
    if not manifest.exists():
        return {}
    snapshot = dataset.parents[1] / "snapshots" / Path(json.loads(manifest.read_text())["snapshot"]).name
    if not snapshot.exists():
        return {}
    return {record["versionId"]: record for record in read_snapshot(snapshot)}


def held_out_pages(dataset, adapter):
    return [pair for pair in read_jsonl(dataset / "dpo" / "held_out.jsonl") if pair["adapter"] == adapter]


def page_plan(pair):
    return json.loads(pair["prompt"][-1]["content"])


def answer_error(responses, section):
    if not isinstance(responses, dict):
        return "responses must be an object keyed by question name"
    questions = {question["name"]: question for question in QUESTIONS}
    unknown = set(responses) - set(questions)
    if unknown:
        return f"unknown questions: {', '.join(sorted(unknown))}"
    for name, question in questions.items():
        if name not in responses:
            if section is None and question["page"] == "required":
                return f"{name} is required for a page"
            continue
        value = responses[name]
        if question["kind"] in ("rating", "label") and (value not in question["values"] or isinstance(value, bool)):
            return f"{name} must be one of {question['values']}"
        if question["kind"] == "multi_label" and not (isinstance(value, list) and len(set(value)) == len(value) and set(value) <= set(question["values"])):
            return f"{name} must be a list of distinct values from {question['values']}"
        if question["kind"] == "text" and not isinstance(value, str):
            return f"{name} must be text"
    return None


def answer(dataset, pair, section, responses):
    draft, original = pair["rejected"][0]["content"], pair["chosen"][0]["content"]
    row = {
        "adapter": pair["adapter"],
        "swipeId": pair["swipeId"],
        "versionId": pair["versionId"],
        "section": section,
        "responses": responses,
        "plan": page_plan(pair) if section is None else (page_plan(pair)["sections"][section:section + 1] or [None])[0],
        "draft": draft if section is None else section_text(sections(draft)[0][section]),
        "original": original if section is None else next((section_text(s) for s in sections(original)[0][section:section + 1]), ""),
        "submittedAt": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    with (dataset / "reviews.jsonl").open("a") as reviews_file:
        reviews_file.write(json.dumps(row, ensure_ascii=False) + "\n")
    return row


def answers(dataset, adapter):
    return {(row["versionId"], row["section"]): row for row in read_jsonl(dataset / "reviews.jsonl") if row["adapter"] == adapter}


def report(dataset, adapter):
    pages = held_out_pages(dataset, adapter)
    saved = answers(dataset, adapter)
    scored = [saved[(pair["versionId"], None)]["responses"] for pair in pages if (pair["versionId"], None) in saved]
    flags = next(question["values"] for question in QUESTIONS if question["name"] == "flags")
    return {
        "pages": len(pages),
        "scored": len(scored),
        "meanScore": sum(r["score"] for r in scored) / len(scored) if scored else None,
        "aboutTheSameOrBetter": sum(r["vs_original"] in ("about_the_same", "better") for r in scored) / len(scored) if scored else None,
        "flags": {flag: sum(flag in r.get("flags", []) for r in scored) for flag in flags},
    }


def report_line(numbers):
    mean = "-" if numbers["meanScore"] is None else f"{numbers['meanScore']:.1f}"
    share = "-" if numbers["aboutTheSameOrBetter"] is None else f"{numbers['aboutTheSameOrBetter']:.0%}"
    flags = ", ".join(f"{words(flag)} {count}" for flag, count in numbers["flags"].items())
    return f"{numbers['scored']} of {numbers['pages']} pages scored, mean {mean}, {share} about the same or better, {flags}"


PAGE = """<!doctype html>
<meta charset="utf-8">
<title>{name} review</title>
<style>
body {{ font: 15px/1.5 system-ui, sans-serif; max-width: 1400px; margin: 0 auto; padding: 0 24px 24px; background: #f6f6f4; color: #222; }}
header {{ position: sticky; top: 0; background: #f6f6f4; padding: 12px 0; border-bottom: 1px solid #ddd; z-index: 1; }}
h1 {{ font-size: 20px; margin: 0; }}
.card {{ background: #fff; border: 1px solid #ddd; border-radius: 8px; padding: 16px 20px; margin: 20px 0; }}
.card.scored {{ border-left: 6px solid #2e7d32; }}
.top {{ display: flex; justify-content: space-between; color: #666; font-size: 13px; }}
h2 {{ font-size: 13px; text-transform: uppercase; letter-spacing: .05em; color: #666; margin: 12px 0 6px; }}
dl {{ margin: 0; display: grid; grid-template-columns: max-content 1fr; gap: 2px 12px; }} dt {{ font-weight: 600; }} dd {{ margin: 0; }}
.note {{ background: #fff4d6; padding: 6px 10px; border-radius: 6px; margin: 8px 0; }}
.row {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; border-top: 1px solid #eee; padding: 10px 0; }}
.planned {{ grid-column: 1 / 3; color: #555; font-size: 13px; }} .planned dt {{ color: #333; }}
.copy h1 {{ font-size: 24px; line-height: 1.25; margin: .2em 0 .4em; }}
.copy h2 {{ font-size: 19px; text-transform: none; letter-spacing: 0; color: #222; margin: .6em 0 .3em; }}
.copy h3 {{ font-size: 16px; margin: .6em 0 .3em; }}
.copy p {{ margin: 0 0 .7em; }}
.copy ol, .copy ul {{ margin: 0 0 .7em; padding-left: 1.5em; }}
.copy li {{ margin: .2em 0; }}
.copy blockquote {{ margin: .4em 0 .9em; padding: .4em 1em; border-left: 3px solid #c9b98f; background: #fbf8f1; font-style: italic; }}
.copy blockquote p {{ margin: 0; }}
.copy blockquote footer {{ font-style: normal; color: #555; font-size: 14px; margin-top: 4px; }}
.copy blockquote.pull-quote {{ font-size: 18px; border-left-color: #999; background: none; }}
.copy p.pre-head {{ text-transform: uppercase; letter-spacing: .06em; font-size: 12px; color: #8a6d1d; margin-bottom: .2em; }}
.copy p.deck {{ font-size: 18px; color: #444; }}
.copy p.caption {{ font-style: italic; color: #666; font-size: 13px; }}
.copy p.ps {{ border-top: 1px dashed #ddd; padding-top: .5em; }}
.copy p.cta {{ text-align: center; background: #fff4d6; border: 1px solid #e6cf8a; border-radius: 6px; padding: 10px 14px; margin: 1em 0; }}
.links {{ font-size: 13px; }} .links a {{ color: #1a5fb4; margin-right: 14px; }}
h3.title {{ font-size: 18px; margin: 4px 0 0; }} .brand {{ color: #666; font-size: 14px; }}
.draft {{ cursor: pointer; border-radius: 6px; padding: 4px 6px; margin: -4px -6px; }}
.draft:hover {{ background: #f0f4ff; }}
.draft.scored {{ box-shadow: inset 3px 0 #2e7d32; }}
form {{ display: flex; flex-wrap: wrap; gap: 10px 18px; align-items: center; background: #fafafa; border: 1px solid #eee; border-radius: 6px; padding: 10px 12px; margin-top: 10px; }}
form.section {{ grid-column: 1 / 3; }}
form[hidden] {{ display: none; }}
fieldset {{ border: 0; padding: 0; margin: 0; display: flex; gap: 8px; align-items: center; }}
legend {{ float: left; font-weight: 600; margin-right: 4px; }}
textarea {{ flex: 1 1 240px; font: inherit; min-height: 2.4em; }}
button {{ font: inherit; padding: 6px 14px; border: 1px solid #aaa; border-radius: 6px; background: #fff; cursor: pointer; }}
button:disabled {{ opacity: .5; cursor: default; }}
.saved {{ color: #666; font-size: 13px; }}
</style>
<header><h1>{name}</h1><div><span id="report">{report}</span></div></header>
{cards}
<script>
const QUESTIONS = {questions};
document.querySelectorAll(".draft").forEach(draft => draft.onclick = () => {{
  const form = document.getElementById(draft.dataset.form);
  form.hidden = !form.hidden;
}});
document.querySelectorAll("form").forEach(form => {{
  const submit = form.querySelector("button[type=submit]");
  const responses = () => {{
    const out = {{}};
    for (const q of QUESTIONS) {{
      if (q.kind === "multi_label") out[q.name] = [...form.querySelectorAll(`input[name=${{q.name}}]:checked`)].map(i => i.value);
      else if (q.kind === "text") {{ if (form[q.name].value.trim()) out[q.name] = form[q.name].value; }}
      else {{
        const picked = form.querySelector(`input[name=${{q.name}}]:checked`);
        if (picked) out[q.name] = q.kind === "rating" ? Number(picked.value) : picked.value;
      }}
    }}
    return out;
  }};
  const required = () => form.dataset.section !== "" ? [] : QUESTIONS.filter(q => q.page === "required").map(q => q.name);
  const update = () => submit.disabled = required().some(name => !(name in responses()));
  form.oninput = update;
  update();
  form.onsubmit = async event => {{
    event.preventDefault();
    const response = await fetch("/reviews", {{method: "POST", headers: {{"content-type": "application/json"}}, body: JSON.stringify({{
      versionId: Number(form.dataset.version), section: form.dataset.section === "" ? null : Number(form.dataset.section), responses: responses()}})}});
    if (!response.ok) return form.querySelector(".saved").textContent = "Not saved: " + await response.text();
    location.reload();
  }};
}});
</script>
"""


def question_html(question, responses, page):
    name, value = question["name"], responses.get(question["name"])
    label = words(name)
    if question["kind"] == "text":
        return f'<textarea name="{name}" placeholder="{escape(label.capitalize())}">{escape(value or "")}</textarea>'
    kind = "checkbox" if question["kind"] == "multi_label" else "radio"
    chosen = value if isinstance(value, list) else [value]
    inputs = "".join(f'<label><input type="{kind}" name="{name}" value="{option}"{" checked" if option in chosen else ""}> {words(str(option))}</label>' for option in question["values"])
    legend = "" if kind == "checkbox" else f"<legend>{escape(label)}{' *' if page and question['page'] == 'required' else ''}</legend>"
    return f"<fieldset>{legend}{inputs}</fieldset>"


def part_runs(parts):
    runs = []
    for part in parts:
        if runs and runs[-1][0] == part:
            runs[-1][1] += 1
        else:
            runs.append([part, 1])
    return ", ".join(("P.S." if part == "ps" else plain(part)) + (f" \u00d7{count}" if count > 1 else "") for part, count in runs)


def section_html(number, planned):
    if planned is None:
        return f'<dl class="planned"><dt>Section</dt><dd>{number}: not in the plan</dd></dl>'
    rows = [("Section", escape(f"{number}: {plain(planned['type'])}" if planned.get("type") else str(number)))]
    if planned.get("goal"):
        rows.append(("Goal", escape(str(planned["goal"]))))
    if planned.get("points"):
        rows.append(("Points", "<br>".join(escape(str(point)) for point in planned["points"])))
    if planned.get("parts"):
        rows.append(("Parts", escape(part_runs(planned["parts"]))))
    if planned.get("tone"):
        rows.append(("Tone", escape(str(planned["tone"]))))
    if planned.get("words"):
        rows.append(("Length", f"About {planned['words']} words"))
    return '<dl class="planned">' + "".join(f"<dt>{label}</dt><dd>{value}</dd>" for label, value in rows) + "</dl>"


def form_html(pair, section, saved, form_id=None):
    responses = saved["responses"] if saved else {}
    fields = "".join(question_html(question, responses, section is None) for question in QUESTIONS)
    note = f"Saved at {saved['submittedAt']}" if saved else ""
    name = "Submit page" if section is None else f"Submit section {section + 1}"
    attributes = f'class="section" id="{form_id}" hidden' if section is not None else 'class="page"'
    return f'<form {attributes} data-version="{pair["versionId"]}" data-section="{"" if section is None else section}">{fields}<button type="submit">{name}</button><span class="saved">{note}</span></form>'


def piece_html(piece):
    return "".join(f"<dt>{label}</dt><dd>{escape(plain(piece[key]) if key == 'awareness' else str(piece[key]))}</dd>" for key, label in PIECE_LABELS if piece.get(key))


def heading_html(record):
    source = record.get("sourceUrl")
    title = record.get("title") or (urlparse(source).hostname if source else None) or "Untitled page"
    site = record.get("site") or {}
    name = (site.get("organization") or {}).get("name") or site.get("domain")
    brand = f'<div class="brand">{escape(name)}</div>' if name else ""
    links = [f'<a href="{escape(source)}">Original page</a>'] if source else []
    if record.get("url"):
        links.append(f'<a href="{escape(record["url"])}">Swipe and screenshot</a>')
    return f'<h3 class="title">{escape(title)}</h3>{brand}<div class="links">{"".join(links)}</div>'


def card_html(index, pair, saved, record):
    plan = page_plan(pair)
    planned = plan.get("sections", [])
    (draft, draft_parsed), (original, _) = sections(pair["rejected"][0]["content"]), sections(pair["chosen"][0]["content"])
    page_answer = saved.get((pair["versionId"], None))
    section_scores = sum((pair["versionId"], i) in saved for i in range(len(draft)))
    if not draft_parsed:
        note = '<div class="note">This draft is not in the page format.</div>'
    elif len(draft) != len(planned):
        note = f'<div class="note">The draft has {len(draft)} sections and the plan has {len(planned)}. Draft sections are scored by their own index.</div>'
    else:
        note = ""
    rows = []
    for i in range(max(len(draft), len(original))):
        form_id = f"page{index}-section{i + 1}"
        section_answer = saved.get((pair["versionId"], i))
        plan_line = section_html(i + 1, planned[i] if i < len(planned) else None)
        draft_cell = (
            f'<div class="draft copy{" scored" if section_answer else ""}" data-form="{form_id}" title="Click to score section {i + 1}">{parts_html(draft[i]['parts'])}</div>'
            if i < len(draft) else "<div></div>"
        )
        original_cell = f'<div class="copy">{parts_html(original[i]['parts'])}</div>' if i < len(original) else "<div></div>"
        section_form = form_html(pair, i, section_answer, form_id) if i < len(draft) else ""
        rows.append(f'<div class="row">{plan_line}{draft_cell}{original_cell}{section_form}</div>')
    return f"""<section class="card{" scored" if page_answer else ""}" id="page{index}">
<div class="top"><span>Page {index} · {len(planned)} sections</span><span>{"page scored" if page_answer else "page not scored"} · {section_scores} of {len(draft)} sections scored</span></div>
{heading_html(record)}
<h2>Plan</h2><dl>{piece_html(plan.get("piece", {}))}</dl>
{note}
<div class="row"><h2>Draft (click a section to score it)</h2><h2>Original</h2></div>
{"".join(rows)}
<h2>Page</h2>
{form_html(pair, None, page_answer)}
</section>"""


def app(dataset, adapter):
    from starlette.applications import Starlette
    from starlette.responses import HTMLResponse, JSONResponse
    from starlette.routing import Route

    pages = held_out_pages(dataset, adapter)
    by_version = {pair["versionId"]: pair for pair in pages}
    by_record = records(dataset)
    round_name = plain(Path(adapter).name)

    async def page(request):
        saved = answers(dataset, adapter)
        cards = "\n".join(card_html(index, pair, saved, by_record.get(pair["versionId"], {})) for index, pair in enumerate(pages, 1))
        return HTMLResponse(PAGE.format(name=escape(round_name), report=escape(report_line(report(dataset, adapter))), cards=cards, questions=json.dumps(QUESTIONS)))

    async def save(request):
        body = await request.json()
        pair = by_version.get(body.get("versionId"))
        if pair is None:
            return JSONResponse({"error": "versionId must name a page on the review page"}, status_code=400)
        section = body.get("section")
        if section is not None and (not isinstance(section, int) or isinstance(section, bool) or not 0 <= section < len(sections(pair["rejected"][0]["content"])[0])):
            return JSONResponse({"error": "section must be null for the page or the index of a draft section"}, status_code=400)
        error = answer_error(body.get("responses"), section)
        if error:
            return JSONResponse({"error": error}, status_code=400)
        return JSONResponse(answer(dataset, pair, section, body["responses"]))

    return Starlette(routes=[Route("/", page), Route("/reviews", save, methods=["POST"])])


def serve(dataset, adapter, port=8000):
    import uvicorn

    print(f"reviewing {dataset.name} at http://localhost:{port}")
    uvicorn.run(app(dataset, adapter), host="127.0.0.1", port=port, log_level="warning")
