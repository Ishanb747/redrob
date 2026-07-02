# Redrob Data & AI Challenge - Candidate Ranker

This repository contains a CPU-only, no-network ranker for the Redrob Intelligent Candidate Discovery & Ranking Challenge.

The solution is intentionally not a keyword counter. It scores candidates on evidence a recruiter would care about for the Senior AI Engineer founding-team JD:

- production retrieval, ranking, recommendation, and evaluation experience in career history
- relevant senior AI/ML/search titles, with title evidence checked against work descriptions
- trusted skills with duration, proficiency, endorsements, and Redrob assessment support
- product-company and shipping context over consulting-only or research-only narratives
- India / relocation fit and platform availability signals
- penalties for AI-keyword stuffing, stale profiles, inconsistent profiles, and likely honeypots

## Reproduce

Use Python 3.10+ and the challenge bundle from the official Google Drive link.

```bash
python3 rank.py \
  --candidates "data/raw/[PUB] India_runs_data_and_ai_challenge/India_runs_data_and_ai_challenge/candidates.jsonl" \
  --out outputs/team_redrob_wild.csv
```

The command is deterministic, uses only the Python standard library, makes no network calls, and runs in under 5 minutes on CPU for the 100,000-candidate file.

Validate the output with the provided validator:

```bash
python3 "data/raw/[PUB] India_runs_data_and_ai_challenge/India_runs_data_and_ai_challenge/validate_submission.py" outputs/team_redrob_wild.csv
```

The methodology deck source is in `scripts/build_deck.mjs`. It uses the bundled Codex presentation artifact tool in this workspace; the submitted PDF/PPTX are already exported under `outputs/`.

## Deliverables

- Ranked CSV: `outputs/team_redrob_wild.csv`
- Methodology deck: `outputs/redrob_ai_ranker_deck.pptx`
- PDF version of deck: `outputs/redrob_ai_ranker_deck.pdf`

## Method Summary

The ranker is a weighted evidence model. It first extracts structured facts from each profile, then scores five groups:

1. Role evidence: current and historical titles plus career-history language for retrieval/ranking/search systems.
2. Technical depth: verified skill names, proficiency, duration, endorsements, and assessments.
3. Seniority and company context: 5-9 year fit, product-company experience, shipping/ownership language.
4. Logistics and availability: India/Pune-Noida fit, relocation, notice period, recent activity, response behavior.
5. Risk controls: keyword-stuffer, consulting-only, research-only, stale-profile, and honeypot penalties.

The final score is a calibrated blend of these factors, sorted deterministically by score then candidate id.
