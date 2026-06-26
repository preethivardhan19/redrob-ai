#!/usr/bin/env python3
"""CPU-only candidate ranker for the Redrob Data & AI Challenge.

The ranker is intentionally deterministic and dependency-light. It streams the
100k JSONL file, computes transparent feature scores, keeps only the top
candidates in memory, and writes the exact CSV required by the challenge.
"""

from __future__ import annotations

import argparse
import csv
import heapq
import json
import math
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any, Iterable


REFERENCE_DATE = date(2026, 5, 24)

CORE_SKILLS = {
    "embeddings": 1.0,
    "sentence transformers": 1.0,
    "semantic search": 1.0,
    "vector search": 1.0,
    "information retrieval": 1.0,
    "recommendation systems": 1.0,
    "ranking": 1.0,
    "rag": 0.85,
    "faiss": 0.9,
    "pinecone": 0.85,
    "weaviate": 0.85,
    "qdrant": 0.85,
    "milvus": 0.85,
    "elasticsearch": 0.85,
    "opensearch": 0.85,
    "llms": 0.75,
    "fine-tuning llms": 0.65,
    "lora": 0.55,
    "qlora": 0.55,
    "learning to rank": 0.85,
    "xgboost": 0.5,
    "python": 0.75,
    "fastapi": 0.35,
    "docker": 0.25,
    "kubernetes": 0.25,
}

SUPPORTING_SKILLS = {
    "nlp",
    "hugging face transformers",
    "feature engineering",
    "statistical modeling",
    "mlflow",
    "weights & biases",
    "airflow",
    "spark",
    "kafka",
    "data pipelines",
    "aws",
    "gcp",
    "azure",
    "sql",
    "postgresql",
}

ROLE_TITLE_PATTERNS = [
    (re.compile(r"\b(senior )?(ai|ml|machine learning) engineer\b"), 1.0),
    (re.compile(r"\b(applied scientist|ranking engineer|search engineer)\b"), 0.95),
    (re.compile(r"\bdata scientist\b"), 0.72),
    (re.compile(r"\bdata engineer|analytics engineer|backend engineer\b"), 0.46),
    (re.compile(r"\bsoftware engineer|full stack|backend developer\b"), 0.38),
    (re.compile(r"\bai research\b"), 0.35),
]

BAD_TITLE_PATTERNS = re.compile(
    r"\b(hr manager|marketing manager|sales executive|graphic designer|content writer|"
    r"customer support|accountant|civil engineer|mechanical engineer|operations manager|"
    r"project manager|business analyst)\b"
)

SERVICE_COMPANIES = {
    "tcs",
    "infosys",
    "wipro",
    "accenture",
    "cognizant",
    "capgemini",
    "hcl",
    "mindtree",
    "tech mahindra",
    "mphasis",
}

PRODUCT_INDUSTRIES = {
    "software",
    "saas",
    "ai/ml",
    "fintech",
    "e-commerce",
    "food delivery",
    "edtech",
    "adtech",
    "healthtech",
    "healthtech ai",
    "conversational ai",
    "voice ai",
    "internet",
    "gaming",
    "insurance tech",
    "transportation",
}

LOCATION_BONUS = {
    "pune": 1.0,
    "noida": 1.0,
    "delhi": 0.85,
    "gurgaon": 0.85,
    "mumbai": 0.75,
    "hyderabad": 0.7,
    "bangalore": 0.7,
}

