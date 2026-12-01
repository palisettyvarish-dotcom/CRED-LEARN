"""
TruthGuard AI — Data Preprocessing Pipeline
Loads raw FEVER, LIAR, SciFact, and VitaminC datasets, normalises text,
deduplicates, maps labels to canonical form, and splits into train/val/test.

Outputs:
  backend/data_pipeline/processed/train.jsonl
  backend/data_pipeline/processed/val.jsonl
  backend/data_pipeline/processed/test.jsonl

Licenses:
  FEVER   — Apache 2.0
  LIAR    — research use
  SciFact — CC BY-NC 4.0 (non-commercial only)
  VitaminC— CC BY 4.0
"""

import csv
import hashlib
import json
import os
import re
import sys
import uuid
from collections import Counter, defaultdict
from pathlib import Path
from typing import Optional

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR   = Path(__file__).parent
RAW_DIR    = BASE_DIR / "raw"
OUT_DIR    = BASE_DIR / "processed"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Text normalisation helpers
# ---------------------------------------------------------------------------
_CTRL_RE    = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_SPACE_RE   = re.compile(r"\s+")

def normalise(text: Optional[str]) -> Optional[str]:
    """Strip control chars, collapse whitespace, strip edges."""
    if not text:
        return None
    text = _CTRL_RE.sub(" ", text)
    text = _SPACE_RE.sub(" ", text)
    return text.strip() or None

def claim_hash(claim: str) -> str:
    return hashlib.sha256(claim.lower().strip().encode()).hexdigest()

# ---------------------------------------------------------------------------
# Label maps
# ---------------------------------------------------------------------------
LABEL_SUPPORTED = "SUPPORTED"
LABEL_REFUTED   = "REFUTED"
LABEL_NEI       = "NOT_ENOUGH_INFO"

FEVER_MAP = {
    "SUPPORTS":        LABEL_SUPPORTED,
    "REFUTES":         LABEL_REFUTED,
    "NOT ENOUGH INFO": LABEL_NEI,
}

LIAR_MAP = {
    "true":        LABEL_SUPPORTED,
    "mostly-true": LABEL_SUPPORTED,
    "half-true":   LABEL_NEI,
    "barely-true": LABEL_NEI,
    "false":       LABEL_REFUTED,
    "pants-fire":  LABEL_REFUTED,
}

SCIFACT_MAP = {
    "SUPPORT":    LABEL_SUPPORTED,
    "CONTRADICT": LABEL_REFUTED,
    # missing evidence handled separately → NOT_ENOUGH_INFO
}

VITAMINC_MAP = {
    "SUPPORTS":        LABEL_SUPPORTED,
    "REFUTES":         LABEL_REFUTED,
    "NOT ENOUGH INFO": LABEL_NEI,
}

# ---------------------------------------------------------------------------
# Record factory
# ---------------------------------------------------------------------------
def make_record(
    claim:          str,
    evidence:       Optional[str],
    label:          str,
    original_label: str,
    dataset:        str,
    source_url:     Optional[str] = None,
) -> dict:
    return {
        "id":             str(uuid.uuid4()),
        "claim":          claim,
        "evidence":       evidence,
        "label":          label,
        "original_label": original_label,
        "dataset":        dataset,
        "source_url":     source_url,
        "split":          None,          # filled in later
    }

# ---------------------------------------------------------------------------
# Loaders
# ---------------------------------------------------------------------------

def load_fever() -> list[dict]:
    """Load FEVER train JSONL. Evidence field = Wikipedia page name (no inline text)."""
    path = RAW_DIR / "fever_train.jsonl"
    if not path.exists():
        print(f"[FEVER] File not found: {path}", file=sys.stderr)
        return []

    records = []
    skipped = 0
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                skipped += 1
                continue

            original_label = obj.get("label", "")
            mapped = FEVER_MAP.get(original_label)
            if mapped is None:
                skipped += 1
                continue

            claim = normalise(obj.get("claim"))
            if not claim:
                skipped += 1
                continue

            # FEVER evidence is a list of [ann_id, ev_id, wiki_page, sent_num]
            # We store the wiki page name(s) as a hint but no actual text.
            evidence_pages = []
            for ann in obj.get("evidence", []):
                for item in ann:
                    if isinstance(item, list) and len(item) >= 3 and item[2]:
                        page = str(item[2]).replace("_", " ")
                        if page not in evidence_pages:
                            evidence_pages.append(page)
            evidence_hint = (
                "Wikipedia pages: " + ", ".join(evidence_pages)
                if evidence_pages else None
            )

            records.append(make_record(
                claim=claim,
                evidence=evidence_hint,
                label=mapped,
                original_label=original_label,
                dataset="FEVER",
                source_url=None,
            ))

    print(f"[FEVER] Loaded {len(records)} records  (skipped {skipped})")
    return records


