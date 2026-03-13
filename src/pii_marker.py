"""Mark or redact PII entities in text."""

import os


def mark_pii(text: str, entities: list[dict], mode: str = "redact") -> str:
    """Replace PII spans in *text* based on *mode*.

    Modes
    -----
    redact    : replace span with [REDACTED:<CATEGORY>]
    highlight : wrap span with <<CATEGORY: original_text>>
    """
    # Process from end to start so earlier offsets stay correct
    for entity in sorted(entities, key=lambda e: e["offset"], reverse=True):
        start = entity["offset"]
        end = start + entity["length"]
        original = text[start:end]

        if mode == "redact":
            replacement = f"[REDACTED:{entity['category']}]"
        else:
            replacement = f"<<{entity['category']}: {original}>>"

        text = text[:start] + replacement + text[end:]

    return text


def save_marked_text(text: str, output_path: str) -> None:
    """Write *text* to *output_path*, creating directories if needed."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(text)
