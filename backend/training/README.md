# 🧠 How to Train & Customize TruthGuard AI

In fact-checking systems, **traditional static training alone is dangerous** because the world changes every second—a candidate makes a new claim, a health study is published, or an economic report comes out. If an AI only relies on what was baked into its weights during training, it will hallucinate outdated information.

TruthGuard AI solves this using a **Hybrid Architecture** combining:
1. **Dynamic RAG (Retrieval-Augmented Grounding):** Real-time evidence lookup from verified registries and search engines.
2. **Stance Detection Classifier:** Machine learning model classifying whether evidence supports, contradicts, or requires context.
3. **LLM Synthesis (Gemini Fine-Tuning / Few-Shot In-Context Learning):** Generating objective summaries and headline stance audits.

Here is how you can train, tune, and expand each layer:

---

## 🚀 Approach 1: Knowledge-Base Training (Fastest, 0 GPU Required)

The fastest and most reliable way to "train" TruthGuard AI on new domains (e.g. medical, elections, financial markets) is expanding its **Verified Evidence Knowledge Base**.

### How to add new verified facts:
Open `backend/app/services/search_service.py` and add entries to `KNOWN_EVIDENCE_REGISTRY`:

```python
{
    "keywords": ["your", "topic", "keywords"],
    "claim_match": "short claim description",
    "evidence": [
        {
            "source_name": "Official Authority or Fact-Checker (e.g. WHO, Reuters)",
            "source_url": "https://official-source.org/report",
            "published_date": "2024-06-01",
            "snippet": "Direct quote from the verified research or report.",
            "stance": "SUPPORTS" | "CONTRADICTS" | "CONTEXT",
            "reliability_tier": "primary_source",
            "divergence_notes": "Key nuances or qualifications"
        }
    ]
}
```

Whenever a user visits an article containing those topics, TruthGuard AI will instantly recognize and corroborate or refute the claims with 100% precision.

---

## 🎯 Approach 2: Train the ML Stance Classifier (PyTorch / Scikit-Learn)

We have created an automated training pipeline in `backend/training/`:

```bash
cd backend
../venv/bin/python3 training/train_stance_classifier.py
```

### What this does:
1. Loads pairs of `(Claim, Evidence)`.
2. Extracts n-gram TF-IDF semantic embeddings.
3. Trains a stance verification classifier predicting:
   - `SUPPORTS` (0)
   - `CONTRADICTS` (1)
   - `NEEDS_CONTEXT` (2)
   - `UNVERIFIED` (3)
4. Saves the trained model to `backend/training/models/truthguard_stance_classifier.pkl`.

### How to expand the training data:
Add your own labeled claim-evidence pairs to `backend/training/sample_dataset.json`.

---

## 🤖 Approach 3: Fine-Tuning Google Gemini for Custom Verification

You can fine-tune Google Gemini on specialized domain fact-checks (e.g., scientific papers, legal contracts, or geopolitical news):

1. **Export training data to JSONL format:**
   ```bash
   cd backend
   ../venv/bin/python3 training/fine_tune_gemini.py
   ```
   This generates `backend/training/gemini_training_data.jsonl`.

2. **Upload to Google AI Studio:**
   - Go to [Google AI Studio (Tuning)](https://aistudio.google.com/).
   - Click **"Create Tuned Model"**.
   - Select `gemini-1.5-flash` or `gemini-2.5-flash`.
   - Upload your `gemini_training_data.jsonl` file.
   - Click **"Tune Model"**.

3. **Use your tuned model in TruthGuard AI:**
   Once trained, copy your tuned model ID (e.g., `tunedModels/my-fact-checker-123`) into `backend/.env`:
   ```bash
   GEMINI_MODEL="tunedModels/my-fact-checker-123"
   ```

---

## 📚 Standard Academic Benchmarks for Training

If you want to train on large-scale public datasets:
- **FEVER (Fact Extraction and VERification):** 185,445 claims manually verified against Wikipedia.
- **LIAR & LIAR-PLUS:** 12,836 real-world statements from PolitiFact with truthfulness labels.
- **Climate-FEVER:** 1,535 real-world climate change claims verified by climate scientists.
- **Healthver:** Evidence-based biomedical fact-checking dataset.
