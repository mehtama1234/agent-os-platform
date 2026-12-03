"""Multi-hop provenance engine, temporal policy resolver, and claim-to-span grounding verifier."""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any, Mapping, Sequence

from .corpus import CorpusDocument, VersionedCorpus, compute_sha256, parse_iso_timestamp

_STOPWORDS = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "for",
        "from",
        "has",
        "have",
        "in",
        "including",
        "is",
        "it",
        "its",
        "of",
        "on",
        "or",
        "that",
        "the",
        "their",
        "this",
        "to",
        "was",
        "were",
        "what",
        "which",
        "with",
    }
)

_CROSS_REF_RE = re.compile(
    r"\b(?:Exhibit|Appendix|Schedule|Annex|Addendum|Section|Note|Policy)\s+[A-Za-z0-9]+(?:\.[A-Za-z0-9]+)*",
    re.IGNORECASE,
)

_USD_MILLIONS_RE = re.compile(r"\$(\d+(?:\.\d+)?)\s*M\b", re.IGNORECASE)
_NUMBER_TOKEN_RE = re.compile(r"(?:\$\s*)?\d+(?:,\d{3})*(?:\.\d+)?(?:\s*[MBK%]|\s*cents)?", re.IGNORECASE)
_SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")


def _tokenize(text: str) -> set[str]:
    return {
        tok
        for tok in re.findall(r"[a-z0-9]+", text.lower())
        if len(tok) > 1 and tok not in _STOPWORDS
    }


def _split_verbatim_sentences(text: str) -> list[str]:
    """Split text into sentences while guaranteeing every returned piece is a verbatim substring."""
    parts = [part.strip() for part in re.split(r"(?<=[.!?])\s+", text.strip()) if part.strip()]
    verbatim = [p for p in parts if p in text]
    return verbatim if verbatim else [text]


def _extract_cross_references(text: str) -> list[str]:
    seen: set[str] = set()
    refs: list[str] = []
    for match in _CROSS_REF_RE.finditer(text):
        ref = match.group(0).strip()
        key = ref.lower()
        if key not in seen:
            seen.add(key)
            refs.append(ref)
    return refs


def _extract_numeric_signatures(text: str) -> list[tuple[str, float]]:
    """Extract normalized (canonical_str, float_value) tuples for numbers in text."""
    results: list[tuple[str, float]] = []
    for match in _NUMBER_TOKEN_RE.finditer(text):
        raw = match.group(0).strip()
        normalized = re.sub(r"\s+", "", raw).lower().replace(",", "")
        num_match = re.search(r"\d+(?:\.\d+)?", normalized)
        if not num_match:
            continue
        val = float(num_match.group(0))
        results.append((normalized, val))
    return results


def _normalize_corpus_map(
    corpus_docs: VersionedCorpus | Mapping[str, Any] | Sequence[Mapping[str, Any]],
) -> dict[str, tuple[str, str]]:
    """Return {doc_id: (text, expected_sha256)} from flexible corpus_docs inputs."""
    normalized: dict[str, tuple[str, str]] = {}
    if isinstance(corpus_docs, VersionedCorpus):
        for doc in corpus_docs.all_documents():
            normalized[doc.doc_id] = (doc.text, doc.sha256.lower())
        return normalized

    if isinstance(corpus_docs, Mapping):
        for doc_id, value in corpus_docs.items():
            if isinstance(value, CorpusDocument):
                normalized[str(doc_id)] = (value.text, value.sha256.lower())
            elif isinstance(value, str):
                normalized[str(doc_id)] = (value, compute_sha256(value))
            elif isinstance(value, Mapping):
                text = str(value.get("text", ""))
                raw_sha = value.get("sha256")
                sha = (
                    raw_sha.strip().lower()
                    if isinstance(raw_sha, str) and _SHA256_RE.fullmatch(raw_sha.strip())
                    else compute_sha256(text)
                )
                normalized[str(doc_id)] = (text, sha)
        return normalized

    for item in corpus_docs:
        doc_id = str(item["doc_id"])
        text = str(item.get("text", ""))
        raw_sha = item.get("sha256")
        sha = (
            raw_sha.strip().lower()
            if isinstance(raw_sha, str) and _SHA256_RE.fullmatch(raw_sha.strip())
            else compute_sha256(text)
        )
        normalized[doc_id] = (text, sha)
    return normalized


