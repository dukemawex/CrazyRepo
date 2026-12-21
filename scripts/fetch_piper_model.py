from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
from urllib.request import Request, urlopen

BASE = "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/ljspeech/medium"
FILES = {
    "en_US-ljspeech-medium.onnx": "6f52a751e2349abe7a76735eb09dc1875298c77ea2342ffd2fef79ff81b87f22",
    "en_US-ljspeech-medium.onnx.json": "141d612cc0a95ed7efc1ca936b845c2364967f2e9217c5dbfcf69fc4d6c65860",
}


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def fetch(url: str, output: Path, expected: str | None = None) -> None:
    if output.is_file() and expected and digest(output) == expected:
        return
    request = Request(url, headers={"User-Agent": "YouTubeAutopilot/0.1"})
    with urlopen(request, timeout=300) as response:
        content = response.read()
    if expected and hashlib.sha256(content).hexdigest() != expected:
        raise RuntimeError(f"Checksum mismatch for {output.name}")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(content)
    if expected and digest(output) != expected:
        raise RuntimeError(f"Checksum verification failed for {output.name}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--directory", default=".cache/piper")
    args = parser.parse_args()
    directory = Path(args.directory).resolve()
    for name, expected in FILES.items():
        fetch(f"{BASE}/{name}", directory / name, expected)
        print(f"verified {name}")
    license_dir = directory.parent / "licenses"
    fetch(f"{BASE}/MODEL_CARD", license_dir / "piper-ljspeech-medium.MODEL_CARD")
    print("downloaded model card")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
