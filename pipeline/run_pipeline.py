import argparse
import json
import re
import sys
from datetime import datetime, timezone

from . import assemble, config, thumbnail, topics, tts, visuals, youtube_upload


def _slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60]


def _log_published(entry):
    log = []
    if config.PUBLISHED_LOG_FILE.exists():
        log = json.loads(config.PUBLISHED_LOG_FILE.read_text())
    log.append(entry)
    config.PUBLISHED_LOG_FILE.write_text(json.dumps(log, indent=2))


def run(script, video_type, dry_run=False):
    is_short = video_type == "short"
    width, height = (1080, 1920) if is_short else (1920, 1080)

    slug = _slug(script["title"])
    work_dir = config.STATE_DIR / "work" / slug
    output_path = config.OUTPUT_DIR / f"{slug}.mp4"
    thumb_path = config.OUTPUT_DIR / f"{slug}_thumb.jpg"

    print(f"[1/5] Generating voiceover for {len(script['beats'])} beats...")
    beats = tts.synthesize_beats(script["beats"], work_dir / "audio")

    print("[2/5] Generating AI images for each beat...")
    beats = visuals.generate_beat_images(beats, work_dir / "images", width=width, height=height)

    print("[3/5] Assembling video (ffmpeg)...")
    assemble.assemble_video(beats, output_path, is_short=is_short)

    print("[4/5] Generating thumbnail...")
    thumbnail.generate_thumbnail(script.get("topic", script["title"]), script["title"], thumb_path)

    if dry_run:
        print(f"[5/5] Dry run — skipping upload. Video: {output_path}  Thumbnail: {thumb_path}")
        return {"video_path": str(output_path), "thumbnail_path": str(thumb_path)}

    print("[5/5] Uploading to YouTube...")
    result = youtube_upload.upload_video(
        output_path,
        title=script["title"],
        description=script["description"],
        tags=script.get("tags", []),
        thumbnail_path=thumb_path,
        is_short=is_short,
    )

    topics.mark_topic_used(script.get("topic", script["title"]))
    _log_published({
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "type": video_type,
        "title": script["title"],
        "topic": script.get("topic"),
        **result,
    })

    print(f"Done: {result['url']} ({result['privacy_status']})")
    return result


def main():
    parser = argparse.ArgumentParser(description="Run one full video generation + upload.")
    parser.add_argument("--type", choices=["short", "long"], required=True)
    parser.add_argument("--script", default=None, help="Path to script JSON (default: state/current_script.json)")
    parser.add_argument("--dry-run", action="store_true", help="Skip the YouTube upload step")
    args = parser.parse_args()

    script_path = args.script and config.ROOT / args.script or config.CURRENT_SCRIPT_FILE
    if not script_path.exists():
        print(f"Script file not found: {script_path}", file=sys.stderr)
        sys.exit(1)
    script = json.loads(script_path.read_text())

    run(script, args.type, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