def verify_claim_grounding(
    claims: Sequence[Mapping[str, Any]],
    corpus_docs: VersionedCorpus | Mapping[str, Any] | Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Verify every claim is backed by exact SHA-256 pinned verbatim source spans.

    Rejects any claim with:
    - missing or empty citations,
    - unknown doc_id, invalid/mismatched 64-char SHA-256, or non-verbatim span,
    - numeric values absent from its verified spans (and not an exact sum across verified spans),
    - non-numeric factual claims lacking lexical support in its verified spans.
    """
    doc_map = _normalize_corpus_map(corpus_docs)
    verified_claims: list[dict[str, Any]] = []
    ungrounded_claims: list[dict[str, Any]] = []

    for idx, entry in enumerate(claims):
        claim_text = str(entry.get("claim", "")).strip()
        citations = entry.get("citations") or []

        if not claim_text:
            ungrounded_claims.append(
                {"index": idx, "claim": claim_text, "reason": "empty_claim_text"}
            )
            continue

        if not citations:
            ungrounded_claims.append(
                {"index": idx, "claim": claim_text, "reason": "missing_citations"}
            )
            continue

        valid_spans: list[str] = []
        citation_errors: list[str] = []

        for cite in citations:
            doc_id = cite.get("doc_id") or cite.get("source_id")
            sha256 = str(cite.get("sha256", "")).strip().lower()
            span = str(cite.get("span", ""))

            if not doc_id or str(doc_id) not in doc_map:
                citation_errors.append(f"unknown_doc_id:{doc_id}")
                continue
            doc_text, expected_sha = doc_map[str(doc_id)]
            computed_sha = compute_sha256(doc_text)
            if not _SHA256_RE.fullmatch(sha256) or sha256 not in {expected_sha, computed_sha}:
                citation_errors.append(f"sha256_mismatch:{doc_id}")
                continue
            if not span or span not in doc_text:
                citation_errors.append(f"span_not_verbatim:{doc_id}")
                continue
            valid_spans.append(span)

        if citation_errors or not valid_spans:
            ungrounded_claims.append(
                {
                    "index": idx,
                    "claim": claim_text,
                    "reason": "; ".join(citation_errors) or "no_valid_citations",
                }
            )
            continue

        claim_nums = _extract_numeric_signatures(claim_text)
        if claim_nums:
            span_sigs: list[tuple[str, float]] = []
            span_usd_millions: list[float] = []
            for span in valid_spans:
                span_sigs.extend(_extract_numeric_signatures(span))
                for m in _USD_MILLIONS_RE.finditer(span):
                    span_usd_millions.append(float(m.group(1)))

            span_norm_set = {sig[0] for sig in span_sigs}
            span_val_set = {sig[1] for sig in span_sigs}
            sum_usd_millions = sum(span_usd_millions) if len(span_usd_millions) >= 2 else None

            missing_numbers: list[str] = []
            for norm, val in claim_nums:
                if norm in span_norm_set or val in span_val_set:
                    continue
                if sum_usd_millions is not None and abs(val - sum_usd_millions) < 1e-6:
                    continue
                missing_numbers.append(norm)

            if missing_numbers:
                ungrounded_claims.append(
                    {
                        "index": idx,
                        "claim": claim_text,
                        "reason": f"ungrounded_numeric_values:{','.join(missing_numbers)}",
                    }
                )
                continue
        else:
            claim_tokens = _tokenize(claim_text)
            span_tokens = set().union(*(_tokenize(s) for s in valid_spans))
            if claim_tokens and not (claim_tokens & span_tokens):
                ungrounded_claims.append(
                    {
                        "index": idx,
                        "claim": claim_text,
                        "reason": "no_lexical_support_in_spans",
                    }
                )
                continue

        verified_claims.append({"index": idx, "claim": claim_text, "citations": list(citations)})

    total = len(claims)
    return {
        "verified": len(ungrounded_claims) == 0 and total > 0,
        "verified_claims": verified_claims,
        "ungrounded_claims": ungrounded_claims,
        "total_claims": total,
        "ungrounded_rate": (len(ungrounded_claims) / total) if total > 0 else 0.0,
    }


class MultiHopProvenanceEngine:
    """Multi-hop cross-reference resolver and temporal policy engine over VersionedCorpus."""

    def __init__(self, corpus: VersionedCorpus) -> None:
        self.corpus = corpus

    def _select_best_span(self, doc: CorpusDocument, question_tokens: set[str]) -> str:
        sentences = _split_verbatim_sentences(doc.text)
        best_sentence = sentences[0]
        best_score = -1.0
        for idx, sentence in enumerate(sentences):
            sent_tokens = _tokenize(sentence)
            overlap = len(sent_tokens & question_tokens)
            has_money = 3.0 if "$" in sentence else 0.0
            has_number = 1.0 if re.search(r"\d", sentence) else 0.0
            score = overlap + has_money + has_number - (idx * 0.05)
            if score > best_score:
                best_score = score
                best_sentence = sentence
        return best_sentence

    def _select_seed_document(self, question: str) -> CorpusDocument | None:
        docs = self.corpus.all_documents()
        if not docs:
            return None
        q_tokens = _tokenize(question)
        best_doc = docs[0]
        best_key: tuple[int, int, int] = (-1, -1, 0)
        for idx, doc in enumerate(docs):
            doc_tokens = _tokenize(doc.text) | _tokenize(doc.doc_id)
            overlap = len(q_tokens & doc_tokens)
            has_cross_ref = 1 if _extract_cross_references(doc.text) else 0
            key = (overlap, has_cross_ref, -idx)
            if key > best_key:
                best_key = key
                best_doc = doc
        return best_doc

    def answer_with_citations(self, question: str, max_hops: int = 4) -> dict[str, Any]:
        """Follow cross-references across documents and pin every claim to 64-char SHA-256 spans."""
        seed = self._select_seed_document(question)
        if seed is None:
            return {
                "question": question,
                "answer": "No documents available in corpus.",
                "hops_executed": 0,
                "hop_trace": [],
                "claims": [],
                "citations": [],
                "total_usd_millions": None,
                "grounding_verdict": verify_claim_grounding([], self.corpus),
            }

        visited_ids: set[str] = {seed.doc_id}
        ordered_docs: list[tuple[int, CorpusDocument]] = [(1, seed)]
        hop_trace: list[dict[str, Any]] = [
            {
                "hop": 1,
                "doc_id": seed.doc_id,
                "sha256": seed.sha256,
                "reason": "initial_retrieval",
            }
        ]

        frontier: list[CorpusDocument] = [seed]
        hops_executed = 1

        while frontier and hops_executed < max_hops:
            next_frontier: list[CorpusDocument] = []
            for current_doc in frontier:
                for ref in _extract_cross_references(current_doc.text):
                    matches = self.corpus.find_by_reference(ref, exclude_doc_ids=visited_ids)
                    for target in matches:
                        if target.doc_id in visited_ids:
                            continue
                        visited_ids.add(target.doc_id)
                        next_hop = hops_executed + 1
                        ordered_docs.append((next_hop, target))
                        hop_trace.append(
                            {
                                "hop": next_hop,
                                "doc_id": target.doc_id,
                                "sha256": target.sha256,
                                "reason": "cross_reference",
                                "reference": ref,
                                "from_doc_id": current_doc.doc_id,
                            }
                        )
                        next_frontier.append(target)
            if next_frontier:
                hops_executed += 1
            frontier = next_frontier

        q_tokens = _tokenize(question)
        citations: list[dict[str, Any]] = []
        claims: list[dict[str, Any]] = []
        usd_millions_amounts: list[int | float] = []

        for idx, (hop_num, doc) in enumerate(ordered_docs, start=1):
            span = self._select_best_span(doc, q_tokens)
            for m in _USD_MILLIONS_RE.finditer(span):
                val = float(m.group(1))
                usd_millions_amounts.append(int(val) if val.is_integer() else val)

            citation = {
                "claim_id": idx,
                "doc_id": doc.doc_id,
                "source_id": doc.doc_id,
                "sha256": doc.sha256,
                "span": span,
                "claim": span,
                "hop": hop_num,
            }
            citations.append(citation)
            claims.append(
                {
                    "claim_id": idx,
                    "claim": span,
                    "citations": [citation],
                }
            )

        total_usd_millions: int | float | None = None
        if usd_millions_amounts:
            raw_total = sum(usd_millions_amounts)
            total_usd_millions = int(raw_total) if float(raw_total).is_integer() else round(raw_total, 2)

        numbered_lines = [f"[{c['claim_id']}] {c['claim']}" for c in claims]
        if total_usd_millions is not None and len(usd_millions_amounts) >= 2:
            total_claim_id = len(claims) + 1
            total_text = (
                f"Combined total across verified sources is ${total_usd_millions}M."
            )
            claims.append(
                {
                    "claim_id": total_claim_id,
                    "claim": total_text,
                    "citations": list(citations),
                }
            )
            numbered_lines.append(f"[{total_claim_id}] {total_text}")

        grounding_verdict = verify_claim_grounding(claims, self.corpus)

        return {
            "question": question,
            "answer": " ".join(numbered_lines),
            "hops_executed": hops_executed,
            "hop_trace": hop_trace,
            "claims": claims,
            "citations": citations,
            "total_usd_millions": total_usd_millions,
            "grounding_verdict": grounding_verdict,
        }

    def resolve_governing_policy(self, topic: str, as_of: str | datetime) -> dict[str, Any]:
        """Select the exact policy revision active at `as_of` matching `topic`."""
        target_dt = parse_iso_timestamp(as_of)
        as_of_iso = target_dt.isoformat().replace("+00:00", "Z")
        topic_tokens = _tokenize(topic.replace("_", " ").replace("-", " "))
        active_docs = self.corpus.active_at(target_dt)

        scored: list[tuple[int, datetime, CorpusDocument]] = []
        for doc in active_docs:
            score = 0
            if doc.topic and doc.topic.strip().lower() == topic.strip().lower():
                score += 20
            searchable = _tokenize(
                " ".join(filter(None, [doc.topic, doc.doc_id.replace("_", " "), doc.title, doc.text]))
            )
            overlap = len(topic_tokens & searchable)
            score += overlap * 5
            if score > 0:
                eff_from = (
                    parse_iso_timestamp(doc.effective_from)
                    if doc.effective_from is not None
                    else datetime.min.replace(tzinfo=timezone.utc)
                )
                scored.append((score, eff_from, doc))

        if not scored:
            raise LookupError(f"No governing policy found for topic '{topic}' as of {as_of_iso}")

        scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
        winner = scored[0][2]

        other_revisions = [
            {
                "doc_id": doc.doc_id,
                "sha256": doc.sha256,
                "effective_from": doc.effective_from,
                "effective_until": doc.effective_until,
                "active_at_as_of": doc.is_active_at(target_dt),
            }
            for doc in self.corpus.all_documents()
            if doc.doc_id != winner.doc_id
            and (
                (doc.topic and doc.topic.strip().lower() == topic.strip().lower())
                or bool(
                    topic_tokens
                    & _tokenize(" ".join(filter(None, [doc.doc_id.replace("_", " "), doc.text])))
                )
            )
        ]

        return {
            "topic": topic,
            "as_of": as_of_iso,
            "doc_id": winner.doc_id,
            "sha256": winner.sha256,
            "effective_from": winner.effective_from,
            "effective_until": winner.effective_until,
            "span": winner.text,
            "text": winner.text,
            "other_revisions": other_revisions,
        }