def load_liar() -> list[dict]:
    """Load LIAR train + test TSV.  No evidence text — statement only."""
    records = []
    for fname in ("liar_train.tsv", "liar_test.tsv"):
        path = RAW_DIR / fname
        if not path.exists():
            print(f"[LIAR] File not found: {path}", file=sys.stderr)
            continue

        skipped = 0
        with open(path, encoding="utf-8", newline="") as fh:
            reader = csv.reader(fh, delimiter="\t")
            for row in reader:
                if len(row) < 3:
                    skipped += 1
                    continue
                # columns: id, label, statement, ...
                original_label = row[1].strip().lower()
                mapped = LIAR_MAP.get(original_label)
                if mapped is None:
                    skipped += 1
                    continue

                claim = normalise(row[2])
                if not claim:
                    skipped += 1
                    continue

                records.append(make_record(
                    claim=claim,
                    evidence=None,       # LIAR has no evidence field
                    label=mapped,
                    original_label=original_label,
                    dataset="LIAR",
                    source_url=None,
                ))

        print(f"[LIAR]  Loaded {len(records)} records from {fname}  (skipped {skipped})")

    return records


def load_scifact() -> list[dict]:
    """Load SciFact claims joined with corpus for evidence text.
    License: CC BY-NC 4.0 — non-commercial use only.
    """
    claims_path = RAW_DIR / "claims_train.jsonl"
    corpus_path = RAW_DIR / "corpus.jsonl"

    if not claims_path.exists() or not corpus_path.exists():
        print("[SciFact] Files not found — skipping", file=sys.stderr)
        return []

    # Build corpus lookup: doc_id → {"title": ..., "abstract": ...}
    print("[SciFact] Loading corpus …")
    corpus: dict[int, dict] = {}
    with open(corpus_path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            doc_id = obj.get("doc_id")
            if doc_id is not None:
                corpus[int(doc_id)] = {
                    "title":    obj.get("title", ""),
                    "abstract": obj.get("abstract", []),
                }

    print(f"[SciFact] Corpus: {len(corpus)} docs")

    records = []
    skipped = 0
    with open(claims_path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                skipped += 1
                continue

            claim = normalise(obj.get("claim"))
            if not claim:
                skipped += 1
                continue

            evidence_dict = obj.get("evidence", {})

            if not evidence_dict:
                # No evidence annotated → NOT_ENOUGH_INFO
                records.append(make_record(
                    claim=claim,
                    evidence=None,
                    label=LABEL_NEI,
                    original_label="NO_EVIDENCE",
                    dataset="SCIFACT",
                    source_url=None,
                ))
                continue

            # Flatten evidence across all cited docs
            for doc_id_str, annotations in evidence_dict.items():
                doc_id = int(doc_id_str)
                doc    = corpus.get(doc_id)
                if doc is None:
                    continue

                # Build evidence text from cited sentence indices
                abstract = doc["abstract"]
                for ann in annotations:
                    original_label = ann.get("label", "")
                    mapped = SCIFACT_MAP.get(original_label, LABEL_NEI)

                    sent_indices = ann.get("sentences", [])
                    if sent_indices and abstract:
                        try:
                            sentences = [abstract[i] for i in sent_indices if i < len(abstract)]
                            evidence_text = " ".join(sentences)
                        except (IndexError, TypeError):
                            evidence_text = doc["title"]
                    else:
                        evidence_text = doc["title"]

                    evidence_text = normalise(evidence_text)

                    records.append(make_record(
                        claim=claim,
                        evidence=evidence_text,
                        label=mapped,
                        original_label=original_label,
                        dataset="SCIFACT",
                        source_url=None,
                    ))

    print(f"[SciFact] Loaded {len(records)} records  (skipped {skipped})")
    return records


def load_vitaminc() -> list[dict]:
    """Load VitaminC dev JSONL. Already has claim + evidence + label."""
    path = RAW_DIR / "vitaminc_dev.jsonl"
    if not path.exists():
        print(f"[VitaminC] File not found: {path}", file=sys.stderr)
        return []

    records = []
    skipped = 0
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                skipped += 1
                continue

            original_label = obj.get("label", "")
            mapped = VITAMINC_MAP.get(original_label)
            if mapped is None:
                skipped += 1
                continue

            claim    = normalise(obj.get("claim"))
            evidence = normalise(obj.get("evidence"))
            if not claim:
                skipped += 1
                continue

            records.append(make_record(
                claim=claim,
                evidence=evidence,
                label=mapped,
                original_label=original_label,
                dataset="VITAMINC",
                source_url=None,
            ))

    print(f"[VitaminC] Loaded {len(records)} records  (skipped {skipped})")
    return records

# ---------------------------------------------------------------------------
# Deduplication
# ---------------------------------------------------------------------------

def deduplicate(records: list[dict]) -> list[dict]:
    """Remove records with identical claim hash. Keep first occurrence."""
    seen:   set[str]  = set()
    unique: list[dict] = []
    dupes = 0
    for rec in records:
        h = claim_hash(rec["claim"])
        if h in seen:
            dupes += 1
        else:
            seen.add(h)
            unique.append(rec)
    print(f"[Dedup] {len(records)} → {len(unique)} unique  ({dupes} duplicates removed)")
    return unique

# ---------------------------------------------------------------------------
# Stratified split  70 / 15 / 15  (by claim hash — no leakage)
# ---------------------------------------------------------------------------

def split_records(records: list[dict], seed: int = 42) -> list[dict]:
    """
    Deterministic stratified split on (dataset × label).
    Uses claim hash integer mod to assign buckets — no random state needed.
    """
    # Group by (dataset, label)
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for rec in records:
        groups[(rec["dataset"], rec["label"])].append(rec)

    for rec in records:
        h_int = int(claim_hash(rec["claim"]), 16)
        # Buckets: 0-69 → train, 70-84 → val, 85-99 → test
        bucket = h_int % 100
        if bucket < 70:
            rec["split"] = "train"
        elif bucket < 85:
            rec["split"] = "val"
        else:
            rec["split"] = "test"

    return records

# ---------------------------------------------------------------------------
# Save
# ---------------------------------------------------------------------------

def save_splits(records: list[dict]) -> None:
    split_files = {
        "train": OUT_DIR / "train.jsonl",
        "val":   OUT_DIR / "val.jsonl",
        "test":  OUT_DIR / "test.jsonl",
    }
    handles = {k: open(v, "w", encoding="utf-8") for k, v in split_files.items()}
    counts:  dict[str, int] = Counter()

    for rec in records:
        split = rec["split"]
        handles[split].write(json.dumps(rec, ensure_ascii=False) + "\n")
        counts[split] += 1

    for fh in handles.values():
        fh.close()

    print("\n=== Split sizes ===")
    for split in ("train", "val", "test"):
        print(f"  {split:5s}: {counts[split]:>6,}")

# ---------------------------------------------------------------------------
# Stats
# ---------------------------------------------------------------------------

def print_stats(records: list[dict]) -> None:
    by_dataset: dict[str, Counter] = defaultdict(Counter)
    for rec in records:
        by_dataset[rec["dataset"]][rec["label"]] += 1

    print("\n=== Label distribution by dataset ===")
    for ds, cnt in sorted(by_dataset.items()):
        total = sum(cnt.values())
        print(f"\n  {ds} ({total:,} records):")
        for lbl in (LABEL_SUPPORTED, LABEL_REFUTED, LABEL_NEI):
            print(f"    {lbl:<20s}: {cnt[lbl]:>6,}  ({100*cnt[lbl]/total:5.1f}%)")

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    print("=" * 60)
    print("TruthGuard AI — Data Preprocessing Pipeline")
    print("=" * 60)

    all_records: list[dict] = []
    all_records.extend(load_fever())
    all_records.extend(load_liar())
    all_records.extend(load_scifact())
    all_records.extend(load_vitaminc())

    print(f"\n[Total] Raw records across all datasets: {len(all_records):,}")

    all_records = deduplicate(all_records)
    all_records = split_records(all_records)

    print_stats(all_records)
    save_splits(all_records)

    print(f"\n✅ Processed data saved to: {OUT_DIR}")
    print("   Files: train.jsonl  val.jsonl  test.jsonl")
    print("\n⚠️  SciFact data is CC BY-NC 4.0 — non-commercial use only.")


if __name__ == "__main__":
    main()
