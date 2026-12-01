"""
Evaluates CredLearn AI's verification engine on:
  - tests/data/dev_claims_200.json (200 diverse claims)
  - tests/data/heldout_claims_100.json (102 separate held-out claims)

Computes overall accuracy, per-class precision/recall/F1, macro-F1,
false positives, and false negatives.
"""
import json
import sys
from collections import Counter
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.services.evidence_validator import evaluate_math_claim
from app.services.input_analyzer import analyze_user_input, detect_claim_type
from models.nli_verifier import verify as nli_verify

LABELS = ("SUPPORTED", "REFUTED", "UNVERIFIED", "CONFLICTING")


def predict_claim_verdict(claim: str, evidence_items: list) -> str:
    input_res = analyze_user_input(claim, is_full_article=False)
    if not input_res.should_verify:
        return "UNVERIFIED"

    claim_str = input_res.extracted_claims[0] if input_res.extracted_claims else claim
    ctype = detect_claim_type(claim_str)
    if ctype == "mathematical_expression":
        m = evaluate_math_claim(claim_str)
        if m is not None:
            return "SUPPORTED" if m["supported"] else "REFUTED"

    sup = 0
    con = 0
    for ev in evidence_items:
        res = nli_verify(claim_str, ev.get("snippet", ""), threshold=0.62)
        verdict = res.get("verdict")
        conf = res.get("confidence", 0.0)
        reason = res.get("reason", "")
        if reason in ("no_topical_overlap", "sports_format_mismatch", "weak_entity_coverage"):
            continue
        if verdict == "SUPPORTED" and conf >= 0.62:
            sup += 1
        elif verdict == "REFUTED" and conf >= 0.62:
            con += 1

    if sup > 0 and con > 0:
        return "CONFLICTING"
    if con > 0:
        return "REFUTED"
    if sup > 0:
        return "SUPPORTED"
    return "UNVERIFIED"


def evaluate_dataset(name: str, path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    cm = Counter()
    errors = []
    for item in data:
        pred = predict_claim_verdict(item["claim"], item.get("evidence", []))
        gold = item["expected_verdict"]
        cm[(gold, pred)] += 1
        if pred != gold:
            errors.append((item["id"], item["domain"], item["category"], gold, pred, item["claim"]))

    total = len(data)
    correct = sum(cm[(l, l)] for l in LABELS)
    acc = correct / total if total else 0.0

    f1s = []
    per_class = {}
    for lbl in LABELS:
        tp = cm[(lbl, lbl)]
        fp = sum(cm[(g, lbl)] for g in LABELS if g != lbl)
        fn = sum(cm[(lbl, p)] for p in LABELS if p != lbl)
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        rec = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
        f1s.append(f1)
        per_class[lbl] = {"tp": tp, "fp": fp, "fn": fn, "precision": round(prec, 4), "recall": round(rec, 4), "f1": round(f1, 4)}

    macro_f1 = sum(f1s) / len(LABELS)
    # False positives on UNVERIFIED (forced SUPPORTED/REFUTED/CONFLICTING when UNVERIFIED)
    unverified_fp = sum(cm[("UNVERIFIED", p)] for p in LABELS if p != "UNVERIFIED")
    # False negatives on SUPPORTED/REFUTED (missed as UNVERIFIED)
    verifiable_fn = cm[("SUPPORTED", "UNVERIFIED")] + cm[("REFUTED", "UNVERIFIED")]

    print(f"\n=== {name} ({total} claims) ===")
    print(f"Accuracy: {correct}/{total} = {acc:.4f} ({acc*100:.2f}%)")
    print(f"Macro-F1: {macro_f1:.4f}")
    print(f"UNVERIFIED False Positives: {unverified_fp} | SUPPORTED/REFUTED False Negatives (->UNVERIFIED): {verifiable_fn}")
    for lbl, m in per_class.items():
        print(f"  {lbl:12s}: P={m['precision']:.3f} R={m['recall']:.3f} F1={m['f1']:.3f} (TP={m['tp']} FP={m['fp']} FN={m['fn']})")
    if errors:
        print(f"Misclassified ({len(errors)}):")
        for err in errors[:15]:
            print(f"  [{err[0]}] ({err[1]}/{err[2]}) gold={err[3]} pred={err[4]} | {err[5]}")

    return {"total": total, "correct": correct, "accuracy": acc, "macro_f1": macro_f1, "per_class": per_class, "errors": errors}


if __name__ == "__main__":
    data_dir = Path(__file__).resolve().parent / "data"
    evaluate_dataset("DEV-200", data_dir / "dev_claims_200.json")
    evaluate_dataset("HELD-OUT-102", data_dir / "heldout_claims_100.json")