CAREER_POSITIVE_TERMS = {
    "ranking": 1.2,
    "ranker": 1.2,
    "retrieval": 1.2,
    "search": 1.0,
    "recommendation": 1.1,
    "recommender": 1.1,
    "embedding": 1.1,
    "vector": 0.95,
    "semantic": 0.9,
    "hybrid": 0.75,
    "faiss": 0.8,
    "qdrant": 0.8,
    "weaviate": 0.8,
    "milvus": 0.8,
    "pinecone": 0.8,
    "elasticsearch": 0.75,
    "opensearch": 0.75,
    "llm": 0.65,
    "rag": 0.65,
    "fine-tun": 0.45,
    "a/b test": 0.85,
    "ab test": 0.85,
    "ndcg": 1.1,
    "mrr": 1.0,
    "map": 0.7,
    "offline benchmark": 0.8,
    "evaluation": 0.65,
    "deployed": 0.75,
    "production": 0.8,
    "real users": 0.75,
    "scale": 0.45,
    "latency": 0.35,
    "owned": 0.35,
    "shipped": 0.55,
}

RISK_TERMS = {
    "pure research": 0.6,
    "academic": 0.25,
    "research-only": 0.75,
    "computer vision": 0.22,
    "image classification": 0.20,
    "speech recognition": 0.20,
    "tts": 0.20,
    "robotics": 0.35,
    "marketing": 0.35,
    "sales": 0.35,
    "hr": 0.35,
    "only recently": 0.30,
    "chatgpt": 0.30,
    "curious about ai": 0.45,
    "limited": 0.20,
}


@dataclass(order=True)
class RankedCandidate:
    sort_key: tuple[float, str] = field(init=False, repr=False)
    score: float
    candidate_id: str
    candidate: dict[str, Any] = field(compare=False)
    features: dict[str, float] = field(compare=False)

    def __post_init__(self) -> None:
        self.sort_key = (self.score, self.candidate_id)


def clamp(value: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, value))


def norm_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).lower()


def parse_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return datetime.strptime(value[:10], "%Y-%m-%d").date()
    except ValueError:
        return None


def candidate_text(candidate: dict[str, Any]) -> str:
    profile = candidate.get("profile", {})
    parts = [
        profile.get("headline", ""),
        profile.get("summary", ""),
        profile.get("current_title", ""),
        profile.get("current_industry", ""),
    ]
    for job in candidate.get("career_history", []):
        parts.extend(
            [
                job.get("title", ""),
                job.get("company", ""),
                job.get("industry", ""),
                job.get("description", ""),
            ]
        )
    for skill in candidate.get("skills", []):
        parts.append(skill.get("name", ""))
    for cert in candidate.get("certifications", []):
        parts.append(cert.get("name", ""))
    return " ".join(map(str, parts)).lower()


def title_fit(profile: dict[str, Any]) -> float:
    title = norm_text(profile.get("current_title"))
    headline = norm_text(profile.get("headline"))
    combined = f"{title} {headline}"
    if BAD_TITLE_PATTERNS.search(combined):
        return 0.03
    best = 0.0
    for pattern, score in ROLE_TITLE_PATTERNS:
        if pattern.search(combined):
            best = max(best, score)
    return best


def experience_fit(years: float) -> float:
    if 5 <= years <= 9:
        return 1.0
    if 4 <= years < 5:
        return 0.75
    if 9 < years <= 11:
        return 0.72
    if 3 <= years < 4:
        return 0.42
    if 11 < years <= 13:
        return 0.40
    return 0.12


