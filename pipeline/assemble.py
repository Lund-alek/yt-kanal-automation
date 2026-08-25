import random
import subprocess
import tempfile
from pathlib import Path

from . import config

FPS = 30

# The default Homebrew `ffmpeg` formula ships without libass/freetype, so it can't
# burn subtitles. `ffmpeg-full` (keg-only) has those. Prefer it if present.
_FULL_FFMPEG = Path("/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg")
FFMPEG = str(_FULL_FFMPEG) if _FULL_FFMPEG.exists() else "ffmpeg"


def _run(cmd):
    cmd = [FFMPEG if c == "ffmpeg" else c for c in cmd]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _ken_burns_clip(image_path, duration, width, height, out_path):
    frames = int(FPS * duration)
    zoom_expr = "min(zoom+0.0015,1.3)"
    vf = (
        f"scale={width * 2}:{height * 2},"
        f"zoompan=z='{zoom_expr}':d={frames}:s={width}x{height}:fps={FPS},"
        "format=yuv420p"
    )
    _run([
        "ffmpeg", "-y", "-loop", "1", "-i", str(image_path),
        "-vf", vf, "-t", str(duration), "-an",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", str(out_path),
    ])


def _mux_audio(video_path, wav_path, out_path):
    _run([
        "ffmpeg", "-y", "-i", str(video_path), "-i", str(wav_path),
        "-c:v", "copy", "-c:a", "aac", "-shortest", str(out_path),
    ])


def _concat(clip_paths, out_path):
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        for p in clip_paths:
            f.write(f"file '{Path(p).resolve()}'\n")
        list_path = f.name
    _run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", list_path,
        "-c", "copy", str(out_path),
    ])


def _srt_timestamp(seconds):
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds - int(seconds)) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _split_words(text, max_words=8):
    words = text.split()
    return [" ".join(words[i:i + max_words]) for i in range(0, len(words), max_words)]


def _write_srt(beats, srt_path):
    lines = []
    idx = 1
    t = 0.0
    for beat in beats:
        chunks = _split_words(beat["text"]) or [beat["text"]]
        chunk_dur = beat["duration"] / len(chunks)
        for chunk in chunks:
            start, end = t, t + chunk_dur
            lines.append(str(idx))
            lines.append(f"{_srt_timestamp(start)} --> {_srt_timestamp(end)}")
            lines.append(chunk)
            lines.append("")
            idx += 1
            t = end
    Path(srt_path).write_text("\n".join(lines))


def _burn_subtitles(video_path, srt_path, out_path):
    style = "FontName=Arial,FontSize=22,PrimaryColour=&HFFFFFF&,OutlineColour=&H000000&,BorderStyle=1,Outline=2,Alignment=2,MarginV=60"
    _run([
        "ffmpeg", "-y", "-i", str(video_path),
        "-vf", f"subtitles={Path(srt_path).resolve()}:force_style='{style}'",
        "-c:a", "copy", str(out_path),
    ])


def _pick_music():
    tracks = list(config.MUSIC_DIR.glob("*.mp3")) + list(config.MUSIC_DIR.glob("*.m4a"))
    return random.choice(tracks) if tracks else None


def _mix_music(video_path, music_path, out_path):
    _run([
        "ffmpeg", "-y", "-i", str(video_path), "-stream_loop", "-1", "-i", str(music_path),
        "-filter_complex",
        "[1:a]volume=0.10[bgm];[0:a][bgm]amix=inputs=2:duration=first:dropout_transition=2[aout]",
        "-map", "0:v", "-map", "[aout]",
        "-c:v", "copy", "-c:a", "aac", "-shortest", str(out_path),
    ])


def assemble_video(beats, output_path, is_short):
    width, height = (1080, 1920) if is_short else (1920, 1080)

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        clip_paths = []
        for i, beat in enumerate(beats):
            silent = tmp / f"silent_{i:02d}.mp4"
            clip = tmp / f"clip_{i:02d}.mp4"
            _ken_burns_clip(beat["image_path"], beat["duration"], width, height, silent)
            _mux_audio(silent, beat["wav_path"], clip)
            clip_paths.append(clip)

        concatenated = tmp / "concatenated.mp4"
        _concat(clip_paths, concatenated)

        srt_path = tmp / "captions.srt"
        _write_srt(beats, srt_path)
        captioned = tmp / "captioned.mp4"
        _burn_subtitles(concatenated, srt_path, captioned)

        music_path = _pick_music()
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        if music_path:
            _mix_music(captioned, music_path, output_path)
        else:
            captioned.replace(output_path)

    return output_path
