"""
evaluate.py — NDCG@10 comparison: BM25-only vs hybrid+rerank

Sends 200 test queries (50 per AG News category) to the backend's /search endpoint
in both modes and measures NDCG@10 using category match as binary relevance.

Output: evaluation_results.json

Usage:
    python evaluate.py
    python evaluate.py --backend http://localhost:8000 --queries-per-cat 50
"""

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
import requests
from datasets import load_dataset
from dotenv import load_dotenv
from sklearn.metrics import ndcg_score
from tqdm import tqdm

load_dotenv(Path(__file__).parent.parent / ".env")

LABEL_MAP = {0: "World", 1: "Sports", 2: "Business", 3: "Sci/Tech"}

# Representative queries per category — hand-crafted for clean evaluation
CATEGORY_QUERIES: dict[str, list[str]] = {
    "World": [
        "United Nations peacekeeping operations",
        "election results international",
        "military conflict casualties",
        "diplomatic relations treaty",
        "humanitarian aid crisis",
        "president election vote",
        "government policy reform",
        "international trade sanctions",
        "foreign minister summit",
        "nuclear weapons agreement",
        "terrorist attack security",
        "refugee migration border",
        "climate summit agreement",
        "oil prices OPEC output",
        "prime minister resignation",
        "war ceasefire negotiations",
        "democracy protest movement",
        "EU European Union policy",
        "China US relations trade",
        "Middle East conflict peace",
        "parliament election voting",
        "African Union summit leaders",
        "NATO military alliance",
        "human rights violations",
        "United Nations General Assembly",
        "world leaders summit conference",
        "economic sanctions imposed",
        "international court ruling",
        "genocide war crimes tribunal",
        "earthquake disaster relief",
        "hurricane typhoon disaster",
        "flood drought famine",
        "pandemic disease outbreak",
        "vaccine distribution global",
        "nuclear power plant safety",
        "space exploration mission",
        "environmental pollution treaty",
        "trade war tariffs imposed",
        "immigration policy borders",
        "president impeachment trial",
        "coup military government",
        "civil war rebel forces",
        "peace talks negotiations breakdown",
        "international aid foreign",
        "embassy attack security",
        "hostage crisis negotiations",
        "general election results",
        "prime minister policy speech",
        "budget deficit spending",
        "inflation recession economy",
    ],
    "Sports": [
        "World Cup soccer football",
        "NBA basketball championship finals",
        "Olympic Games athletes medals",
        "tennis grand slam Wimbledon",
        "baseball home run season",
        "NFL football Super Bowl",
        "golf tournament Masters prize",
        "Formula 1 race championship",
        "swimming world record broken",
        "boxing heavyweight championship",
        "cycling Tour de France",
        "rugby World Cup final",
        "cricket Test match series",
        "hockey Stanley Cup playoffs",
        "marathon running race",
        "athletics sprint record",
        "weightlifting world championship",
        "gymnastics Olympic competition",
        "soccer transfer market player",
        "basketball draft picks season",
        "baseball pitcher ERA statistics",
        "football quarterback injury",
        "tennis rankings ATP WTA",
        "golf Masters Augusta National",
        "soccer league standings points",
        "team wins championship trophy",
        "player suspended doping ban",
        "coach fired replacement hired",
        "stadium new construction arena",
        "ticket sales sellout crowd",
        "draft pick selection contract",
        "player traded team deal",
        "injury recovery return game",
        "rookie debut performance",
        "veteran career retirement",
        "record broken achievement",
        "score goals assists game",
        "league table standings win",
        "playoff bracket seeding",
        "championship ring trophy winners",
        "race track qualifying lap",
        "athlete training camp",
        "referee decision controversy",
        "penalty kick shootout",
        "overtime sudden death game",
        "wildcard bracket upset",
        "home away win streak",
        "season statistics performance",
        "draft lottery selection",
        "free agent contract signing",
    ],
    "Business": [
        "quarterly earnings report profit",
        "stock market shares price",
        "merger acquisition deal billion",
        "CEO executive appointment fired",
        "IPO initial public offering stock",
        "revenue growth decline forecast",
        "interest rates Federal Reserve",
        "inflation consumer prices",
        "unemployment jobs added",
        "retail sales consumer spending",
        "oil prices energy sector",
        "technology startup funding",
        "bank loan credit market",
        "real estate housing prices",
        "trade balance export import",
        "corporate bankruptcy restructuring",
        "dividend payout shareholders",
        "earnings per share guidance",
        "supply chain disruption",
        "product recall consumer safety",
        "antitrust investigation monopoly",
        "layoffs workforce reduction",
        "venture capital investment",
        "hedge fund portfolio strategy",
        "bond yield Treasury market",
        "dollar exchange rate currency",
        "manufacturing output factory",
        "GDP growth economic expansion",
        "tax cut reform policy",
        "budget deficit spending",
        "profit margin revenue growth",
        "market share competition",
        "acquisition purchase deal",
        "board directors shareholders vote",
        "debt financing loans credit",
        "patent lawsuit intellectual property",
        "insurance claim liability",
        "pension fund retirement",
        "commodity prices metals",
        "airline revenue passengers",
        "pharmaceutical drug approval",
        "automotive sales production",
        "retail store closures",
        "online shopping ecommerce",
        "advertising revenue media",
        "subscription service growth",
        "cloud computing revenue",
        "semiconductor chip shortage",
        "electric vehicle sales",
        "renewable energy investment",
    ],
    "Sci/Tech": [
        "artificial intelligence machine learning",
        "space mission Mars exploration",
        "climate change global warming",
        "genetic engineering DNA research",
        "quantum computing breakthrough",
        "vaccine cancer treatment research",
        "robotics automation technology",
        "cybersecurity data breach hack",
        "renewable energy solar wind",
        "nanotechnology materials science",
        "neuroscience brain research",
        "physics particle accelerator",
        "astronomy telescope discovery",
        "chemistry Nobel Prize research",
        "software update security patch",
        "internet privacy data protection",
        "5G network technology rollout",
        "smartphone processor chip",
        "electric car battery range",
        "nuclear fusion energy reactor",
        "stem cell therapy treatment",
        "virus mutation genome sequence",
        "satellite launch orbit",
        "deep learning neural network",
        "natural language processing model",
        "autonomous vehicle self-driving",
        "blockchain cryptocurrency technology",
        "augmented reality virtual reality",
        "protein folding structure discovery",
        "superconductor room temperature",
        "solar panel efficiency record",
        "battery storage energy grid",
        "medical imaging diagnosis AI",
        "gene editing CRISPR therapy",
        "drone delivery autonomous",
        "fiber optic internet speed",
        "telescope exoplanet discovery",
        "dark matter dark energy",
        "microchip transistor Moore law",
        "social media algorithm content",
        "data center cloud storage",
        "open source software development",
        "programming language framework",
        "network security firewall",
        "wearable technology health",
        "3D printing manufacturing",
        "bioinformatics computational biology",
        "chemistry drug synthesis",
        "microscopy imaging resolution",
        "materials science polymer",
    ],
}