def skills_fit(skills: list[dict[str, Any]], signals: dict[str, Any]) -> tuple[float, float, list[str]]:
    prof_weight = {"beginner": 0.35, "intermediate": 0.58, "advanced": 0.82, "expert": 1.0}
    score = 0.0
    evidence = []
    expert_zero_months = 0
    keyword_stuffing = 0
    assessments = signals.get("skill_assessment_scores") or {}

    for skill in skills:
        name = norm_text(skill.get("name"))
        proficiency = prof_weight.get(norm_text(skill.get("proficiency")), 0.45)
        months = float(skill.get("duration_months") or 0)
        duration_weight = clamp(math.log1p(months) / math.log1p(60), 0.1, 1.0)
        endorsement_weight = clamp(math.log1p(float(skill.get("endorsements") or 0)) / math.log1p(70), 0.0, 1.0)
        assess = assessments.get(skill.get("name"))
        assessment_weight = clamp(float(assess) / 100, 0.0, 1.0) if isinstance(assess, (int, float)) else 0.5

        if name in CORE_SKILLS:
            keyword_stuffing += 1
            contribution = CORE_SKILLS[name] * (0.50 * proficiency + 0.25 * duration_weight + 0.15 * endorsement_weight + 0.10 * assessment_weight)
            score += contribution
            evidence.append(skill.get("name", ""))
        elif name in SUPPORTING_SKILLS:
            contribution = 0.22 * (0.50 * proficiency + 0.30 * duration_weight + 0.20 * assessment_weight)
            score += contribution

        if norm_text(skill.get("proficiency")) == "expert" and months <= 2:
            expert_zero_months += 1

    raw = clamp(score / 7.2)
    risk = clamp(expert_zero_months / 3.0 + max(0, keyword_stuffing - 12) * 0.08)
    return raw, risk, evidence[:8]


def career_evidence(candidate: dict[str, Any], text: str) -> tuple[float, list[str]]:
    score = 0.0
    hits = []
    for term, weight in CAREER_POSITIVE_TERMS.items():
        if term in text:
            score += weight
            hits.append(term)

    jobs = candidate.get("career_history", [])
    product_months = 0
    ai_ir_months = 0
    for job in jobs:
        desc = norm_text(job.get("description"))
        industry = norm_text(job.get("industry"))
        months = float(job.get("duration_months") or 0)
        if industry in PRODUCT_INDUSTRIES:
            product_months += months
        if any(term in desc for term in ["ranking", "retrieval", "recommendation", "search", "embedding", "vector"]):
            ai_ir_months += months

    score += clamp(product_months / 60) * 1.2
    score += clamp(ai_ir_months / 42) * 1.5

    return clamp(score / 10.5), hits[:10]


def company_context(candidate: dict[str, Any]) -> float:
    profile = candidate.get("profile", {})
    current_industry = norm_text(profile.get("current_industry"))
    current_company = norm_text(profile.get("current_company"))
    jobs = candidate.get("career_history", [])

    score = 0.0
    if current_industry in PRODUCT_INDUSTRIES:
        score += 0.45
    if current_industry in {"ai/ml", "conversational ai", "voice ai", "healthtech ai", "saas"}:
        score += 0.25
    if current_company in SERVICE_COMPANIES:
        score -= 0.25

    product_jobs = sum(1 for job in jobs if norm_text(job.get("industry")) in PRODUCT_INDUSTRIES)
    service_jobs = sum(1 for job in jobs if norm_text(job.get("company")) in SERVICE_COMPANIES or norm_text(job.get("industry")) in {"it services", "consulting"})
    score += clamp(product_jobs / max(1, len(jobs))) * 0.35
    if service_jobs == len(jobs) and jobs:
        score -= 0.28
    return clamp(score)


def behavioral_fit(signals: dict[str, Any]) -> float:
    last_active = parse_date(signals.get("last_active_date"))
    days_inactive = (REFERENCE_DATE - last_active).days if last_active else 365
    recency = clamp(1 - max(0, days_inactive) / 150)
    response_rate = clamp(float(signals.get("recruiter_response_rate") or 0))
    response_hours = float(signals.get("avg_response_time_hours") or 999)
    response_speed = clamp(1 - response_hours / 168)
    notice = float(signals.get("notice_period_days") or 180)
    notice_score = 1.0 if notice <= 30 else 0.72 if notice <= 60 else 0.35 if notice <= 90 else 0.12
    profile_complete = clamp(float(signals.get("profile_completeness_score") or 0) / 100)
    github = float(signals.get("github_activity_score") if signals.get("github_activity_score") is not None else -1)
    github_score = 0.0 if github < 0 else clamp(github / 100)
    interview = clamp(float(signals.get("interview_completion_rate") or 0))
    open_to_work = 1.0 if signals.get("open_to_work_flag") else 0.15
    verified = sum(1 for key in ["verified_email", "verified_phone", "linkedin_connected"] if signals.get(key)) / 3
    saved = clamp(math.log1p(float(signals.get("saved_by_recruiters_30d") or 0)) / math.log1p(25))

    return (
        0.18 * recency
        + 0.18 * open_to_work
        + 0.16 * response_rate
        + 0.10 * response_speed
        + 0.12 * notice_score
        + 0.08 * profile_complete
        + 0.08 * github_score
        + 0.05 * interview
        + 0.03 * verified
        + 0.02 * saved
    )


