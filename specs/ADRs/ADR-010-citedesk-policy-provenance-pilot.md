# ADR-010: CiteDesk Policy-Provenance Pilot & Cross-Product VaultOps Bridge

- **Status:** Proposed (Parallel Track 3)
- **Date:** 2026-12-02
- **Disjoint Owned Paths:**
  - `packages/products/citedesk/corpus.py`
  - `packages/products/citedesk/provenance.py`
  - `apps/api/citedesk_pilot.py`
  - `apps/web/src/CiteDeskPilot.tsx`
  - `specs/acceptance/test_goal3_citedesk_pilot.py`

## Decision
Prove the **multi-product platform thesis** (`FOUNDING-STRATEGY.md`: shipping a second vertical with <20% new platform code and comparable verification coverage):
1. **Multi-Hop Corpus & SHA-256 Span Store (`corpus.py`):** Ingest versioned policy documents and multi-file filings with effective date ranges (`effective_from`, `effective_until`) and exact SHA-256 content hashes.
2. **Claim-to-Span Verifier & Temporal Policy Resolver (`provenance.py`):**
   - Resolve multi-hop cross-references (e.g., `10k_main_note4` → `exhibit_21_4_helios` in `specs/fixtures/citedesk_two_hop_corpus.json`).
   - Select the exact governing policy revision for any case timestamp (`mid-case policy change` handling).
   - Reject any numeric or factual claim lacking a verified verbatim span + SHA-256 hash (`0%` ungrounded citation tolerance).
3. **VaultOps Citation Bridge (`citedesk_pilot.py` & `CiteDeskPilot.tsx`):** Attach CiteDesk governing-policy citations directly to VaultOps refund cases so operators see *why* a refund cap or exception rule applied on that exact date.
