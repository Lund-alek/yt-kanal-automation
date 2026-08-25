from pathlib import Path

import torch

from . import config

STYLE_SUFFIX = (
    ", minimalist symbolic illustration, bold flat shapes, warm golden-hour color palette, "
    "clean composition, no readable text, avoid close-up faces and hands"
)

_pipe = None


def _get_pipeline():
    global _pipe
    if _pipe is None:
        from diffusers import AutoPipelineForText2Image

        device = "mps" if torch.backends.mps.is_available() else "cpu"
        dtype = torch.float16 if device == "mps" else torch.float32
        _pipe = AutoPipelineForText2Image.from_pretrained(
            config.SD_MODEL_ID, torch_dtype=dtype
        )
        _pipe.to(device)
    return _pipe


def generate_image(prompt, output_path, width=1024, height=1024):
    # Cap generation resolution to keep SDXL well within MPS memory limits on 16GB
    # machines (~1024x1024 total pixels is the sweet spot the model was trained at).
    # The caller can still ask for a larger final video frame — assemble.py's Ken
    # Burns filter upscales from this size, so quality loss is negligible.
    scale = (1024 * 1024 / (width * height)) ** 0.5
    gen_width = max(8, int(width * min(scale, 1.0) // 8 * 8))
    gen_height = max(8, int(height * min(scale, 1.0) // 8 * 8))

    pipe = _get_pipeline()
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    image = pipe(
        prompt=prompt + STYLE_SUFFIX,
        num_inference_steps=4,
        guidance_scale=0.0,
        width=gen_width,
        height=gen_height,
    ).images[0]
    image.save(output_path)
    if torch.backends.mps.is_available():
        torch.mps.empty_cache()
    return output_path


def generate_beat_images(beats, out_dir, width=1024, height=1024):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    results = []
    for i, beat in enumerate(beats):
        img_path = out_dir / f"beat_{i:02d}.png"
        generate_image(beat.get("image_prompt", beat["text"]), img_path, width, height)
        results.append({**beat, "image_path": img_path})
    return results
