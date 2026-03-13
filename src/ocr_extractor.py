"""OCR text extraction from images using Azure AI Vision Read API."""

import os
import time

import requests as req_lib
from azure.cognitiveservices.vision.computervision import ComputerVisionClient
from azure.identity import DefaultAzureCredential

SUPPORTED_EXTENSIONS = (".jpg", ".jpeg", ".png", ".bmp", ".tiff")
_COGNITIVE_SCOPE = "https://cognitiveservices.azure.com/.default"


class _EntraCredentialAdapter:
    """Adapt DefaultAzureCredential for the older msrest-based SDK."""

    def __init__(self):
        self._credential = DefaultAzureCredential()

    def signed_session(self, session=None):
        if session is None:
            session = req_lib.Session()
        token = self._credential.get_token(_COGNITIVE_SCOPE)
        session.headers["Authorization"] = f"Bearer {token.token}"
        return session


def create_vision_client(endpoint: str) -> ComputerVisionClient:
    """Return a Computer Vision client authenticated via Entra ID."""
    return ComputerVisionClient(endpoint, _EntraCredentialAdapter())


def extract_text_from_image(client: ComputerVisionClient, image_path: str) -> str:
    """Submit an image to the Read API, poll for completion, and return the text."""
    with open(image_path, "rb") as stream:
        response = client.read_in_stream(stream, raw=True)

    # Get the operation ID from the response header
    operation_id = response.headers["Operation-Location"].split("/")[-1]

    # Poll until the read operation finishes
    while True:
        result = client.get_read_result(operation_id)
        if result.status.lower() not in ("notstarted", "running"):
            break
        time.sleep(1)

    # Collect all recognized lines
    lines = []
    if result.status.lower() == "succeeded":
        for page in result.analyze_result.read_results:
            for line in page.lines:
                lines.append(line.text)

    return "\n".join(lines)


def process_images(
    input_dir: str, output_dir: str, client: ComputerVisionClient
) -> list[str]:
    """Extract text from every image in *input_dir* and write .txt files to *output_dir*.

    Returns the list of output file paths.
    """
    os.makedirs(output_dir, exist_ok=True)
    output_paths = []

    for filename in sorted(os.listdir(input_dir)):
        if not filename.lower().endswith(SUPPORTED_EXTENSIONS):
            continue

        image_path = os.path.join(input_dir, filename)
        text = extract_text_from_image(client, image_path)

        base_name = os.path.splitext(filename)[0]
        output_path = os.path.join(output_dir, f"{base_name}.txt")

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(text)

        output_paths.append(output_path)
        print(f"[OCR] {filename} -> {base_name}.txt")

    return output_paths
