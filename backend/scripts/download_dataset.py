"""Download and safely extract the official Twiggy Genie dataset."""

import argparse
import hashlib
import json
import shutil
import tempfile
import urllib.request
import zipfile
from pathlib import Path

DATASET_URL = (
    "https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797832421911-twiggy_genie_v1.zip"
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA_DIR = PROJECT_ROOT / "data" / "raw"

REQUIRED_FILES = {
    "restaurants.json",
    "restaurants.csv",
    "dishes.json",
    "dishes.csv",
    "intents.json",
    "README.md",
}

MAX_ARCHIVE_BYTES = 50 * 1024 * 1024
MAX_EXTRACTED_BYTES = 100 * 1024 * 1024


def sha256_file(path: Path) -> str:
    """Calculate a file's SHA-256 checksum."""

    digest = hashlib.sha256()

    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(65536), b""):
            digest.update(chunk)

    return digest.hexdigest()


def dataset_exists(directory: Path) -> bool:
    return all((directory / name).is_file() for name in REQUIRED_FILES)


def build_manifest(directory: Path) -> dict:
    return {
        "source": DATASET_URL,
        "files": {
            name: {
                "size_bytes": (directory / name).stat().st_size,
                "sha256": sha256_file(directory / name),
            }
            for name in sorted(REQUIRED_FILES)
        },
    }


def download_archive(destination: Path) -> None:
    request = urllib.request.Request(
        DATASET_URL,
        headers={"User-Agent": "TwiggyGenie/1.0"},
    )

    downloaded = 0

    with (
        urllib.request.urlopen(request, timeout=60) as response,
        destination.open("wb") as output,
    ):
        while chunk := response.read(65536):
            downloaded += len(chunk)

            if downloaded > MAX_ARCHIVE_BYTES:
                raise ValueError("Dataset archive exceeds size limit.")

            output.write(chunk)


def extract_archive(archive: Path, destination: Path) -> None:
    """Extract only the six expected files, ignoring archive paths."""

    destination.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(archive) as source:
        selected = {}

        for member in source.infolist():
            if member.is_dir():
                continue

            filename = Path(member.filename.replace("\\", "/")).name

            if filename not in REQUIRED_FILES:
                continue

            if filename in selected:
                raise ValueError(f"Duplicate archive member: {filename}")

            selected[filename] = member

        missing = REQUIRED_FILES - set(selected)

        if missing:
            raise ValueError(f"Missing dataset files: {sorted(missing)}")

        total_size = sum(member.file_size for member in selected.values())

        if total_size > MAX_EXTRACTED_BYTES:
            raise ValueError("Extracted dataset exceeds size limit.")

        for filename, member in selected.items():
            with (
                source.open(member) as input_file,
                (destination / filename).open("wb") as output_file,
            ):
                shutil.copyfileobj(input_file, output_file)


def download_dataset(
    directory: Path = DEFAULT_DATA_DIR,
    *,
    force: bool = False,
) -> dict:
    directory = directory.resolve()

    if dataset_exists(directory) and not force:
        print("Existing dataset retained.")

    else:
        with tempfile.TemporaryDirectory() as temporary:
            temporary_path = Path(temporary)
            archive = temporary_path / "dataset.zip"
            extracted = temporary_path / "extracted"

            print("Downloading official Twiggy Genie dataset...")

            download_archive(archive)
            extract_archive(archive, extracted)

            # Validate before replacing local dataset files.
            from scripts.validate_dataset import load_dataset

            load_dataset(extracted)

            directory.mkdir(parents=True, exist_ok=True)

            for filename in REQUIRED_FILES:
                shutil.copy2(
                    extracted / filename,
                    directory / filename,
                )

    manifest = build_manifest(directory)

    (directory / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n",
        encoding="utf-8",
    )

    print(f"Dataset available at: {directory}")

    for filename, metadata in manifest["files"].items():
        print(f"{filename}: {metadata['size_bytes']} bytes")

    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Download the Twiggy Genie dataset.")

    parser.add_argument(
        "--data-dir",
        type=Path,
        default=DEFAULT_DATA_DIR,
    )

    parser.add_argument(
        "--force",
        action="store_true",
        help="Download again even if local files exist.",
    )

    arguments = parser.parse_args()

    download_dataset(
        arguments.data_dir,
        force=arguments.force,
    )


if __name__ == "__main__":
    main()
