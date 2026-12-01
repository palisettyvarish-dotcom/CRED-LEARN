"""
TruthGuard AI - Gemini Supervised Fine-Tuning Helper
Converts fact-checking datasets into Gemini JSONL training format
and explains how to trigger fine-tuning with the Google GenAI SDK.
"""

import json
import os

def export_gemini_tuning_dataset(input_json: str, output_jsonl: str):
    """
    Format examples for Gemini Supervised Tuning:
    Each line in JSONL: {"text_input": "...", "output": "..."}
    """
    with open(input_json, "r", encoding="utf-8") as f:
        data = json.load(f)

    with open(output_jsonl, "w", encoding="utf-8") as out:
        for item in data:
            prompt = (
                f"Analyze the following claim against the provided evidence and determine the stance.\n"
                f"Claim: {item['claim']}\n"
                f"Evidence: {item['evidence']}\n"
                f"Classification:"
            )
            completion = item['label']
            row = {"text_input": prompt, "output": completion}
            out.write(json.dumps(row) + "\n")

    print(f"✅ Exported {len(data)} fine-tuning examples to: {output_jsonl}")

if __name__ == "__main__":
    current_dir = os.path.dirname(os.path.abspath(__file__))
    src_data = os.path.join(current_dir, "sample_dataset.json")
    out_jsonl = os.path.join(current_dir, "gemini_training_data.jsonl")
    export_gemini_tuning_dataset(src_data, out_jsonl)
