"""Rerank twelve documents for one query and print the best five."""
import json
from pathlib import Path

from pandora_qwen3_reranker_0_6b import RerankerModel

ROOT = Path(__file__).resolve().parents[2]
MODEL_FILE = ROOT / "models" / "targets" / "pnpu" / "Qwen3-Reranker-0.6B-Q8_0.pnpu"
DATA = ROOT / "examples" / "data" / "search.json"
TOP_N = 5


def main():
    data = json.loads(DATA.read_text(encoding="utf-8"))
    documents = data["documents"]
    with RerankerModel.from_pretrained(MODEL_FILE) as model:
        ranked = model.rerank(data["query"], [d["text"] for d in documents], top_n=TOP_N)
    print("Query:", data["query"])
    for rank, item in enumerate(ranked, 1):
        doc = documents[item.index]
        print(f"{rank}. {doc['id']:<11} {item.relevance_score:.4f}  {doc['text'][:60]}")


if __name__ == "__main__":
    main()
