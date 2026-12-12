WORDS = "bright lanterns guide every sleepy otter home across the quiet harbor before the tide turns".split()


def sentence(count, offset=0):
    return " ".join(WORDS[(offset + i) % len(WORDS)] for i in range(count)).capitalize() + "."


def part(text, part_type="body_copy", by=None, number=None):
    return {"type": part_type, "text": text, "by": by, "number": number, "tags": {}}


def block(block_id, position, block_type="hook", words=30, no_fit=None, text=None, parts=None):
    parts = parts if parts is not None else [part(text if text is not None else sentence(words, block_id))]
    return {
        "id": block_id,
        "position": position,
        "type": block_type,
        "text": "\n".join(p["text"] for p in parts),
        "tags": {"type": block_type},
        "noFitReason": no_fit,
        "parts": parts,
    }


def record(swipe_id, blocks=None, flags=None, fmt="sales_page", awareness="problem_aware"):
    return {
        "swipeId": swipe_id,
        "versionId": swipe_id * 10,
        "captureId": swipe_id * 100,
        "format": fmt,
        "tags": {"awareness": awareness, "format": fmt},
        "listVersions": {"swipe": 3, "block": 2},
        "blocks": blocks if blocks is not None else [block(swipe_id * 1000 + 1, 0), block(swipe_id * 1000 + 2, 1, "offer")],
        "sourceUrl": f"https://example.test/otters/{swipe_id}",
        "channel": "web",
        "saver": "jordan",
        "ratings": [],
        "flags": flags or [],
        "digest": f"digest-{swipe_id}",
        "author": "Invented Author",
    }


SPANISH = "las nutrias duermen tranquilas junto al puerto mientras las linternas brillan antes de que cambie la marea".split()


def spanish(count):
    return " ".join(SPANISH[i % len(SPANISH)] for i in range(count)).capitalize() + "."


def fake_english_probability(text):
    return 0.02 if set(text.lower().replace(".", " ").split()) & set(SPANISH) else 0.95
