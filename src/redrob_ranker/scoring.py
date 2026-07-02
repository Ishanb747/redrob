"""Deterministic recruiter-style scoring for the Redrob challenge."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import math
import re
from typing import Iterable


TOKEN_RE = re.compile(r"[a-z0-9+#.]+")


CONSULTING_COMPANIES = {
    "tcs",
    "infosys",
    "wipro",
    "accenture",
    "cognizant",
    "capgemini",
    "hcl",
    "tech mahindra",
    "mphasis",
    "mindtree",
}

PRODUCT_COMPANIES = {
    "swiggy",
    "zomato",
    "razorpay",
    "cred",
    "flipkart",
    "meesho",
    "inmobi",
    "nykaa",
    "zoho",
    "freshworks",
    "vedantu",
    "ola",
    "uber",
    "amazon",
    "netflix",
    "yellow.ai",
    "mad street den",
    "hooli",
    "pied piper",
    "initech",
}

NEGATIVE_TITLES = {
    "marketing manager",
    "hr manager",
    "sales executive",
    "accountant",
    "graphic designer",
    "civil engineer",
    "mechanical engineer",
    "customer support",
    "operations manager",
    "project manager",
    "business analyst",
    "content writer",
}

TIER1_CITIES = {
    "bangalore",
    "bengaluru",
    "hyderabad",
    "mumbai",
    "delhi",
    "gurgaon",
    "noida",
    "pune",
}

PREFERRED_CITIES = {"pune", "noida"}

TITLE_WEIGHTS = {
    "senior ai engineer": 24.0,
    "lead ai engineer": 24.0,
    "senior machine learning engineer": 23.0,
    "staff machine learning engineer": 22.5,
    "senior nlp engineer": 22.0,
    "senior applied scientist": 21.0,
    "recommendation systems engineer": 20.5,
    "search engineer": 20.0,
    "applied ml engineer": 19.5,
    "machine learning engineer": 18.5,
    "ai engineer": 18.0,
    "senior software engineer (ml)": 17.0,
    "senior data scientist": 16.5,
    "nlp engineer": 16.0,
    "ml engineer": 14.5,
    "ai specialist": 12.5,
    "data scientist": 11.5,
    "ai research engineer": 9.0,
    "computer vision engineer": 5.0,
    "senior software engineer": 8.0,
    "backend engineer": 6.0,
    "data engineer": 6.0,
    "senior data engineer": 6.5,
    "analytics engineer": 4.5,
    "software engineer": 4.0,
}

SKILL_WEIGHTS = {
    "information retrieval": 3.8,
    "semantic search": 3.4,
    "vector search": 3.2,
    "learning to rank": 3.2,
    "recommendation systems": 3.1,
    "sentence transformers": 3.0,
    "embeddings": 2.9,
    "rag": 2.5,
    "bm25": 2.4,
    "faiss": 2.2,
    "pinecone": 2.2,
    "qdrant": 2.1,
    "weaviate": 2.1,
    "milvus": 2.1,
    "opensearch": 2.0,
    "elasticsearch": 2.0,
    "pgvector": 2.0,
    "haystack": 1.9,
    "python": 1.9,
    "nlp": 1.8,
    "machine learning": 1.7,
    "mLOps".lower(): 1.5,
    "mlflow": 1.4,
    "kubeflow": 1.4,
    "bentoml": 1.3,
    "fine-tuning llms": 1.8,
    "lora": 1.7,
    "hugging face transformers": 1.6,
    "pytorch": 1.2,
    "tensorflow": 1.0,
    "scikit-learn": 1.0,
    "xgboost": 1.0,
    "lightgbm": 1.0,
    "feature engineering": 1.0,
}

CAREER_PHRASES = {
    "embedding-based retrieval": 6.0,
    "hybrid retrieval": 5.8,
    "semantic search": 5.6,
    "vector search": 5.4,
    "ranking pipeline": 5.4,
    "learning-to-rank": 5.2,
    "learning to rank": 5.2,
    "recommendation system": 5.1,
    "recommendations-heavy": 4.8,
    "candidate-jd matching": 5.2,
    "recruiter-facing search": 4.8,
    "retrieval": 3.0,
    "ranking": 2.7,
    "search": 1.7,
    "bm25": 3.3,
    "faiss": 3.2,
    "pinecone": 3.0,
    "qdrant": 2.8,
    "milvus": 2.8,
    "weaviate": 2.8,
    "opensearch": 2.7,
    "elasticsearch": 2.7,
    "bge": 2.8,
    "sentence-transformers": 2.7,
    "embedding drift": 3.6,
    "index refresh": 3.3,
    "retrieval-quality regression": 3.4,
    "ndcg": 4.3,
    "mrr": 3.9,
    "recall@": 3.3,
    "offline-online": 4.0,
    "a/b": 3.2,
    "ab test": 3.0,
    "eval framework": 4.0,
    "evaluation framework": 4.0,
    "offline evaluation": 3.6,
    "online evaluation": 3.4,
    "production": 2.0,
    "deployed": 1.8,
    "shipped": 2.2,
    "serving": 1.5,
    "p95": 2.1,
    "latency": 1.5,
    "real users": 2.4,
    "owned": 1.2,
    "pm": 0.8,
    "recruiter-feedback": 2.4,
}

STUFFER_PHRASES = {
    "ai enthusiast",
    "generative ai explorer",
    "taking online courses",
    "experimenting with langchain",
    "openai api for side projects",
    "augment my work",
    "grow my ai capabilities",
    "chatgpt",
}


@dataclass(frozen=True)
class RankedCandidate:
    candidate_id: str
    rank: int
    score: float
    reasoning: str
    raw_score: float


@dataclass
class CandidateScore:
    candidate: dict
    raw_score: float
    components: dict[str, float]
    facts: dict[str, object]


class Ranker:
    def __init__(self, reference_date: date | None = None) -> None:
        self.reference_date = reference_date

    def rank(self, candidates: Iterable[dict], limit: int = 100) -> list[RankedCandidate]:
        pool = list(candidates)
        reference = self.reference_date or self._infer_reference_date(pool)
        scored = [self.score_candidate(candidate, reference) for candidate in pool]
        scored.sort(key=lambda item: (-item.raw_score, item.candidate["candidate_id"]))

        top = scored[:limit]
        if not top:
            return []
        max_score = top[0].raw_score
        min_score = top[-1].raw_score
        spread = max(max_score - min_score, 1e-9)

        ranked: list[RankedCandidate] = []
        for index, item in enumerate(top, start=1):
            normalized = 0.55 + 0.44 * ((item.raw_score - min_score) / spread)
            ranked.append(
                RankedCandidate(
                    candidate_id=item.candidate["candidate_id"],
                    rank=index,
                    score=round(normalized, 6),
                    reasoning=self.reasoning(item, index),
                    raw_score=item.raw_score,
                )
            )
        return ranked

    def score_candidate(self, candidate: dict, reference: date) -> CandidateScore:
        profile = candidate["profile"]
        signals = candidate["redrob_signals"]
        career = candidate.get("career_history", [])
        skills = candidate.get("skills", [])
        title = norm(profile.get("current_title", ""))

        profile_text = norm(
            " ".join(
                [
                    profile.get("headline", ""),
                    profile.get("summary", ""),
                    profile.get("current_title", ""),
                    profile.get("current_industry", ""),
                ]
            )
        )
        career_text = norm(
            " ".join(
                " ".join(
                    [
                        item.get("title", ""),
                        item.get("company", ""),
                        item.get("industry", ""),
                        item.get("description", ""),
                    ]
                )
                for item in career
            )
        )
        skill_names = [norm(skill.get("name", "")) for skill in skills]
        all_text = f"{profile_text} {career_text} {' '.join(skill_names)}"

        title_score = self._title_score(title, career)
        career_score, career_hits = self._career_score(career_text, profile_text)
        skill_score, trusted_skills, ai_skill_count = self._skill_score(skills, signals)
        exp_score = self._experience_score(float(profile.get("years_of_experience", 0) or 0))
        company_score, company_facts = self._company_score(candidate)
        logistics_score = self._logistics_score(profile, signals)
        behavior_score = self._behavior_score(signals, reference)
        penalties, penalty_facts = self._penalties(
            candidate,
            career_score,
            skill_score,
            ai_skill_count,
            title,
            all_text,
        )

        raw = (
            title_score
            + career_score
            + skill_score
            + exp_score
            + company_score
            + logistics_score
            + behavior_score
            - penalties
        )

        components = {
            "title": title_score,
            "career": career_score,
            "skills": skill_score,
            "experience": exp_score,
            "company": company_score,
            "logistics": logistics_score,
            "behavior": behavior_score,
            "penalties": penalties,
        }
        facts = {
            "career_hits": career_hits,
            "trusted_skills": trusted_skills,
            "ai_skill_count": ai_skill_count,
            **company_facts,
            **penalty_facts,
        }
        return CandidateScore(candidate, raw, components, facts)

    def reasoning(self, item: CandidateScore, rank: int) -> str:
        candidate = item.candidate
        profile = candidate["profile"]
        signals = candidate["redrob_signals"]
        exp = profile.get("years_of_experience", 0)
        title = profile.get("current_title", "candidate")
        location = profile.get("location", "")
        skills = item.facts.get("trusted_skills", [])[:3]
        hits = item.facts.get("career_hits", [])[:3]

        skill_part = ", ".join(skills) if skills else "relevant ML/search skills"
        hit_part = ", ".join(hits) if hits else "production ML evidence"
        availability = (
            f"response rate {signals.get('recruiter_response_rate', 0):.2f}, "
            f"notice {signals.get('notice_period_days', 'n/a')}d"
        )
        concern = self._concern(item)

        if rank <= 20:
            return (
                f"{title} with {exp:.1f} yrs in {location}; career evidence includes "
                f"{hit_part}, backed by {skill_part}. Strong JD fit with {availability}"
                f"{concern}"
            )
        if rank <= 60:
            middle_concern = self._middle_rank_concern(concern)
            return (
                f"{title} with {exp:.1f} yrs; matches the JD through {hit_part} and "
                f"{skill_part}. Kept below the top tier because {middle_concern}."
            )
        return (
            f"{title} with {exp:.1f} yrs has adjacent Senior AI Engineer evidence via "
            f"{hit_part} and {skill_part}. Included as a lower-confidence fit; "
            f"{availability}{concern}"
        )

    def _infer_reference_date(self, candidates: list[dict]) -> date:
        dates = [
            parse_date(c["redrob_signals"].get("last_active_date"))
            for c in candidates
            if c.get("redrob_signals")
        ]
        return max(d for d in dates if d is not None)

    def _title_score(self, title: str, career: list[dict]) -> float:
        score = TITLE_WEIGHTS.get(title, 0.0)
        historical_titles = {norm(job.get("title", "")) for job in career}
        for job_title in historical_titles:
            score += 0.35 * TITLE_WEIGHTS.get(job_title, 0.0)
        if "research" in title:
            score -= 3.0
        return min(score, 30.0)

    def _career_score(self, career_text: str, profile_text: str) -> tuple[float, list[str]]:
        combined = f"{profile_text} {career_text}"
        score = 0.0
        hits: list[str] = []
        for phrase, weight in CAREER_PHRASES.items():
            count = combined.count(phrase)
            if count:
                score += weight * min(count, 3)
                if weight >= 3.0 and len(hits) < 8:
                    hits.append(display_phrase(phrase))

        search_depth = sum(
            1
            for phrase in (
                "retrieval",
                "ranking",
                "semantic search",
                "vector search",
                "recommendation",
                "bm25",
                "faiss",
                "pinecone",
                "ndcg",
                "mrr",
            )
            if phrase in combined
        )
        production_depth = sum(
            1
            for phrase in ("production", "shipped", "deployed", "real users", "latency", "a/b")
            if phrase in combined
        )
        if search_depth >= 4 and production_depth >= 2:
            score += 12.0
            hits.insert(0, "production retrieval/ranking")
        elif search_depth >= 2 and production_depth >= 1:
            score += 5.0
        return min(score, 58.0), dedupe(hits)

    def _skill_score(self, skills: list[dict], signals: dict) -> tuple[float, list[str], int]:
        assessment_scores = {
            norm(name): float(score)
            for name, score in signals.get("skill_assessment_scores", {}).items()
        }
        total = 0.0
        trusted: list[tuple[float, str]] = []
        ai_skill_count = 0
        for skill in skills:
            name = norm(skill.get("name", ""))
            if not name:
                continue
            base = SKILL_WEIGHTS.get(name, 0.0)
            if base <= 0:
                continue
            ai_skill_count += 1
            prof = norm(skill.get("proficiency", ""))
            prof_factor = {
                "beginner": 0.35,
                "intermediate": 0.68,
                "advanced": 1.0,
                "expert": 1.18,
            }.get(prof, 0.6)
            months = max(0, int(skill.get("duration_months", 0) or 0))
            duration_factor = min(1.25, 0.35 + math.log1p(months) / 4.2)
            endorsements = max(0, int(skill.get("endorsements", 0) or 0))
            endorsement_factor = min(1.15, 0.7 + math.log1p(endorsements) / 8.0)
            assessment = assessment_scores.get(name)
            assessment_factor = 1.0
            if assessment is not None:
                assessment_factor += max(-0.25, min(0.35, (assessment - 60.0) / 120.0))
            value = base * prof_factor * duration_factor * endorsement_factor * assessment_factor
            total += value
            if value >= 1.1:
                trusted.append((value, display_phrase(name)))
        trusted.sort(reverse=True)
        return min(total, 28.0), [name for _, name in trusted[:8]], ai_skill_count

    def _experience_score(self, years: float) -> float:
        if years < 3.5:
            return -9.0
        if years < 5.0:
            return 4.0 + (years - 3.5) * 2.0
        if years <= 9.0:
            return 13.0 - abs(years - 7.0) * 0.7
        if years <= 11.0:
            return 7.0 - (years - 9.0) * 1.5
        if years <= 13.0:
            return 2.0 - (years - 11.0) * 1.5
        return -5.0

    def _company_score(self, candidate: dict) -> tuple[float, dict[str, object]]:
        career = candidate.get("career_history", [])
        companies = [norm(job.get("company", "")) for job in career]
        industries = [norm(job.get("industry", "")) for job in career]
        product_roles = sum(1 for company in companies if company in PRODUCT_COMPANIES)
        consulting_roles = sum(
            1
            for company, industry in zip(companies, industries)
            if company in CONSULTING_COMPANIES or industry in {"it services", "consulting"}
        )
        score = 0.0
        if product_roles:
            score += min(8.0, 2.5 * product_roles)
        if consulting_roles and consulting_roles == len(career):
            score -= 9.0
        elif consulting_roles >= 2 and product_roles == 0:
            score -= 5.0
        return score, {"product_roles": product_roles, "consulting_roles": consulting_roles}

    def _logistics_score(self, profile: dict, signals: dict) -> float:
        location = norm(profile.get("location", ""))
        country = norm(profile.get("country", ""))
        score = 0.0
        if country == "india":
            score += 3.0
            if any(city in location for city in PREFERRED_CITIES):
                score += 5.0
            elif any(city in location for city in TIER1_CITIES):
                score += 3.0
            else:
                score += 1.0
        else:
            score -= 4.0
        if signals.get("willing_to_relocate"):
            score += 3.0
        mode = norm(signals.get("preferred_work_mode", ""))
        if mode in {"hybrid", "flexible", "onsite"}:
            score += 1.0
        elif mode == "remote":
            score -= 0.5
        return score

    def _behavior_score(self, signals: dict, reference: date) -> float:
        score = 0.0
        last_active = parse_date(signals.get("last_active_date"))
        if last_active:
            days = (reference - last_active).days
            if days <= 14:
                score += 5.0
            elif days <= 30:
                score += 4.0
            elif days <= 60:
                score += 3.0
            elif days <= 120:
                score += 1.0
            else:
                score -= 3.0

        response_rate = float(signals.get("recruiter_response_rate", 0) or 0)
        score += response_rate * 6.0
        if response_rate >= 0.75:
            score += 1.5
        elif response_rate < 0.12:
            score -= 2.5

        response_hours = float(signals.get("avg_response_time_hours", 999) or 999)
        if response_hours <= 24:
            score += 3.0
        elif response_hours <= 72:
            score += 2.0
        elif response_hours <= 168:
            score += 0.5
        elif response_hours >= 220:
            score -= 1.0

        notice = int(signals.get("notice_period_days", 180) or 180)
        if notice <= 30:
            score += 4.0
        elif notice <= 60:
            score += 2.0
        elif notice >= 120:
            score -= 3.0

        if signals.get("open_to_work_flag"):
            score += 3.0
        score += min(2.0, float(signals.get("profile_completeness_score", 0) or 0) / 50.0)
        score += min(4.0, math.log1p(int(signals.get("saved_by_recruiters_30d", 0) or 0)))
        score += min(3.0, float(signals.get("interview_completion_rate", 0) or 0) * 3.0)
        offer_acceptance = float(signals.get("offer_acceptance_rate", -1) or -1)
        if offer_acceptance >= 0:
            score += offer_acceptance * 2.0
        github = float(signals.get("github_activity_score", -1) or -1)
        if github >= 0:
            score += min(3.0, github / 30.0)
        score += 0.35 * sum(
            1
            for flag in ("verified_email", "verified_phone", "linkedin_connected")
            if signals.get(flag)
        )
        return min(score, 25.0)

    def _penalties(
        self,
        candidate: dict,
        career_score: float,
        skill_score: float,
        ai_skill_count: int,
        title: str,
        all_text: str,
    ) -> tuple[float, dict[str, object]]:
        profile = candidate["profile"]
        signals = candidate["redrob_signals"]
        career = candidate.get("career_history", [])
        skills = candidate.get("skills", [])
        penalty = 0.0
        reasons: list[str] = []

        stuffer_hits = sum(1 for phrase in STUFFER_PHRASES if phrase in all_text)
        if stuffer_hits >= 2 and career_score < 18.0:
            penalty += 20.0
            reasons.append("AI-keyword/course narrative")
        if title in NEGATIVE_TITLES and career_score < 16.0:
            penalty += 22.0
            reasons.append("non-AI current role")
        elif title in NEGATIVE_TITLES and career_score < 28.0:
            penalty += 8.0

        if skill_score > 16.0 and career_score < 16.0:
            penalty += 12.0
            reasons.append("skills not supported by work history")
        if ai_skill_count >= 8 and career_score < 16.0:
            penalty += 8.0

        if "computer vision" in all_text and not any(
            phrase in all_text
            for phrase in ("retrieval", "ranking", "semantic search", "recommendation")
        ):
            penalty += 8.0
            reasons.append("CV-heavy without IR depth")

        if "research" in title and "production" not in all_text and "deployed" not in all_text:
            penalty += 8.0
            reasons.append("research-only risk")

        durations = [int(job.get("duration_months", 0) or 0) for job in career]
        if len(durations) >= 4 and sum(1 for months in durations if months < 18) >= 3:
            penalty += 4.0
            reasons.append("short tenures")

        salary = signals.get("expected_salary_range_inr_lpa", {})
        if float(salary.get("min", 0) or 0) > float(salary.get("max", 0) or 0):
            penalty += 30.0
            reasons.append("invalid salary range")

        expert_zeroish = sum(
            1
            for skill in skills
            if norm(skill.get("proficiency", "")) == "expert"
            and int(skill.get("duration_months", 0) or 0) <= 6
        )
        if expert_zeroish >= 4:
            penalty += 25.0
            reasons.append("implausible expert skills")

        profile_years = float(profile.get("years_of_experience", 0) or 0)
        career_years = sum(durations) / 12.0
        if career_years and abs(career_years - profile_years) > 4.0:
            penalty += 10.0
            reasons.append("experience mismatch")

        if signals.get("recruiter_response_rate", 0) < 0.08 and career_score < 42:
            penalty += 5.0
            reasons.append("very low response")

        return penalty, {"penalty_reasons": reasons}

    def _concern(self, item: CandidateScore) -> str:
        signals = item.candidate["redrob_signals"]
        reasons = item.facts.get("penalty_reasons", [])
        if reasons:
            return f"; concern: {reasons[0]}."
        if int(signals.get("notice_period_days", 0) or 0) >= 90:
            return "; concern: longer notice period."
        if float(signals.get("recruiter_response_rate", 0) or 0) < 0.3:
            return "; concern: weaker recruiter response signal."
        if not signals.get("open_to_work_flag"):
            return "; concern: not explicitly open to work."
        return "."

    def _middle_rank_concern(self, concern: str) -> str:
        if not concern or concern == ".":
            return "signals or depth are less decisive"
        cleaned = concern.strip()
        cleaned = cleaned.removeprefix("; concern:").strip()
        return cleaned.rstrip(".")


def norm(value: object) -> str:
    return " ".join(str(value).lower().replace("_", " ").split())


def display_phrase(value: str) -> str:
    replacements = {
        "ndcg": "NDCG",
        "mrr": "MRR",
        "bm25": "BM25",
        "faiss": "FAISS",
        "rag": "RAG",
        "llms": "LLMs",
        "fine-tuning llms": "Fine-tuning LLMs",
        "opensearch": "OpenSearch",
        "pgvector": "pgvector",
        "p95": "p95 latency",
        "a/b": "A/B testing",
        "mLOps".lower(): "MLOps",
    }
    if value in replacements:
        return replacements[value]
    return " ".join(part.upper() if part in {"llm", "nlp", "ai"} else part.capitalize() for part in value.split())


def dedupe(values: list[str]) -> list[str]:
    seen = set()
    out = []
    for value in values:
        key = value.lower()
        if key not in seen:
            seen.add(key)
            out.append(value)
    return out


def parse_date(value: object) -> date | None:
    if not value:
        return None
    try:
        year, month, day = map(int, str(value).split("-"))
    except ValueError:
        return None
    return date(year, month, day)