def location_fit(profile: dict[str, Any], signals: dict[str, Any]) -> float:
    loc = norm_text(profile.get("location"))
    country = norm_text(profile.get("country"))
    best = 0.0
    for city, value in LOCATION_BONUS.items():
        if city in loc:
            best = max(best, value)
    if best == 0 and country == "india":
        best = 0.42
    if signals.get("willing_to_relocate"):
        best = max(best, 0.72)
    return best


def risk_penalty(candidate: dict[str, Any], text: str, skill_risk: float) -> float:
    profile = candidate.get("profile", {})
    years = float(profile.get("years_of_experience") or 0)
    title = norm_text(profile.get("current_title"))
    jobs = candidate.get("career_history", [])
    skills = candidate.get("skills", [])

    risk = skill_risk
    if BAD_TITLE_PATTERNS.search(title):
        ai_skill_count = sum(1 for s in skills if norm_text(s.get("name")) in CORE_SKILLS)
        if ai_skill_count >= 4:
            risk += 0.7
        else:
            risk += 0.4

    for term, weight in RISK_TERMS.items():
        if term in text:
            risk += weight

    if years < 3 and sum(1 for s in skills if norm_text(s.get("proficiency")) == "expert") >= 5:
        risk += 0.6

    if jobs:
        avg_tenure = sum(float(j.get("duration_months") or 0) for j in jobs) / len(jobs)
        if len(jobs) >= 5 and avg_tenure < 20:
            risk += 0.35
        all_services = all(norm_text(j.get("industry")) in {"it services", "consulting"} or norm_text(j.get("company")) in SERVICE_COMPANIES for j in jobs)
        if all_services:
            risk += 0.35

    signals = candidate.get("redrob_signals", {})
    last_active = parse_date(signals.get("last_active_date"))
    if last_active and (REFERENCE_DATE - last_active).days > 180:
        risk += 0.25
    response_rate = float(signals.get("recruiter_response_rate") or 0)
    if response_rate < 0.12:
        risk += 0.20
    elif response_rate < 0.25:
        risk += 0.10
    notice = float(signals.get("notice_period_days") or 180)
    if notice > 90:
        risk += 0.18
    elif notice > 60:
        risk += 0.10
    if not signals.get("open_to_work_flag"):
        risk += 0.30

    return clamp(risk)


def score_candidate(candidate: dict[str, Any], weights: dict[str, float]) -> tuple[float, dict[str, float]]:
    profile = candidate.get("profile", {})
    signals = candidate.get("redrob_signals", {})
    text = candidate_text(candidate)

    sk, skill_risk, _ = skills_fit(candidate.get("skills", []), signals)
    career, _ = career_evidence(candidate, text)
    features = {
        "title_fit": title_fit(profile),
        "experience_fit": experience_fit(float(profile.get("years_of_experience") or 0)),
        "career_evidence": career,
        "skills_fit": sk,
        "company_context": company_context(candidate),
        "behavioral": behavioral_fit(signals),
        "location": location_fit(profile, signals),
    }
    features["risk_penalty"] = risk_penalty(candidate, text, skill_risk)

    positive_weight = sum(v for k, v in weights.items() if k != "risk_penalty")
    raw = sum(features[k] * weights[k] for k in features if k != "risk_penalty") / positive_weight
    score = raw * (1 - weights["risk_penalty"] * features["risk_penalty"])
    return round(clamp(score), 6), features


