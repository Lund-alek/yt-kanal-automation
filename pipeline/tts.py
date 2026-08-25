import subprocess
import sys
import urllib.request
import wave
from pathlib import Path

from . import config

VOICE_BASE_URL = (
    "https://huggingface.co/rhasspy/piper-voices/resolve/main/"
    "en/en_US/lessac/medium/en_US-lessac-medium"
)


def ensure_voice_model():
    onnx_path = config.PIPER_VOICE_MODEL
    json_path = onnx_path.with_suffix(".onnx.json")
    if not onnx_path.exists():
        print(f"Downloading Piper voice model to {onnx_path} ...")
        urllib.request.urlretrieve(f"{VOICE_BASE_URL}.onnx", onnx_path)
    if not json_path.exists():
        urllib.request.urlretrieve(f"{VOICE_BASE_URL}.onnx.json", json_path)


def _piper_binary():
    venv_piper = Path(sys.executable).parent / "piper"
    return str(venv_piper) if venv_piper.exists() else "piper"


def synthesize(text, output_wav):
    ensure_voice_model()
    output_wav = Path(output_wav)
    output_wav.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            _piper_binary(),
            "--model", str(config.PIPER_VOICE_MODEL),
            "--output_file", str(output_wav),
        ],
        input=text.encode("utf-8"),
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return output_wav


def wav_duration_seconds(wav_path):
    with wave.open(str(wav_path), "rb") as wf:
        return wf.getnframes() / wf.getframerate()


def synthesize_beats(beats, out_dir):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    results = []
    for i, beat in enumerate(beats):
        wav_path = out_dir / f"beat_{i:02d}.wav"
        synthesize(beat["text"], wav_path)
        results.append({
            **beat,
            "wav_path": wav_path,
            "duration": wav_duration_seconds(wav_path),
        })
    return results
