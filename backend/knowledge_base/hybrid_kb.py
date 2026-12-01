"""
TruthGuard AI — Hybrid Knowledge Base
Combines BM25 keyword retrieval with SentenceTransformer semantic search.

Usage:
  python hybrid_kb.py --build        # Build and persist the index
  python hybrid_kb.py --query "..."  # Interactive query test

The KB is built from train.jsonl + val.jsonl only.
test.jsonl is never touched here.
"""

import argparse
import json
import os
import pickle
import sys
from pathlib import Path
from typing import Any, Optional

import numpy as np

# ---------------------------------------------------------------------------
# Lazy imports (heavy libs — only load when needed)
# ---------------------------------------------------------------------------
def _import_bm25():
    try:
        from rank_bm25 import BM25Okapi
        return BM25Okapi
    except ImportError:
        sys.exit("rank-bm25 not installed. Run: pip install rank-bm25")

def _import_st():
    try:
        from sentence_transformers import SentenceTransformer
        return SentenceTransformer
    except ImportError:
        sys.exit("sentence-transformers not installed. Run: pip install sentence-transformers")

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR      = Path(__file__).parent
PROCESSED_DIR = BASE_DIR.parent / "data_pipeline" / "processed"
KB_PKL        = BASE_DIR / "kb_data.pkl"
EMB_NPY       = BASE_DIR / "embeddings.npy"

ST_MODEL_NAME = "all-MiniLM-L6-v2"

# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------

def _load_splits(*split_names: str) -> list[dict]:
    records: list[dict] = []
    for name in split_names:
        path = PROCESSED_DIR / f"{name}.jsonl"
        if not path.exists():
            print(f"[KB] Warning: {path} not found — skipping", file=sys.stderr)
            continue
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    try:
                        records.append(json.loads(line))
                    except json.JSONDecodeError:
                        pass
    return records


def _make_text(rec: dict) -> str:
    """Combine claim + evidence into a single searchable string."""
    parts = [rec.get("claim", "")]
    ev = rec.get("evidence")
    if ev:
        parts.append(ev)
    return " ".join(parts)


def build_kb(force: bool = False) -> None:
    if KB_PKL.exists() and EMB_NPY.exists() and not force:
        print("[KB] Index already exists. Use --build --force to rebuild.")
        return

    print("[KB] Loading train + val splits …")
    records = _load_splits("train", "val")
    if not records:
        sys.exit("[KB] No records found. Run preprocess.py first.")

    print(f"[KB] {len(records):,} records loaded")

    # ----- BM25 -----
    print("[KB] Building BM25 index …")
    BM25Okapi = _import_bm25()
    texts     = [_make_text(r) for r in records]
    tokenised = [t.lower().split() for t in texts]
    bm25      = BM25Okapi(tokenised)
    print("[KB] BM25 index built ✓")

    # ----- SentenceTransformer -----
    print(f"[KB] Loading SentenceTransformer ({ST_MODEL_NAME}) …")
    SentenceTransformer = _import_st()
    model = SentenceTransformer(ST_MODEL_NAME)
    print("[KB] Encoding records …")
    embeddings = model.encode(
        texts,
        batch_size=256,
        show_progress_bar=True,
        normalize_embeddings=True,  # cosine sim = dot product
    )
    print(f"[KB] Embeddings shape: {embeddings.shape} ✓")

    # ----- Persist -----
    kb_data = {"records": records, "bm25": bm25, "texts": texts}
    with open(KB_PKL, "wb") as fh:
        pickle.dump(kb_data, fh, protocol=pickle.HIGHEST_PROTOCOL)
    np.save(str(EMB_NPY), embeddings)

    print(f"[KB] Saved: {KB_PKL}  {EMB_NPY}")
    print(f"[KB] Knowledge base built with {len(records):,} entries ✓")

# ---------------------------------------------------------------------------
# Load (singleton)
# ---------------------------------------------------------------------------

_KB_CACHE: Optional[dict] = None