def search(backend: str, query: str, mode: str, page_size: int = 10) -> dict[str, Any]:
    url = f"{backend}/search"
    payload = {
        "query": query,
        "filters": {},
        "page": 1,
        "page_size": page_size,
        "mode": mode,
    }
    response = requests.post(url, json=payload, timeout=30)
    response.raise_for_status()
    return response.json()


def compute_ndcg(results: list[dict], relevant_category: str, k: int = 10) -> float:
    """Binary relevance: 1 if category matches, 0 otherwise."""
    if not results:
        return 0.0
    relevances = [1 if r.get("category") == relevant_category else 0 for r in results[:k]]
    if sum(relevances) == 0:
        return 0.0
    # Ideal: all relevant docs at top
    ideal = sorted(relevances, reverse=True)
    # sklearn ndcg_score expects 2D arrays
    return float(ndcg_score([ideal], [relevances]))


def main(backend: str, queries_per_cat: int, k: int) -> None:
    results_by_mode: dict[str, dict[str, list[float]]] = {
        "bm25_only": {cat: [] for cat in LABEL_MAP.values()},
        "hybrid": {cat: [] for cat in LABEL_MAP.values()},
    }

    total_queries = queries_per_cat * len(LABEL_MAP)
    print(f"Running {total_queries} queries against {backend}")
    print(f"Modes: bm25_only, hybrid  |  NDCG@{k}\n")

    errors = 0
    with tqdm(total=total_queries * 2, unit="query") as pbar:
        for category, queries in CATEGORY_QUERIES.items():
            selected = queries[:queries_per_cat]
            for query in selected:
                for mode in ["bm25_only", "hybrid"]:
                    pbar.set_description(f"{mode[:4]} | {category[:8]} | {query[:30]}")
                    try:
                        resp = search(backend, query, mode=mode, page_size=k)
                        ndcg = compute_ndcg(resp.get("results", []), category, k=k)
                        results_by_mode[mode][category].append(ndcg)
                    except Exception as e:
                        tqdm.write(f"ERROR [{mode}] '{query}': {e}")
                        results_by_mode[mode][category].append(0.0)
                        errors += 1
                    pbar.update(1)

    # Aggregate
    summary: dict[str, Any] = {
        "metadata": {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "backend": backend,
            "queries_per_category": queries_per_cat,
            "ndcg_k": k,
            "total_queries": total_queries,
            "errors": errors,
        },
        "results": {},
    }

    for mode in ["bm25_only", "hybrid"]:
        mode_summary: dict[str, Any] = {}
        all_scores: list[float] = []
        for category in LABEL_MAP.values():
            scores = results_by_mode[mode][category]
            cat_mean = float(np.mean(scores)) if scores else 0.0
            mode_summary[category] = {
                "ndcg_mean": round(cat_mean, 4),
                "ndcg_scores": [round(s, 4) for s in scores],
            }
            all_scores.extend(scores)
        mode_summary["overall_ndcg"] = round(float(np.mean(all_scores)), 4) if all_scores else 0.0
        summary["results"][mode] = mode_summary

    # Improvement
    bm25_ndcg = summary["results"]["bm25_only"]["overall_ndcg"]
    hybrid_ndcg = summary["results"]["hybrid"]["overall_ndcg"]
    if bm25_ndcg > 0:
        improvement_pct = round((hybrid_ndcg - bm25_ndcg) / bm25_ndcg * 100, 1)
    else:
        improvement_pct = None
    summary["comparison"] = {
        "bm25_only_overall_ndcg": bm25_ndcg,
        "hybrid_overall_ndcg": hybrid_ndcg,
        "improvement_pct": improvement_pct,
    }

    output_path = Path(__file__).parent / "evaluation_results.json"
    with open(output_path, "w") as f:
        json.dump(summary, f, indent=2)

    print(f"\n{'='*60}")
    print(f"BM25-only NDCG@{k}: {bm25_ndcg:.4f}")
    print(f"Hybrid    NDCG@{k}: {hybrid_ndcg:.4f}")
    if improvement_pct is not None:
        print(f"Improvement:       {improvement_pct:+.1f}%")
    print(f"Results written to: {output_path}")

    for category in LABEL_MAP.values():
        b = summary["results"]["bm25_only"][category]["ndcg_mean"]
        h = summary["results"]["hybrid"][category]["ndcg_mean"]
        print(f"  {category:<10}  BM25={b:.4f}  Hybrid={h:.4f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Evaluate NDCG@10: BM25-only vs hybrid+rerank")
    parser.add_argument("--backend", default="http://localhost:8000", help="Backend URL")
    parser.add_argument("--queries-per-cat", type=int, default=50, help="Queries per category")
    parser.add_argument("--k", type=int, default=10, help="NDCG@k")
    args = parser.parse_args()
    main(backend=args.backend, queries_per_cat=args.queries_per_cat, k=args.k)
