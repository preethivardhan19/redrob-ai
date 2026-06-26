# Redrob Intelligent Candidate Discovery Ranker

This repository contains a reproducible CPU-only ranking pipeline for the Redrob
Data & AI Challenge. The system ranks candidates for the released Senior AI
Engineer JD and emits the required top-100 CSV with grounded reasoning.

## Deliverables

- `outputs/team_h2s.csv` - validated top-100 candidate shortlist.
- `src/ranker.py` - deterministic ranking pipeline.
- `configs/scoring_profile.json` - feature weights and paths.
- `outputs/redrob_ranker_approach.pdf` - approach deck in PDF form.
- `outputs/redrob_ranker_approach.pptx` - editable deck source.

## Quick Start

Place the challenge dataset at the default path created by extracting the
official ZIP:

```text
data/raw/[PUB] India_runs_data_and_ai_challenge/India_runs_data_and_ai_challenge/candidates.jsonl
```

Then run:

```bash
python -m src.ranker
python data/raw/[PUB]\ India_runs_data_and_ai_challenge/India_runs_data_and_ai_challenge/validate_submission.py outputs/team_h2s.csv
```

On the provided 100k-candidate JSONL, the ranker completed in about 38-73
seconds in this local workspace and uses only the Python standard library.

## Method Summary

The JD is narrow: a senior founding-team AI engineer who can own retrieval,
ranking, embeddings, evaluation, and product shipping. The ranker therefore
prioritizes evidence of production IR/ranking work over broad keyword matching.

Scoring combines:

- Role and seniority fit: ML/AI/search/ranking titles, plus 5-9 year experience
  preference.
- Career evidence: descriptions mentioning shipped ranking, retrieval,
  recommendation, embeddings, vector search, evaluation, A/B tests, and
  production ownership.
- Skill quality: proficiency, duration, endorsements, and Redrob assessment
  scores for core IR/LLM/search skills.
- Product context: product, SaaS, AI/ML, fintech, e-commerce, and marketplace
  experience over service-only histories.
- Behavioral availability: open-to-work, recency, response rate, notice period,
  verification, interview completion, and GitHub activity.
- Location/logistics: Pune/Noida/Delhi NCR and relocation willingness.
- Trap/risk penalties: non-technical titles with AI keyword stuffing, expert
  skills with impossible durations, stale profiles, low response, service-only
  histories, and JD-disfavored domains.

The final top 100 is sorted by score descending with deterministic
`candidate_id` tie-breaking.

## Why This Architecture

The challenge disallows hosted LLM calls, GPUs, and long-running per-candidate
inference during ranking. A transparent feature ranker is a practical fit:

- It streams JSONL and keeps only the top candidates in memory.
- It is explainable enough for recruiter review and interview defense.
- It avoids brittle keyword-only behavior by weighting career descriptions and
  behavioral signals.
- It produces specific, profile-grounded reason strings from the same evidence
  used for scoring.

## Validation

The generated file was checked with the official validator:

```text
Submission is valid.
```

The output has exactly 100 rows, required headers, unique ranks, unique
candidate IDs, and non-increasing scores.
