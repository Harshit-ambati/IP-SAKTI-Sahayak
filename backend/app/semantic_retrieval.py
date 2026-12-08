"""Optional CPU embeddings for approved provision discovery."""

from functools import lru_cache
from pathlib import Path
from threading import Lock
from typing import Protocol, Sequence


class Encoder(Protocol):
    def encode(self, texts: Sequence[str]) -> Sequence[Sequence[float]]: ...
    def encode_passages(self, texts: tuple[str, ...]) -> Sequence[Sequence[float]]: ...


@lru_cache(maxsize=1)
def load_encoder(model_dir: Path) -> "MiniLMEncoder":
    return MiniLMEncoder(model_dir)


class MiniLMEncoder:
    """Mean pool the pinned all-MiniLM-L6-v2 ONNX checkpoint and normalize on CPU."""

    def __init__(self, model_dir: Path):
        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer

        self.np = np
        self.tokenizer = Tokenizer.from_file(str(model_dir / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=256)
        self.tokenizer.enable_padding()
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        self.session = ort.InferenceSession(
            str(model_dir / "onnx/model_quint8_avx2.onnx"),
            sess_options=options,
            providers=["CPUExecutionProvider"],
        )
        self.lock = Lock()

    def encode(self, texts: Sequence[str]) -> tuple[tuple[float, ...], ...]:
        # Tokenizer padding and truncation are shared by concurrent requests.
        with self.lock:
            encoded = self.tokenizer.encode_batch(list(texts))
        np = self.np
        masks = np.asarray([row.attention_mask for row in encoded], dtype=np.int64)
        inputs = {
            "input_ids": np.asarray([row.ids for row in encoded], dtype=np.int64),
            "attention_mask": masks,
            "token_type_ids": np.asarray([row.type_ids for row in encoded], dtype=np.int64),
        }
        hidden, = self.session.run(["last_hidden_state"], inputs)
        weights = masks[..., None]
        pooled = (hidden * weights).sum(axis=1) / weights.sum(axis=1)
        normalized = pooled / np.maximum(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-12)
        return tuple(tuple(float(value) for value in vector) for vector in normalized)

    @lru_cache(maxsize=2)
    def encode_passages(self, texts: tuple[str, ...]) -> tuple[tuple[float, ...], ...]:
        # Cache corpus text only. User queries are never cached.
        return tuple(
            embedding
            for start in range(0, len(texts), 16)
            for embedding in self.encode(texts[start:start + 16])
        )
