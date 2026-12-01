"""
TruthGuard AI — Evaluation Report
Runs the NLI verifier on the held-out test split and produces metrics.

Usage:
  python evaluate.py

Outputs:
  backend/evaluation/report.json
  backend/evaluation/report.md

IMPORTANT: This script is the ONLY place test.jsonl is consumed.
"""

import json
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR      = Path(__file__).parent
PROCESSED_DIR = BASE_DIR.parent / "data_pipeline" / "processed"
TEST_JSONL    = PROCESSED_DIR / "test.jsonl"
REPORT_JSON   = BASE_DIR / "report.json"
REPORT_MD     = BASE_DIR / "report.md"

LABELS = ["SUPPORTED", "REFUTED", "NOT_ENOUGH_INFO"]

# ---------------------------------------------------------------------------
# Load test set
# ---------------------------------------------------------------------------

def load_test() -> list[dict]:
    if not TEST_JSONL.exists():
        sys.exit(f"[Eval] test.jsonl not found at {TEST_JSONL}. Run preprocess.py first.")
    records = []
    with open(TEST_JSONL, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    print(f"[Eval] Loaded {len(records):,} test records")
    return records

# ---------------------------------------------------------------------------
# Metrics helpers
# ---------------------------------------------------------------------------

def confusion_matrix(y_true: list[str], y_pred: list[str]) -> dict:
    matrix: dict[str, dict[str, int]] = {l: {l2: 0 for l2 in LABELS} for l in LABELS}
    for t, p in zip(y_true, y_pred):
        if t in matrix and p in matrix:
            matrix[t][p] += 1
    return matrix


def per_class_metrics(cm: dict) -> dict[str, dict]:
    metrics: dict[str, dict] = {}
    for label in LABELS:
        tp = cm[label][label]
        fp = sum(cm[other][label] for other in LABELS if other != label)
        fn = sum(cm[label][other] for other in LABELS if other != label)
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall    = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1        = (2 * precision * recall / (precision + recall)
                     if (precision + recall) > 0 else 0.0)
        metrics[label] = {
            "precision": round(precision, 4),
            "recall":    round(recall,    4),
            "f1":        round(f1,        4),
            "support":   tp + fn,
        }
    return metrics


def macro_f1(per_class: dict) -> float:
    return round(sum(v["f1"] for v in per_class.values()) / len(per_class), 4)


def accuracy(y_true: list[str], y_pred: list[str]) -> float:
    if not y_true:
        return 0.0
    return round(sum(t == p for t, p in zip(y_true, y_pred)) / len(y_true), 4)

# ---------------------------------------------------------------------------
# Run evaluation
# ---------------------------------------------------------------------------

def evaluate(sample_limit: int = 500) -> dict:
    """
    Evaluate on up to `sample_limit` test records (keeps runtime reasonable).
    Set sample_limit=0 to evaluate all.
    """
    # Import here to avoid heavy load at module import time
    sys.path.insert(0, str(BASE_DIR.parent))
    from knowledge_base.hybrid_kb import hybrid_search, load_kb
    from models.nli_verifier import verify

    records = load_test()
    if sample_limit and len(records) > sample_limit:
        # Stratified sample preserving label balance
        import random
        random.seed(42)
        by_label: dict[str, list] = defaultdict(list)
        for r in records:
            by_label[r["label"]].append(r)
        per_label = sample_limit // len(LABELS)
        sampled: list[dict] = []
        for lbl in LABELS:
            sampled.extend(random.sample(by_label[lbl], min(per_label, len(by_label[lbl]))))
        records = sampled
        print(f"[Eval] Sampling {len(records)} records for tractable evaluation")

    # Pre-load KB (lazy)
    try:
        kb = load_kb()
        kb_available = True
        print("[Eval] Knowledge base loaded ✓")
    except FileNotFoundError:
        kb_available = False
        print("[Eval] ⚠️  Knowledge base not found — will verify claim-only (evidence from record)")

    y_true: list[str] = []
    y_pred: list[str] = []
    by_dataset: dict[str, tuple[list, list]] = defaultdict(lambda: ([], []))
    errors = 0
    t0 = time.time()

    for i, rec in enumerate(records):
        if i % 50 == 0:
            elapsed = time.time() - t0
            print(f"  [{i:>4}/{len(records)}]  {elapsed:.0f}s elapsed …", end="\r")

        true_label = rec["label"]

        # Get evidence: prefer record's own evidence, then KB retrieval
        evidence = rec.get("evidence")
        if not evidence and kb_available:
            hits = hybrid_search(rec["claim"], top_k=1, kb=kb)
            if hits:
                evidence = hits[0].get("evidence")

        try:
            result    = verify(rec["claim"], evidence)
            pred      = result["verdict"]
        except Exception as exc:
            print(f"\n[Eval] Error on record {rec.get('id')}: {exc}", file=sys.stderr)
            pred   = "NOT_ENOUGH_INFO"
            errors += 1

        y_true.append(true_label)
        y_pred.append(pred)
        ds = rec.get("dataset", "UNKNOWN")
        by_dataset[ds][0].append(true_label)
        by_dataset[ds][1].append(pred)

    print(f"\n[Eval] Done in {time.time()-t0:.1f}s  (errors: {errors})")

    # Compute overall metrics
    cm    = confusion_matrix(y_true, y_pred)
    pc    = per_class_metrics(cm)
    mf1   = macro_f1(pc)
    acc   = accuracy(y_true, y_pred)

    # Per-dataset metrics
    ds_metrics: dict[str, dict] = {}
    for ds, (yt, yp) in by_dataset.items():
        ds_cm  = confusion_matrix(yt, yp)
        ds_pc  = per_class_metrics(ds_cm)
        ds_metrics[ds] = {
            "accuracy":  accuracy(yt, yp),
            "macro_f1":  macro_f1(ds_pc),
            "per_class": ds_pc,
            "n_samples": len(yt),
        }

    report = {
        "model":               "cross-encoder/nli-deberta-v3-small",
        "total_evaluated":     len(records),
        "accuracy":            acc,
        "macro_f1":            mf1,
        "per_class_metrics":   pc,
        "confusion_matrix":    cm,
        "per_dataset_metrics": ds_metrics,
        "errors":              errors,
    }
    return report

# ---------------------------------------------------------------------------
# Save report
# ---------------------------------------------------------------------------

def save_json(report: dict) -> None:
    with open(REPORT_JSON, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)
    print(f"[Eval] JSON report saved: {REPORT_JSON}")


def save_markdown(report: dict) -> None:
    lines = [
        "# TruthGuard AI — Evaluation Report",
        "",
        f"> **Model:** `{report['model']}`",
        f"> **Evaluated:** {report['total_evaluated']:,} test records",
        "",
        "## Overall Performance",
        "",
        f"| Metric | Value |",
        f"|--------|-------|",
        f"| Accuracy | **{report['accuracy']:.4f}** |",
        f"| Macro F1 | **{report['macro_f1']:.4f}** |",
        "",
        "## Per-Class Metrics",
        "",
        "| Verdict | Precision | Recall | F1 | Support |",
        "|---------|-----------|--------|----|---------|",
    ]
    for lbl, m in report["per_class_metrics"].items():
        lines.append(
            f"| {lbl} | {m['precision']:.4f} | {m['recall']:.4f} | {m['f1']:.4f} | {m['support']:,} |"
        )

    lines += [
        "",
        "## Confusion Matrix",
        "",
        "Rows = True label, Columns = Predicted label",
        "",
        "| True \\ Pred | " + " | ".join(LABELS) + " |",
        "|-------------|" + "|".join(["---------"] * len(LABELS)) + "|",
    ]
    cm = report["confusion_matrix"]
    for true_lbl in LABELS:
        row = [str(cm[true_lbl].get(pred_lbl, 0)) for pred_lbl in LABELS]
        lines.append(f"| **{true_lbl}** | " + " | ".join(row) + " |")

    lines += ["", "## Per-Dataset Performance", ""]
    for ds, dm in sorted(report["per_dataset_metrics"].items()):
        lines.append(f"### {ds}  (n={dm['n_samples']:,})")
        lines.append("")
        lines.append(f"- Accuracy: **{dm['accuracy']:.4f}**")
        lines.append(f"- Macro F1: **{dm['macro_f1']:.4f}**")
        lines.append("")
        lines.append("| Verdict | Precision | Recall | F1 | Support |")
        lines.append("|---------|-----------|--------|----|---------|")
        for lbl, m in dm["per_class"].items():
            lines.append(
                f"| {lbl} | {m['precision']:.4f} | {m['recall']:.4f} | "
                f"{m['f1']:.4f} | {m['support']:,} |"
            )
        lines.append("")

    lines += [
        "## Notes",
        "",
        "- **FEVER**: Wikipedia evidence pages are referenced by name only; no inline text.",
        "- **LIAR**: No evidence field — verdict based on claim text only (lower accuracy expected).",
        "- **SciFact**: CC BY-NC 4.0 — non-commercial use only.",
        "- **VitaminC**: CC BY 4.0 — most evidence-rich dataset.",
        "- Low-confidence predictions (<0.60) are mapped to `NOT_ENOUGH_INFO`.",
        "",
        "_Generated by TruthGuard AI evaluation pipeline._",
    ]

    with open(REPORT_MD, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"[Eval] Markdown report saved: {REPORT_MD}")

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    print("=" * 60)
    print("TruthGuard AI — Evaluation")
    print("=" * 60)
    report = evaluate(sample_limit=300)   # ~300 samples for quick run

    print(f"\n=== Results ===")
    print(f"  Accuracy:  {report['accuracy']:.4f}")
    print(f"  Macro F1:  {report['macro_f1']:.4f}")
    print("\n  Per-class:")
    for lbl, m in report["per_class_metrics"].items():
        print(f"    {lbl:<20s}  P={m['precision']:.3f}  R={m['recall']:.3f}  F1={m['f1']:.3f}")

    save_json(report)
    save_markdown(report)
    print("\n✅ Evaluation complete.")


if __name__ == "__main__":
    main()
