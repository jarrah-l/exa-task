"""A small sentence-embedding model run in-process with ONNX Runtime, for value linking only.

Retrieval always uses the API embedder. This one exists so that, before the LLM parser answers, the
query can be matched against field-value vocabularies in a few milliseconds instead of a ~400 ms API
call (measured on the 5k corpus: bge-small reached about the same menu coverage as the API model).

The model directory holds an exported encoder, ``model.onnx`` (or any ``*.onnx``, also under ``onnx/``), and its
``tokenizer.json``, e.g. BAAI/bge-small-en-v1.5. Needs the optional extra ``local-values``.
"""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Sequence

import numpy as np


class OnnxEmbedder:
    """``embed(texts)`` -> L2-normalised float32 rows. ``pooling`` is "cls" (BGE models) or "mean"."""

    def __init__(self, model_dir: Path, pooling: str = "cls", max_length: int = 64, batch: int = 256):
        import onnxruntime
        from tokenizers import Tokenizer

        # model.onnx (Hugging Face exports), else any other .onnx there, e.g. fastembed's model_optimized.onnx.
        found = [model_dir / "model.onnx", model_dir / "onnx" / "model.onnx",
                 *sorted(model_dir.glob("*.onnx")), *sorted(model_dir.glob("onnx/*.onnx"))]
        model = next((p for p in found if p.exists()), None)
        if model is None:
            raise FileNotFoundError(f"no model.onnx under {model_dir}")
        self.name = model_dir.name
        self.tokenizer = Tokenizer.from_file(str(model_dir / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length)
        self.tokenizer.enable_padding()
        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = 2  # keeps a serving process from taking every core
        self.session = onnxruntime.InferenceSession(str(model), options, providers=["CPUExecutionProvider"])
        self.inputs = {i.name for i in self.session.get_inputs()}
        self.pooling = pooling
        self.batch = batch
        self._lock = threading.Lock()  # the tokenizer's padding settings are shared state

    def embed(self, texts: Sequence[str]) -> np.ndarray:
        out = [self._embed(list(texts[i : i + self.batch])) for i in range(0, len(texts), self.batch)]
        return np.concatenate(out) if out else np.zeros((0, 0), dtype=np.float32)

    def _embed(self, texts: list[str]) -> np.ndarray:
        with self._lock:
            enc = self.tokenizer.encode_batch(texts)
        ids = np.array([e.ids for e in enc], dtype=np.int64)
        mask = np.array([e.attention_mask for e in enc], dtype=np.int64)
        feed = {"input_ids": ids, "attention_mask": mask}
        if "token_type_ids" in self.inputs:
            feed["token_type_ids"] = np.zeros_like(ids)
        hidden = self.session.run(None, feed)[0]  # (batch, tokens, dim)
        if self.pooling == "cls":
            vectors = hidden[:, 0]
        else:
            vectors = (hidden * mask[..., None]).sum(1) / np.maximum(mask.sum(1, keepdims=True), 1)
        vectors = vectors.astype(np.float32)
        return vectors / np.maximum(np.linalg.norm(vectors, axis=1, keepdims=True), 1e-12)
