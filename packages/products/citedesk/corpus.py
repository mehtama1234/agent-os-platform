"""Versioned multi-document corpus with SHA-256 pinning and temporal effective dates."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Iterable, Mapping


_SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")


def compute_sha256(text: str) -> str:
    """Return the 64-character lowercase hexadecimal SHA-256 digest of UTF-8 text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def parse_iso_timestamp(value: str | datetime) -> datetime:
    """Parse an ISO-8601 timestamp string into a timezone-aware UTC datetime."""
    if isinstance(value, datetime):
        dt = value
    else:
        raw = value.strip()
        if raw.endswith("Z"):
            raw = raw[:-1] + "+00:00"
        dt = datetime.fromisoformat(raw)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _normalize_ref_tokens(text: str) -> list[str]:
    return [tok for tok in re.split(r"[^a-z0-9]+", text.lower()) if tok]


@dataclass(frozen=True)
class CorpusDocument:
    """Immutable versioned document with pinned SHA-256 digest and effective window."""

    doc_id: str
    text: str
    sha256: str
    effective_from: str | None = None
    effective_until: str | None = None
    topic: str | None = None
    title: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def content_sha256(self) -> str:
        """SHA-256 computed directly from the document text."""
        return compute_sha256(self.text)

    def is_active_at(self, as_of: str | datetime) -> bool:
        """Return True if the document is in effect at the given timestamp."""
        target = parse_iso_timestamp(as_of)
        if self.effective_from is not None and target < parse_iso_timestamp(self.effective_from):
            return False
        if self.effective_until is not None and target > parse_iso_timestamp(self.effective_until):
            return False
        return True

    def to_dict(self) -> dict[str, Any]:
        """Serialize document to a JSON-friendly dictionary."""
        data: dict[str, Any] = {
            "doc_id": self.doc_id,
            "sha256": self.sha256,
            "text": self.text,
        }
        if self.effective_from is not None:
            data["effective_from"] = self.effective_from
        if self.effective_until is not None:
            data["effective_until"] = self.effective_until
        if self.topic is not None:
            data["topic"] = self.topic
        if self.title is not None:
            data["title"] = self.title
        if self.metadata:
            data["metadata"] = dict(self.metadata)
        return data


class VersionedCorpus:
    """In-memory versioned document store supporting SHA-256 pinning and temporal queries."""

    def __init__(self, documents: Iterable[Mapping[str, Any] | CorpusDocument] = ()) -> None:
        self._documents: list[CorpusDocument] = []
        self._by_id: dict[str, CorpusDocument] = {}
        for item in documents:
            self.add_document(item)

    @classmethod
    def from_fixture(
        cls,
        documents: Iterable[Mapping[str, Any] | CorpusDocument] | Mapping[str, Any],
    ) -> VersionedCorpus:
        """Construct a VersionedCorpus from a fixture document list or full fixture dict."""
        if isinstance(documents, Mapping) and "documents" in documents:
            raw_docs = documents["documents"]
        else:
            raw_docs = documents
        return cls(documents=raw_docs)

    def add_document(self, item: Mapping[str, Any] | CorpusDocument) -> CorpusDocument:
        """Validate, hash-pin if needed, and register a document in the corpus."""
        if isinstance(item, CorpusDocument):
            doc = item
        else:
            doc_id = str(item["doc_id"])
            text = str(item["text"])
            raw_sha = item.get("sha256")
            if isinstance(raw_sha, str) and _SHA256_RE.fullmatch(raw_sha.strip()):
                sha256 = raw_sha.strip().lower()
            else:
                sha256 = compute_sha256(text)
            known_keys = {
                "doc_id",
                "text",
                "sha256",
                "effective_from",
                "effective_until",
                "topic",
                "title",
                "metadata",
            }
            extra_meta = {k: v for k, v in item.items() if k not in known_keys}
            if isinstance(item.get("metadata"), Mapping):
                extra_meta = {**dict(item["metadata"]), **extra_meta}
            doc = CorpusDocument(
                doc_id=doc_id,
                text=text,
                sha256=sha256,
                effective_from=item.get("effective_from"),
                effective_until=item.get("effective_until"),
                topic=item.get("topic"),
                title=item.get("title"),
                metadata=extra_meta,
            )

        if doc.doc_id in self._by_id:
            self._documents = [d for d in self._documents if d.doc_id != doc.doc_id]
        self._documents.append(doc)
        self._by_id[doc.doc_id] = doc
        return doc

    def __len__(self) -> int:
        return len(self._documents)

    def __contains__(self, doc_id: object) -> bool:
        return doc_id in self._by_id

    def get(self, doc_id: str) -> CorpusDocument | None:
        """Look up a document by its exact doc_id."""
        return self._by_id.get(doc_id)

    def all_documents(self) -> list[CorpusDocument]:
        """Return all registered documents in insertion order."""
        return list(self._documents)

    def as_dict(self) -> dict[str, dict[str, Any]]:
        """Return a mapping of doc_id -> serialized document dict."""
        return {doc.doc_id: doc.to_dict() for doc in self._documents}

    def active_at(self, as_of: str | datetime) -> list[CorpusDocument]:
        """Return all documents active at the specified ISO-8601 timestamp."""
        target = parse_iso_timestamp(as_of)
        return [doc for doc in self._documents if doc.is_active_at(target)]

    def find_by_reference(
        self,
        reference: str,
        *,
        exclude_doc_ids: set[str] | None = None,
    ) -> list[CorpusDocument]:
        """Resolve a textual cross-reference (e.g. 'Exhibit 21.4') to matching documents."""
        excluded = exclude_doc_ids or set()
        ref_clean = reference.strip()
        ref_lower = ref_clean.lower()
        ref_tokens = _normalize_ref_tokens(ref_clean)
        if not ref_tokens:
            return []

        scored: list[tuple[int, int, CorpusDocument]] = []
        for idx, doc in enumerate(self._documents):
            if doc.doc_id in excluded:
                continue
            score = 0
            doc_id_tokens = _normalize_ref_tokens(doc.doc_id)
            text_lower = doc.text.lower()
            title_lower = (doc.title or "").lower()

            if text_lower.startswith(ref_lower) or title_lower.startswith(ref_lower):
                score += 10
            elif ref_lower in text_lower or ref_lower in title_lower:
                score += 6

            if all(tok in doc_id_tokens for tok in ref_tokens):
                score += 8
            elif ref_tokens and ref_tokens[0] in doc_id_tokens and any(
                tok in doc_id_tokens for tok in ref_tokens[1:]
            ):
                score += 4

            if score > 0:
                scored.append((score, -idx, doc))

        scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
        return [doc for _, _, doc in scored]
