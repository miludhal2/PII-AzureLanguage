"""Pipeline orchestrator: OCR -> PII Detection -> PII Marking."""

import os
import sys

import yaml

# Allow imports from the src/ directory when running as `python src/main.py`
sys.path.insert(0, os.path.dirname(__file__))

from ocr_extractor import create_vision_client, process_images
from pii_detector import create_language_client, detect_pii
from pii_marker import mark_pii, save_marked_text

# Resolve paths relative to the project root (one level above src/)
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CONFIG_PATH = os.path.join(PROJECT_ROOT, "config", "config_cloud.yaml")
IMAGE_DIR = os.path.join(PROJECT_ROOT, "assets", "reference-images")
TEXT_DIR = os.path.join(PROJECT_ROOT, "output", "extracted_text")
PII_DIR = os.path.join(PROJECT_ROOT, "output", "pii_results")


def load_config(path: str) -> dict:
    """Read the YAML configuration file."""
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def run_ocr(config: dict) -> None:
    """Step 1 — extract text from every image and save as .txt."""
    vision_cfg = config["azure_vision"]
    client = create_vision_client(vision_cfg["endpoint"])
    process_images(IMAGE_DIR, TEXT_DIR, client)


def run_pii_pipeline(config: dict) -> None:
    """Steps 2 & 3 — detect PII in each text file, then mark and save."""
    lang_cfg = config["azure_pii_detection"]
    client = create_language_client(lang_cfg["azure_endpoint"])
    exclude = lang_cfg.get("exclude_categories", [])
    threshold = lang_cfg.get("confidence_threshold", 0.0)
    whitelist = lang_cfg.get("whitelist", {})

    for filename in sorted(os.listdir(TEXT_DIR)):
        if not filename.endswith(".txt"):
            continue

        filepath = os.path.join(TEXT_DIR, filename)
        with open(filepath, "r", encoding="utf-8") as f:
            text = f.read()

        if not text.strip():
            print(f"[SKIP] {filename} (empty)")
            continue

        # Step 2 — detect
        entities = detect_pii(
            client, text,
            exclude_categories=exclude,
            confidence_threshold=threshold,
            whitelist=whitelist,
        )
        print(f"[PII]  {filename}: {len(entities)} entities found")
        for e in entities:
            print(
                f"       {e['category']}: \"{e['text']}\" "
                f"(confidence: {e['confidence_score']:.2f})"
            )

        # Step 3 — mark and save
        marked = mark_pii(text, entities, mode="redact")
        save_marked_text(marked, os.path.join(PII_DIR, filename))
        print(f"[MARK] -> {filename}")


def main() -> None:
    config = load_config(CONFIG_PATH)
    run_ocr(config)
    run_pii_pipeline(config)


if __name__ == "__main__":
    main()
