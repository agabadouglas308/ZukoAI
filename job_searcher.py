import requests
import logging
import re
from groq import Groq
from config import GROQ_API_KEY
import outcome_tracker

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

groq_client = Groq(api_key=GROQ_API_KEY)

TIMEOUT = 10


# ── Sources ─────────────────────────────────────

def _fetch_remotive(term):
    """Remotive — remote jobs worldwide. No key."""
    try:
        r = requests.get(
            "https://remotive.com/api/remote-jobs",
            params={"search": term, "limit": 20},
            timeout=TIMEOUT,
        )
        r.raise_for_status()
        data = r.json()
        out = []
        for j in data.get("jobs", []):
            out.append({
                "title": j.get("title", ""),
                "company": j.get("company_name", ""),
                "location": j.get("candidate_required_location", "Remote"),
                "url": j.get("url", ""),
                "source": "Remotive",
                "salary": j.get("salary", "") or "",
                "type": j.get("job_type", ""),
                "description": j.get("description", "")[:500],
                "date": j.get("publication_date", ""),
            })
        return out
    except Exception as e:
        logger.warning(f"Remotive failed: {e}")
        return []


def _fetch_arbeitnow(term):
    """Arbeitnow — EU/remote. No key."""
    try:
        r = requests.get(
            "https://www.arbeitnow.com/api/job-board-api",
            timeout=TIMEOUT,
        )
        r.raise_for_status()
        data = r.json()
        term_lower = term.lower()
        out = []
        for j in data.get("data", []):
            title = j.get("title", "")
            desc = j.get("description", "")
            if term_lower not in title.lower() and term_lower not in desc.lower():
                continue
            out.append({
                "title": title,
                "company": j.get("company_name", ""),
                "location": j.get("location", "Remote" if j.get("remote") else ""),
                "url": j.get("url", ""),
                "source": "Arbeitnow",
                "salary": "",
                "type": ", ".join(j.get("job_types", [])),
                "description": desc[:500],
                "date": j.get("created_at", ""),
            })
            if len(out) >= 20:
                break
        return out
    except Exception as e:
        logger.warning(f"Arbeitnow failed: {e}")
        return []


def _fetch_jobicy(term):
    """Jobicy — remote jobs. No key."""
    try:
        r = requests.get(
            "https://jobicy.com/api/v2/remote-jobs",
            params={"count": 20, "tag": term},
            timeout=TIMEOUT,
        )
        r.raise_for_status()
        data = r.json()
        out = []
        for j in data.get("jobs", []):
            out.append({
                "title": j.get("jobTitle", ""),
                "company": j.get("companyName", ""),
                "location": j.get("jobGeo", "Remote"),
                "url": j.get("url", ""),
                "source": "Jobicy",
                "salary": "",
                "type": ", ".join(j.get("jobType", [])) if isinstance(j.get("jobType"), list) else j.get("jobType", ""),
                "description": j.get("jobExcerpt", "")[:500],
                "date": j.get("pubDate", ""),
            })
        return out
    except Exception as e:
        logger.warning(f"Jobicy failed: {e}")
        return []


def _fetch_himalayas(term):
    """Himalayas — remote jobs. No key."""
    try:
        r = requests.get(
            "https://himalayas.app/jobs/api/search",
            params={"query": term, "limit": 20},
            timeout=TIMEOUT,
        )
        r.raise_for_status()
        data = r.json()
        out = []
        for j in data.get("jobs", []):
            out.append({
                "title": j.get("title", ""),
                "company": j.get("companyName", ""),
                "location": ", ".join(j.get("locationRestrictions", []) or ["Remote"]),
                "url": j.get("applicationLink", "") or j.get("guid", ""),
                "source": "Himalayas",
                "salary": j.get("salary", "") or "",
                "type": j.get("employmentType", ""),
                "description": (j.get("description", "") or "")[:500],
                "date": j.get("pubDate", ""),
            })
        return out
    except Exception as e:
        logger.warning(f"Himalayas failed: {e}")
        return []


# ── Public API ──────────────────────────────────

@outcome_tracker.tracked("jobs/search")
def search_jobs(job_title, location="Uganda"):
    """Search across multiple free job boards. Returns a normalized list."""
    if not job_title.strip():
        return []

    term = job_title.strip()

    results = []
    results.extend(_fetch_remotive(term))
    results.extend(_fetch_arbeitnow(term))
    results.extend(_fetch_jobicy(term))
    results.extend(_fetch_himalayas(term))

    # Dedupe by (title, company)
    seen = set()
    unique = []
    for j in results:
        key = (j["title"].lower(), j["company"].lower())
        if key in seen or not j["title"]:
            continue
        seen.add(key)
        unique.append(j)

    # If the user's location is anywhere in the listing, prioritize it
    loc_lower = location.lower()
    unique.sort(key=lambda j: (loc_lower not in j["location"].lower() if j["location"] else True))

    return unique[:30]


# ── Analysis helpers (AI-based) ─────────────────

def analyse_fit(job_description, job_title):
    """Score how well a job fits Douglas. Returns (score, analysis)."""
    try:
        response = groq_client.chat.completions.create(
            model="qwen/qwen3.8-27b",
            max_tokens=400,
            messages=[
                {"role": "system", "content": "You evaluate job fit. Give a score 0-100 and 2-3 sentences of analysis."},
                {"role": "user", "content": f"Job: {job_title}\n\nDescription:\n{job_description[:2000]}"}
            ]
        )
        text = response.choices[0].message.content.strip()
        # Try to extract a number for the score
        match = re.search(r"\b(\d{1,3})\b", text)
        score = int(match.group(1)) if match else 50
        return min(score, 100), text
    except Exception as e:
        logger.error(f"analyse_fit failed: {e}")
        return 50, f"Could not analyse: {e}"


def extract_email(text):
    """Extract the first email address from a job description."""
    if not text:
        return None
    match = re.search(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}", text)
    return match.group(0) if match else None


def write_cover_letter(job_description, company_name="Company", role_name="Software Developer"):
    """Generate a cover letter with Groq."""
    try:
        response = groq_client.chat.completions.create(
            model="qwen/qwen3.8-27b",
            max_tokens=800,
            messages=[
                {"role": "system", "content": "You write concise, authentic cover letters for Douglas, a self-taught software engineering student from Uganda building an AI agent called Zuko."},
                {"role": "user", "content": f"Write a cover letter for:\nRole: {role_name}\nCompany: {company_name}\n\nJob description:\n{job_description[:2000]}\n\nUnder 300 words. No placeholders like [Your Name]."}
            ]
        )
        return response.choices[0].message.content
    except Exception as e:
        logger.error(f"write_cover_letter failed: {e}")
        return f"Could not generate cover letter: {e}"