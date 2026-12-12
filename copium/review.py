import hashlib
import json
from datetime import UTC, datetime
from html import escape

from starlette.applications import Starlette
from starlette.responses import HTMLResponse, JSONResponse
from starlette.routing import Route

from copium.drafts import read_jsonl

SAMPLE_SIZE = 20


def review_sample(dpo_held_out, size=SAMPLE_SIZE):
    return sorted(dpo_held_out, key=lambda pair: hashlib.sha256(f"copium-review-v1:{pair['versionId']}:{pair['blockId']}".encode()).hexdigest())[:size]


def mark(dataset, pair, label, reason, adapter):
    line = {
        "versionId": pair["versionId"],
        "blockId": pair["blockId"],
        "adapter": adapter,
        "prompt": pair["prompt"],
        "completion": pair["rejected"],
        "label": label,
        "reason": reason,
        "markedAt": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    with (dataset / "marks.jsonl").open("a") as marks_file:
        marks_file.write(json.dumps(line, ensure_ascii=False) + "\n")
    return line


def marks(dataset, adapter):
    return {(line["versionId"], line["blockId"]): line for line in read_jsonl(dataset / "marks.jsonl") if line["adapter"] == adapter}


PAGE = """<!doctype html>
<meta charset="utf-8">
<title>copium review: {name}</title>
<style>
body {{ font: 15px/1.5 system-ui, sans-serif; max-width: 1400px; margin: 0 auto; padding: 24px; background: #f6f6f4; color: #222; }}
header {{ position: sticky; top: 0; background: #f6f6f4; padding: 8px 0 12px; border-bottom: 1px solid #ddd; z-index: 1; }}
h1 {{ font-size: 20px; margin: 0; }}
.card {{ background: #fff; border: 1px solid #ddd; border-radius: 8px; padding: 16px 20px; margin: 20px 0; }}
.card.good {{ border-left: 6px solid #2e7d32; }}
.card.bad {{ border-left: 6px solid #c62828; }}
.texts {{ display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 16px; }}
h2 {{ font-size: 13px; text-transform: uppercase; letter-spacing: .05em; color: #666; margin: 0 0 6px; }}
dl {{ margin: 0; }} dt {{ font-weight: 600; }} dd {{ margin: 0 0 6px; }}
.text {{ white-space: pre-wrap; }}
form {{ display: flex; gap: 8px; align-items: center; margin-top: 14px; }}
textarea {{ flex: 1; font: inherit; min-height: 2.6em; }}
button {{ font: inherit; padding: 6px 14px; border: 1px solid #aaa; border-radius: 6px; background: #fff; cursor: pointer; }}
button[value=good].on {{ background: #2e7d32; color: #fff; }}
button[value=bad].on {{ background: #c62828; color: #fff; }}
.saved {{ color: #666; font-size: 13px; }}
</style>
<header><h1>{name}</h1><div>adapter {adapter} · <span id="count">{marked}</span> of {total} marked</div></header>
{cards}
<script>
document.querySelectorAll("form").forEach(form => {{
  form.querySelectorAll("button[value]").forEach(button => button.onclick = () => {{
    form.querySelectorAll("button[value]").forEach(other => other.classList.toggle("on", other === button));
  }});
  form.onsubmit = async event => {{
    event.preventDefault();
    const chosen = form.querySelector("button.on");
    if (!chosen) return form.querySelector(".saved").textContent = "Pick Good or Bad first";
    const response = await fetch("/marks", {{method: "POST", headers: {{"content-type": "application/json"}}, body: JSON.stringify({{
      versionId: Number(form.dataset.version), blockId: Number(form.dataset.block), label: chosen.value === "good", reason: form.reason.value}})}});
    if (!response.ok) return form.querySelector(".saved").textContent = "Not saved: " + await response.text();
    const line = await response.json();
    const card = form.closest(".card");
    if (!card.classList.contains("good") && !card.classList.contains("bad")) document.getElementById("count").textContent++;
    card.classList.remove("good", "bad");
    card.classList.add(line.label ? "good" : "bad");
    form.querySelector(".saved").textContent = "Saved " + (line.label ? "Good" : "Bad") + " at " + line.markedAt;
  }};
}});
</script>
"""

CARD = """<section class="card {state}">
<div class="texts">
<div><h2>Plan</h2><dl>{plan}</dl></div>
<div><h2>Real section</h2><div class="text">{real}</div></div>
<div><h2>Draft</h2><div class="text">{draft}</div></div>
</div>
<form data-version="{versionId}" data-block="{blockId}">
<button type="button" value="good" class="{good}">Good</button>
<button type="button" value="bad" class="{bad}">Bad</button>
<textarea name="reason" placeholder="Why">{reason}</textarea>
<button type="submit">Save</button>
<span class="saved">{saved}</span>
</form>
</section>"""

PLAN_FIELDS = (("piece", ("format", "audience", "awareness", "offer", "angle")), ("section", ("type", "goal", "points", "tone", "words")))


def plan_html(plan):
    rows = []
    for part, fields in PLAN_FIELDS:
        for field in fields:
            value = plan.get(part, {}).get(field)
            if value is None:
                continue
            shown = "<ul>" + "".join(f"<li>{escape(str(point))}</li>" for point in value) + "</ul>" if isinstance(value, list) else escape(str(value))
            rows.append(f"<dt>{part} {field}</dt><dd>{shown}</dd>")
    return "".join(rows)


def card_html(pair, saved):
    label = saved["label"] if saved else None
    return CARD.format(
        state={True: "good", False: "bad", None: ""}[label],
        plan=plan_html(json.loads(pair["prompt"][-1]["content"])),
        real=escape(pair["chosen"][0]["content"]),
        draft=escape(pair["rejected"][0]["content"]),
        versionId=pair["versionId"],
        blockId=pair["blockId"],
        good="on" if label is True else "",
        bad="on" if label is False else "",
        reason=escape(saved["reason"]) if saved else "",
        saved=f"Saved {'Good' if label else 'Bad'} at {saved['markedAt']}" if saved else "",
    )


def app(dataset, adapter):
    sample = review_sample([pair for pair in read_jsonl(dataset / "dpo" / "held_out.jsonl") if pair["adapter"] == adapter])
    by_key = {(pair["versionId"], pair["blockId"]): pair for pair in sample}

    async def page(request):
        saved = marks(dataset, adapter)
        cards = "\n".join(card_html(pair, saved.get(key)) for key, pair in by_key.items())
        marked = sum(key in saved for key in by_key)
        return HTMLResponse(PAGE.format(name=escape(dataset.name), adapter=escape(adapter), marked=marked, total=len(sample), cards=cards))

    async def save(request):
        body = await request.json()
        pair = by_key.get((body.get("versionId"), body.get("blockId")))
        if pair is None or not isinstance(body.get("label"), bool):
            return JSONResponse({"error": "versionId and blockId must name a pair on the page, and label must be true or false"}, status_code=400)
        return JSONResponse(mark(dataset, pair, body["label"], str(body.get("reason", "")), adapter))

    return Starlette(routes=[Route("/", page), Route("/marks", save, methods=["POST"])])


def serve(dataset, adapter, port=8000):
    import uvicorn

    print(f"reviewing {dataset.name} at http://localhost:{port}")
    uvicorn.run(app(dataset, adapter), host="127.0.0.1", port=port, log_level="warning")
