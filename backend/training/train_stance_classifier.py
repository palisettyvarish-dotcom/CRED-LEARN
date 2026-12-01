"""
TruthGuard AI - Machine Learning Model Training Script
Trains a Stance Verification Classifier on (Claim, Evidence) pairs.
Labels:
  0: SUPPORTS
  1: CONTRADICTS
  2: NEEDS_CONTEXT
  3: UNVERIFIED
"""

import json
import os
import sys
from typing import List, Dict, Any

LABEL_MAP = {
    "SUPPORTS": 0,
    "CONTRADICTS": 1,
    "NEEDS_CONTEXT": 2,
    "UNVERIFIED": 3
}
REVERSE_LABEL_MAP = {v: k for k, v in LABEL_MAP.items()}

def load_data(file_path: str):
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    texts = [f"Claim: {item['claim']} [SEP] Evidence: {item['evidence']}" for item in data]
    labels = [LABEL_MAP.get(item["label"], 3) for item in data]
    return texts, labels

def train_baseline_model(data_path: str):
    """
    Train a high-performance TF-IDF + Logistic Regression / Linear SVM baseline
    classifier ready to run on any laptop without needing 16GB VRAM.
    """
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import Pipeline
        from sklearn.metrics import classification_report
        import pickle
    except ImportError:
        print("Please install scikit-learn: pip install scikit-learn")
        return

    print("=" * 60)
    print("🛡️  TruthGuard AI - Model Training Pipeline")
    print("=" * 60)
    print(f"Loading training data from: {data_path}")
    texts, labels = load_data(data_path)
    print(f"Loaded {len(texts)} training samples.")

    # Build Pipeline: TF-IDF n-grams + Logistic Regression Classifier
    pipeline = Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), max_features=5000)),
        ("classifier", LogisticRegression(class_weight="balanced", max_iter=200))
    ])

    print("Fitting model...")
    pipeline.fit(texts, labels)
    preds = pipeline.predict(texts)

    print("\n--- Model Training Performance ---")
    unique_labels = sorted(list(set(labels)))
    target_names = [REVERSE_LABEL_MAP[l] for l in unique_labels]
    print(classification_report(labels, preds, labels=unique_labels, target_names=target_names))

    # Save trained artifact
    current_dir = os.path.dirname(os.path.abspath(__file__))
    models_dir = os.path.join(current_dir, "models")
    os.makedirs(models_dir, exist_ok=True)
    out_file = os.path.join(models_dir, "truthguard_stance_classifier.pkl")
    with open(out_file, "wb") as f:
        pickle.dump(pipeline, f)
    print(f"✅ Model successfully saved to: {out_file}")

    # Interactive Test
    test_claim = "Drinking raw bleach eradicates all viruses."
    test_evidence = "CDC warns that ingesting bleach causes chemical burns and organ damage."
    sample_input = f"Claim: {test_claim} [SEP] Evidence: {test_evidence}"
    pred_idx = pipeline.predict([sample_input])[0]
    print("\n--- Test Verification Prediction ---")
    print(f"Claim: '{test_claim}'")
    print(f"Evidence: '{test_evidence}'")
    print(f"Predicted Stance: 🎯 {REVERSE_LABEL_MAP[pred_idx]}")

if __name__ == "__main__":
    current_dir = os.path.dirname(os.path.abspath(__file__))
    dataset_file = os.path.join(current_dir, "sample_dataset.json")
    train_baseline_model(dataset_file)
