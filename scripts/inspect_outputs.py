from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("run_dir")
    args = parser.parse_args()
    run_dir = Path(args.run_dir).resolve()
    summaries = []
    valid = True
    for metadata_path in sorted(run_dir.rglob("metadata.json")):
        video_dir = metadata_path.parent
        metadata = load(metadata_path)
        context = load(video_dir / "org_context.json")
        qa = load(video_dir / "qa.json")
        review = load(video_dir / "review.json")
        publication = load(video_dir / "publication.json")
        media = load(video_dir / "media.json")
        probe = subprocess.run([
            "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video_dir / "video.mp4")
        ], capture_output=True, text=True, check=False)
        streams = json.loads(probe.stdout).get("streams", []) if probe.returncode == 0 else []
        message_path = video_dir / "organizational_messages.jsonl"
        departments = []
        if message_path.is_file():
            departments = [json.loads(line)["department"] for line in message_path.read_text(encoding="utf-8").splitlines()]
        consistent = (
            context["run_id"] == review["run_id"] == publication["run_id"]
            and context["channel"] == review["channel"] == metadata["channel"]
            and context.get("trend_id") == review["trend_id"] == metadata["source"]["trend_id"]
            and qa["status"] == "pass"
            and review["human_review"]["status"] == "pending"
            and review["human_review"]["approved"] is False
            and publication["upload_attempted"] is False
            and metadata["upload_status"] == "not_uploaded"
        )
        valid = valid and consistent and probe.returncode == 0
        summaries.append({
            "video_dir": str(video_dir),
            "consistent": consistent,
            "qa_status": qa["status"],
            "human_review": review["human_review"]["status"],
            "upload_attempted": publication["upload_attempted"],
            "duration_seconds": float(media["ffprobe"]["format"]["duration"]),
            "streams": [{
                "type": stream.get("codec_type"),
                "codec": stream.get("codec_name"),
                "width": stream.get("width"),
                "height": stream.get("height"),
                "sample_rate": stream.get("sample_rate"),
            } for stream in streams],
            "audio_levels": media["audio_levels"],
            "department_flow": departments,
            "source_url": metadata["source"]["url"],
        })
    print(json.dumps({"status": "pass" if valid and summaries else "fail", "videos": summaries}, indent=2))
    return 0 if valid and summaries else 1


if __name__ == "__main__":
    raise SystemExit(main())
