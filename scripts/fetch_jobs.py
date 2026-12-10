"""Collect new jobs for Data Analysis, Data Engineering, AI Automation and Network Engineering.

Runs every morning from .github/workflows/jobs.yml and writes jobs.json for the app.
Free sources (no key): Jobicy, Remotive, Arbeitnow.
Optional: JSearch (Google for Jobs — includes LinkedIn, Indeed, Glassdoor, Bayt… listings)
when the repository secret RAPIDAPI_KEY is set.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "jobs.json"
KEEP_DAYS = 21
MAX_JOBS = 800
UA = {"User-Agent": "study-center-jobs/1.0 (+https://github.com)"}

TRACKS = [  # matched against the job title, in this order — the first match wins
    ("de", r"data engineer|daten-?ingenieur|analytics engineer|\betl\b|\belt\b|data platform|big data|databricks|\bspark\b|data warehouse|\bdwh\b|data pipeline|\bdbt\b|snowflake|airflow|kafka|data architect|bi engineer"),
    ("ai", r"ai automation|automation engineer|automation specialist|automation developer|automation consultant|workflow automation|process automation|intelligent automation|\brpa\b|n8n|zapier|make\.com|power automate|uipath|ai engineer|ai developer|ai specialist|ai consultant|machine learning|\bml\b|mlops|\bllm|genai|generative ai|prompt engineer|\bnlp\b|deep learning|computer vision|data scientist|künstliche intelligenz|\bki[- ]"),
    ("net", r"network engineer|network administrator|network admin|network specialist|network security|network architect|noc engineer|\bnoc\b|ccna|ccnp|ccie|cisco|netzwerk|infrastructure engineer|system administrator|systemadministrator|sysadmin|it-administrator|it infrastructure|firewall|fortinet|palo alto|telecom engineer|network technician|systemintegration"),
    ("da", r"data analyst|datenanalyst|data analysis|business intelligence|\bbi\b|power bi|tableau|reporting analyst|reporting specialist|insights analyst|analytics specialist|business analyst|financial analyst|marketing analyst|product analyst|operations analyst|sql analyst|data specialist|\bexcel\b"),
]
# industrial / trade jobs that share words like "automation" or "network"
EXCLUDE = r"ausbildung|elektroniker|elektriker|elektrotechni|mechatroni|automatiker|\bsps\b|\bplc\b|schaltschrank|anlagen|maschinenbau|techniker|monteur|fahrer|pflege|verkäufer|lager"
JSEARCH_QUERIES = [  # 4 calls/day ≈ 120/month, inside JSearch's free plan
    ("data analyst OR power bi OR business intelligence jobs in Egypt", "eg"),
    ("data engineer OR ETL developer OR analytics engineer jobs in Egypt", "eg"),
    ("AI automation OR machine learning engineer OR RPA developer jobs in Egypt", "eg"),
    ("network engineer OR NOC engineer OR network administrator jobs in Egypt", "eg"),
]
JOBICY_TAGS = ["data analyst", "data engineer", "automation", "machine learning", "network engineer", "business intelligence"]


def get_json(url: str, headers: dict | None = None, timeout: int = 30):
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def classify(title: str, extra: str = "") -> str | None:
    t = (title or "").lower()
    if re.search(EXCLUDE, t):
        return None
    for tid, pattern in TRACKS:
        if re.search(pattern, t):
            return tid
    return None


def norm_date(v) -> str:
    if v in (None, ""):
        return dt.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    if isinstance(v, (int, float)):
        return dt.datetime.utcfromtimestamp(v).strftime("%Y-%m-%dT%H:%M:%SZ")
    s = str(v).strip().replace(" ", "T")
    return s[:19] + ("Z" if len(s) >= 19 else "")


def job(src: str, raw_id, title, company, location, url, posted, remote=False, extra="") -> dict | None:
    title = re.sub(r"\s+", " ", str(title or "")).strip()
    url = str(url or "").strip()
    if not title or not url.startswith("https://"):
        return None
    track = classify(title, extra)
    if not track:
        return None
    jid = hashlib.md5(f"{src}|{raw_id or url}".encode()).hexdigest()[:14]
    return {"id": jid, "title": title[:160], "company": str(company or "")[:80], "location": str(location or ("Remote" if remote else ""))[:80],
            "remote": bool(remote), "url": url, "posted": norm_date(posted), "source": src, "track": track}


def _jsearch_items(data):
    """JSearch answers either {"data": [...]} (older versions) or {"data": {"jobs": [...], "cursor": ...}} (v5)."""
    d = data.get("data") if isinstance(data, dict) else data
    if isinstance(d, dict):
        d = d.get("jobs") or d.get("data") or d.get("results") or []
    return d or []


def from_jsearch(key: str):
    headers = {"X-RapidAPI-Key": key, "X-RapidAPI-Host": "jsearch.p.rapidapi.com"}
    path = None
    for q, country in JSEARCH_QUERIES:
        params = urllib.parse.urlencode({"query": q, "num_pages": 1, "country": country, "date_posted": "3days"})
        data = None
        for cand in ([path] if path else ["search", "search-v2"]):
            try:
                data = get_json(f"https://jsearch.p.rapidapi.com/{cand}?{params}", headers)
                path = cand
                break
            except urllib.error.HTTPError as e:
                if e.code != 404 or cand == "search-v2":
                    raise
        for j in _jsearch_items(data):
            loc = ", ".join(x for x in [j.get("job_city"), j.get("job_state"), j.get("job_country")] if x) or j.get("job_location") or ""
            link = j.get("job_apply_link") or (j.get("apply_options") or [{}])[0].get("apply_link") or j.get("job_google_link")
            yield job(j.get("job_publisher") or "Google Jobs", j.get("job_id"), j.get("job_title"), j.get("employer_name"), loc,
                      link, j.get("job_posted_at_datetime_utc") or j.get("job_posted_at_timestamp"), j.get("job_is_remote"))
        time.sleep(1)


def from_jobicy():
    for tag in JOBICY_TAGS:
        data = get_json("https://jobicy.com/api/v2/remote-jobs?" + urllib.parse.urlencode({"count": 50, "tag": tag}))
        for j in data.get("jobs") or []:
            yield job("Jobicy", j.get("id"), j.get("jobTitle"), j.get("companyName"), f"Remote · {j.get('jobGeo') or 'Anywhere'}",
                      j.get("url"), j.get("pubDate"), True, " ".join(j.get("jobIndustry") or []))
        time.sleep(1)


def from_remotive():
    data = get_json("https://remotive.com/api/remote-jobs?limit=300")
    for j in data.get("jobs") or []:
        yield job("Remotive", j.get("id"), j.get("title"), j.get("company_name"), f"Remote · {j.get('candidate_required_location') or 'Anywhere'}",
                  j.get("url"), j.get("publication_date"), True, f"{j.get('category', '')} {' '.join(j.get('tags') or [])}")


def from_arbeitnow():
    for page in (1, 2, 3):
        data = get_json(f"https://www.arbeitnow.com/api/job-board-api?page={page}")
        for j in data.get("data") or []:
            yield job("Arbeitnow", j.get("slug"), j.get("title"), j.get("company_name"), j.get("location") or "Germany",
                      j.get("url"), j.get("created_at"), j.get("remote"), " ".join(j.get("tags") or []))
        time.sleep(1)


def main() -> int:
    old = {}
    if OUT.exists():
        try:
            old = {}
            for j in json.loads(OUT.read_text(encoding="utf-8")).get("jobs", []):
                tr = classify(j.get("title", ""))  # re-check older jobs with the current rules
                if tr:
                    j["track"] = tr
                    old[j["id"]] = j
        except Exception:
            old = {}
    sources = [("jobicy", from_jobicy), ("remotive", from_remotive), ("arbeitnow", from_arbeitnow)]
    key = os.environ.get("RAPIDAPI_KEY", "").strip()
    if key:
        sources.insert(0, ("jsearch", lambda: from_jsearch(key)))
    today = dt.date.today().isoformat()
    found, stats = {}, {}
    for name, fn in sources:
        n = 0
        try:
            for j in fn():
                if j and j["id"] not in found:
                    j["first"] = old.get(j["id"], {}).get("first", today)
                    found[j["id"]] = j
                    n += 1
            stats[name] = n
        except Exception as e:  # one broken source must not stop the others
            stats[name] = f"error: {e.__class__.__name__}: {str(e)[:120]}"
        print(f"{name}: {stats[name]}")
    cutoff = (dt.date.today() - dt.timedelta(days=KEEP_DAYS)).isoformat()
    for jid, j in old.items():  # keep recent jobs that a source no longer returns
        if jid not in found and j.get("first", "") >= cutoff:
            found[jid] = j
    jobs, seen = [], set()
    for j in sorted(found.values(), key=lambda j: (j.get("posted") or ""), reverse=True):
        sig = (j["title"].lower(), (j.get("company") or "").lower())  # same job listed twice
        if sig not in seen:
            seen.add(sig)
            jobs.append(j)
    jobs = [j for j in jobs if (j.get("posted") or "")[:10] >= cutoff or j.get("first", "") >= cutoff][:MAX_JOBS]
    OUT.write_text(json.dumps({"updated": dt.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"), "sources": stats, "jobs": jobs},
                              ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"saved {len(jobs)} jobs → {OUT.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