def load_kb() -> dict:
    """Return cached KB data: {records, bm25, texts, embeddings, model}."""
    global _KB_CACHE
    if _KB_CACHE is not None:
        return _KB_CACHE

    if not KB_PKL.exists() or not EMB_NPY.exists():
        raise FileNotFoundError(
            "Knowledge base not built. Run: python hybrid_kb.py --build"
        )

    print("[KB] Loading index from disk …")
    with open(KB_PKL, "rb") as fh:
        data = pickle.load(fh)

    data["embeddings"] = np.load(str(EMB_NPY))

    SentenceTransformer = _import_st()
    print(f"[KB] Loading SentenceTransformer ({ST_MODEL_NAME}) …")
    data["model"] = SentenceTransformer(ST_MODEL_NAME)

    _KB_CACHE = data
    print(f"[KB] Ready — {len(data['records']):,} entries ✓")
    return _KB_CACHE

# ---------------------------------------------------------------------------
# Hybrid search
# ---------------------------------------------------------------------------

def hybrid_search(
    query:    str,
    top_k:   int = 5,
    bm25_w:  float = 0.5,
    sem_w:   float = 0.5,
    kb:      Optional[dict] = None,
) -> list[dict]:
    """
    Returns up to top_k results, each with added fields:
      bm25_score, semantic_score, combined_score, evidence_source
    """
    if kb is None:
        kb = load_kb()

    records    = kb["records"]
    bm25_index = kb["bm25"]
    embeddings = kb["embeddings"]
    model      = kb["model"]
    n          = len(records)

    # ----- BM25 -----
    tokens      = query.lower().split()
    bm25_scores = np.array(bm25_index.get_scores(tokens), dtype=np.float32)
    bm25_max    = bm25_scores.max()
    bm25_norm   = bm25_scores / bm25_max if bm25_max > 0 else bm25_scores

    # ----- Semantic -----
    q_emb       = model.encode([query], normalize_embeddings=True)[0]
    sem_scores  = (embeddings @ q_emb).astype(np.float32)   # cosine sim (dot product of normalised)
    sem_min     = sem_scores.min()
    sem_range   = sem_scores.max() - sem_min
    sem_norm    = (sem_scores - sem_min) / sem_range if sem_range > 0 else sem_scores

    # ----- Combine -----
    combined    = bm25_w * bm25_norm + sem_w * sem_norm
    top_indices = np.argsort(combined)[::-1][:top_k]

    results = []
    for idx in top_indices:
        rec = dict(records[idx])          # copy so we don't mutate original
        rec["bm25_score"]      = float(bm25_scores[idx])
        rec["semantic_score"]  = float(sem_scores[idx])
        rec["combined_score"]  = float(combined[idx])
        rec["evidence_source"] = "KB_HISTORICAL"
        results.append(rec)

    return results

# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="TruthGuard Hybrid KB")
    parser.add_argument("--build", action="store_true",  help="Build the KB index")
    parser.add_argument("--force", action="store_true",  help="Force rebuild even if index exists")
    parser.add_argument("--query", type=str, default="", help="Run a test query")
    parser.add_argument("--top-k", type=int, default=5,  help="Number of results to return")
    args = parser.parse_args()

    if args.build:
        build_kb(force=args.force)

    if args.query:
        results = hybrid_search(args.query, top_k=args.top_k)
        print(f"\nTop {len(results)} results for: '{args.query}'\n{'='*60}")
        for i, r in enumerate(results, 1):
            print(f"\n#{i}  [{r['dataset']}]  {r['label']}")
            print(f"  Claim:    {r['claim'][:120]}")
            ev = r.get("evidence")
            print(f"  Evidence: {str(ev)[:120] if ev else '(none)'}")
            print(f"  Scores — BM25: {r['bm25_score']:.3f}  "
                  f"Sem: {r['semantic_score']:.3f}  "
                  f"Combined: {r['combined_score']:.3f}")


if __name__ == "__main__":
    main()
