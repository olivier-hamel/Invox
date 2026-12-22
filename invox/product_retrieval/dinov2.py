"""Shared JPEG/PNG to DINOv2 Small embedding pipeline."""

import struct
from array import array
from functools import cached_property
from io import BytesIO
from typing import TYPE_CHECKING

import numpy as np
from PIL import Image, ImageOps

from .service import RetrievalError
from .weights import SHA256, model_directory, verify

if TYPE_CHECKING:
    from transformers import Dinov2Model

DIMENSION = 384
PREPROCESSING = "exif-rgb-bicubic256-center224-imagenet-cls-l2-v1"
SHORT_EDGE = 256
CROP_SIZE = 224
MAX_PIXELS = 40_000_000
RGB_MAX = 255
MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)


def _crop(image_bytes: bytes) -> Image.Image:
    try:
        with Image.open(BytesIO(image_bytes), formats=("JPEG", "PNG")) as source:
            if source.width * source.height > MAX_PIXELS or getattr(
                source, "is_animated", False
            ):
                raise ValueError("Unsupported dimensions or animation")
            image = ImageOps.exif_transpose(source).convert("RGB")
            short = min(image.size)
            width, height = (size * SHORT_EDGE // short for size in image.size)
            if width * height > MAX_PIXELS:
                raise ValueError("Excessive aspect ratio")
            resized = image.resize((width, height), Image.Resampling.BICUBIC)
            x, y = (width - CROP_SIZE) // 2, (height - CROP_SIZE) // 2
            return resized.crop((x, y, x + CROP_SIZE, y + CROP_SIZE))
    except (
        OSError,
        ValueError,
        SyntaxError,
        struct.error,
        Image.DecompressionBombError,
    ) as exc:
        raise RetrievalError(
            "invalid_image", "Expected a readable still JPEG or PNG within the pixel limit."
        ) from exc


class Dinov2Encoder:
    @cached_property
    def _model(self) -> "Dinov2Model":
        from transformers import Dinov2Model

        directory = model_directory()
        for name, digest in SHA256.items():
            verify(directory / name, digest)
        model: Dinov2Model = (
            Dinov2Model.from_pretrained(directory, local_files_only=True, use_safetensors=True)
            .cpu()
            .eval()
        )
        return model

    def encode(self, image_bytes: bytes) -> array[float]:
        crop = _crop(image_bytes)
        pixels = (np.asarray(crop, dtype=np.float32) / RGB_MAX - MEAN) / STD

        import torch

        with torch.inference_mode():
            batch = torch.from_numpy(pixels).permute(2, 0, 1).unsqueeze(0)
            cls = self._model(pixel_values=batch).last_hidden_state[0, 0].float()
            norm = cls.norm()
            if cls.shape != (DIMENSION,) or not norm.isfinite() or norm <= 0:
                raise RetrievalError("invalid_embedding", "Invalid DINOv2 output.")
            return array("f", (cls / norm).tolist())
