from __future__ import annotations

import os
import hashlib
import math
import re
from pathlib import Path
from typing import Any

from .models import EvidenceRecord


class EvidenceStore:
    def __init__(self, persist_directory: str | Path):
        from langchain_chroma import Chroma

        using_openai = bool(os.getenv("OPENAI_API_KEY"))
        if using_openai:
            from langchain_openai import OpenAIEmbeddings
            embeddings = OpenAIEmbeddings(model=os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small"))
        else:
            embeddings = LocalHashEmbeddings()
        self.vectorstore = Chroma(
            collection_name="tracelens_openai" if using_openai else "tracelens_local",
            embedding_function=embeddings,
            persist_directory=str(persist_directory),
            collection_metadata={"hnsw:space": "cosine"},
        )

    def add(self, records: list[EvidenceRecord], batch_size: int = 200) -> int:
        from langchain_core.documents import Document

        for offset in range(0, len(records), batch_size):
            batch = records[offset:offset + batch_size]
            docs = [Document(page_content=item.searchable_text(), metadata=item.metadata()) for item in batch]
            self.vectorstore.add_documents(docs, ids=[item.evidence_id for item in batch])
        return len(records)

    def search(self, query: str, k: int = 8) -> list[tuple[Any, float]]:
        return self.vectorstore.similarity_search_with_relevance_scores(query, k=k)

    def count(self) -> int:
        return int(self.vectorstore._collection.count())

    def reset(self) -> None:
        self.vectorstore.delete_collection()


class LocalHashEmbeddings:
    """Small deterministic local embedding fallback for key-free demos."""

    dimension = 384

    def _embed(self, text: str) -> list[float]:
        vector = [0.0] * self.dimension
        tokens = re.findall(r"[a-z0-9_.:/-]+", text.lower())
        for token in tokens:
            digest = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
            value = int.from_bytes(digest, "big")
            vector[value % self.dimension] += 1.0 if value & 1 else -1.0
        norm = math.sqrt(sum(item * item for item in vector)) or 1.0
        return [item / norm for item in vector]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed(text)