def concise_reason(candidate: dict[str, Any], features: dict[str, float]) -> str:
    profile = candidate["profile"]
    signals = candidate["redrob_signals"]
    text = candidate_text(candidate)
    _, _, skill_hits = skills_fit(candidate.get("skills", []), signals)
    _, career_hits = career_evidence(candidate, text)

    years = profile.get("years_of_experience")
    title = profile.get("current_title")
    location = profile.get("location")
    company = profile.get("current_company")
    notice = signals.get("notice_period_days")
    response = signals.get("recruiter_response_rate")

    evidence = []
    if career_hits:
        evidence.append("career evidence in " + ", ".join(career_hits[:3]))
    if skill_hits:
        evidence.append("skills include " + ", ".join(skill_hits[:4]))
    if features["company_context"] >= 0.55:
        evidence.append(f"product/AI context at {company}")
    elif features["company_context"] < 0.25:
        evidence.append(f"current context is {profile.get('current_industry')}")

    first = f"{title} with {years} yrs in {location}; " + "; ".join(evidence[:2]) + "."

    concerns = []
    if features["risk_penalty"] > 0.45:
        concerns.append("profile has some keyword/risk signals")
    if notice and float(notice) > 60:
        concerns.append(f"{notice}-day notice")
    if response is not None and float(response) < 0.35:
        concerns.append(f"response rate {float(response):.2f}")
    if not signals.get("open_to_work_flag"):
        concerns.append("not marked open to work")

    if concerns:
        second = "Kept in range because fit is strong, but " + ", ".join(concerns[:2]) + "."
    else:
        second = f"Good availability signals: open-to-work={signals.get('open_to_work_flag')}, notice {notice} days, response rate {float(response or 0):.2f}."
    return f"{first} {second}".replace("\n", " ")[:450]


def iter_candidates(path: Path) -> Iterable[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                yield json.loads(line)


def rank_candidates(pool_path: Path, weights: dict[str, float], top_k: int) -> list[RankedCandidate]:
    heap: list[RankedCandidate] = []
    for candidate in iter_candidates(pool_path):
        score, features = score_candidate(candidate, weights)
        ranked = RankedCandidate(score=score, candidate_id=candidate["candidate_id"], candidate=candidate, features=features)
        if len(heap) < top_k:
            heapq.heappush(heap, ranked)
        elif ranked.sort_key > heap[0].sort_key:
            heapq.heapreplace(heap, ranked)
    return sorted(heap, key=lambda item: (-item.score, item.candidate_id))


def write_submission(ranked: list[RankedCandidate], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["candidate_id", "rank", "score", "reasoning"])
        previous_score = 1.0
        for idx, item in enumerate(ranked, start=1):
            score = min(previous_score, item.score)
            previous_score = score
            writer.writerow(
                [
                    item.candidate_id,
                    idx,
                    f"{score:.6f}",
                    concise_reason(item.candidate, item.features),
                ]
            )


def load_config(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def main() -> None:
    parser = argparse.ArgumentParser(description="Rank Redrob challenge candidates.")
    parser.add_argument("--config", default="configs/scoring_profile.json", type=Path)
    parser.add_argument("--input", type=Path, help="Override candidates.jsonl path.")
    parser.add_argument("--output", type=Path, help="Override submission CSV path.")
    parser.add_argument("--top-k", type=int, help="Number of candidates to emit.")
    args = parser.parse_args()

    config = load_config(args.config)
    pool_path = args.input or Path(config["candidate_pool"])
    output_path = args.output or Path(config["submission_path"])
    top_k = args.top_k or int(config.get("top_k", 100))
    weights = config["weights"]

    ranked = rank_candidates(pool_path, weights, top_k)
    write_submission(ranked, output_path)
    print(f"Wrote {len(ranked)} ranked candidates to {output_path}")


if __name__ == "__main__":
    main()
