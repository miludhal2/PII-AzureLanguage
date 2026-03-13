"""PII detection in text using Azure AI Language Service."""

import re

from azure.ai.textanalytics import TextAnalyticsClient
from azure.identity import DefaultAzureCredential


def create_language_client(endpoint: str) -> TextAnalyticsClient:
    """Return a Text Analytics client authenticated via Entra ID."""
    credential = DefaultAzureCredential()
    return TextAnalyticsClient(endpoint=endpoint, credential=credential)


def detect_pii(
    client: TextAnalyticsClient,
    text: str,
    language: str = "",
    exclude_categories: list[str] | None = None,
    confidence_threshold: float = 0.0,
    whitelist: dict | None = None,
) -> list[dict]:
    """Detect PII entities in *text* and return a list of entity dicts.

    Each dict contains: text, category, subcategory, confidence_score, offset, length.
    Entities whose category is in *exclude_categories* are silently skipped.
    Entities below *confidence_threshold* are also skipped.
    Entities matching *whitelist* entries (exact strings or regex patterns) are skipped.

    When *language* is empty (default), the service auto-detects the language,
    which is appropriate for multilingual documents.
    """
    kwargs = {}
    if language:
        kwargs["language"] = language
    response = client.recognize_pii_entities([text], **kwargs)
    result = response[0]

    if result.is_error:
        raise RuntimeError(f"PII detection failed: {result.error.message}")

    entities = []
    for entity in result.entities:
        # Skip categories the caller wants excluded
        if exclude_categories and entity.category in exclude_categories:
            continue

        # Skip low-confidence detections
        if entity.confidence_score < confidence_threshold:
            continue

        # Skip whitelisted terms
        if whitelist and _is_whitelisted(entity.text, whitelist):
            continue

        entities.append(
            {
                "text": entity.text,
                "category": entity.category,
                "subcategory": entity.subcategory or "",
                "confidence_score": entity.confidence_score,
                "offset": entity.offset,
                "length": entity.length,
            }
        )

    return entities


def _is_whitelisted(entity_text: str, whitelist: dict) -> bool:
    """Return True if *entity_text* matches any whitelist entry."""
    cleaned = entity_text.strip()
    # Test the full text AND each individual line (handles OCR line breaks)
    candidates = [cleaned] + [
        line.strip() for line in cleaned.splitlines() if line.strip()
    ]

    exact = whitelist.get("exact", [])
    patterns = whitelist.get("patterns", [])

    for candidate in candidates:
        if any(candidate.upper() == term.upper() for term in exact):
            return True
        for pattern in patterns:
            if re.match(pattern, candidate, re.IGNORECASE):
                return True

    return False
