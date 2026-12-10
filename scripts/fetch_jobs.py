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
# Skills that employers ask for. name → (regex, tracks it matters for). Shared with the app for CV / ATS matching.
SKILLS = {
    "SQL": (r"\bsql\b|t-sql|pl/sql|mysql|postgres|sql server", "da de"),
    "Excel": (r"\bexcel\b|spreadsheets?|vlookup|xlookup|pivot tables?", "da"),
    "Power BI": (r"power ?bi", "da de"),
    "DAX": (r"\bdax\b", "da"),
    "Power Query": (r"power ?query", "da"),
    "Tableau": (r"tableau", "da"),
    "Looker": (r"looker", "da"),
    "Python": (r"\bpython\b", "da de ai"),
    "R": (r"\bR\b(?! ?&)|rstudio", "da"),
    "Pandas": (r"pandas", "da de ai"),
    "Statistics": (r"statistic|hypothesis test|regression", "da ai"),
    "A/B testing": (r"a/b test|ab test|experimentation", "da"),
    "Data visualization": (r"data visuali[sz]ation|dashboards?", "da"),
    "Data modeling": (r"data model(l)?ing|star schema|dimensional model", "da de"),
    "Google Analytics": (r"google analytics|\bga4\b", "da"),
    "ETL": (r"\betl\b|\belt\b|data pipelines?", "de da"),
    "Spark": (r"\bspark\b|pyspark", "de"),
    "Airflow": (r"airflow", "de"),
    "dbt": (r"\bdbt\b", "de"),
    "Kafka": (r"kafka", "de"),
    "Databricks": (r"databricks", "de"),
    "Snowflake": (r"snowflake", "de"),
    "BigQuery": (r"bigquery", "de"),
    "Microsoft Fabric": (r"microsoft fabric|\bfabric\b", "de"),
    "Azure Data Factory": (r"data factory|\badf\b", "de"),
    "Azure": (r"\bazure\b", "de ai net"),
    "AWS": (r"\baws\b|amazon web services|redshift|\bs3\b|glue", "de ai net"),
    "GCP": (r"\bgcp\b|google cloud", "de ai"),
    "Docker": (r"docker|containers?", "de ai"),
    "Kubernetes": (r"kubernetes|\bk8s\b", "de ai"),
    "Terraform": (r"terraform", "de net"),
    "Git": (r"\bgit\b|github|gitlab", "de ai"),
    "CI/CD": (r"ci/cd|continuous integration|github actions|jenkins", "de ai"),
    "NoSQL": (r"nosql|mongodb|cassandra|dynamodb", "de"),
    "Data warehousing": (r"data warehous|\bdwh\b|lakehouse|data lake", "de da"),
    "Scala": (r"\bscala\b", "de"),
    "Machine Learning": (r"machine learning|\bml\b", "ai"),
    "Deep Learning": (r"deep learning|neural network", "ai"),
    "PyTorch": (r"pytorch", "ai"),
    "TensorFlow": (r"tensorflow|keras", "ai"),
    "scikit-learn": (r"scikit|sklearn", "ai"),
    "LLMs": (r"\bllms?\b|large language model|gpt|openai|claude|gemini", "ai"),
    "LangChain": (r"langchain|llamaindex", "ai"),
    "RAG": (r"\brag\b|retrieval.augmented|vector (db|database|store)", "ai"),
    "Prompt engineering": (r"prompt engineering|prompting", "ai"),
    "NLP": (r"\bnlp\b|natural language", "ai"),
    "Computer Vision": (r"computer vision|opencv", "ai"),
    "MLOps": (r"mlops|model deployment", "ai"),
    "n8n": (r"\bn8n\b", "ai"),
    "Zapier / Make": (r"zapier|make\.com|integromat", "ai"),
    "Power Automate": (r"power automate", "ai"),
    "RPA (UiPath)": (r"\brpa\b|uipath|automation anywhere|blue prism", "ai"),
    "REST APIs": (r"\bapis?\b|rest(ful)?|webhooks?", "ai de"),
    "JavaScript": (r"javascript|typescript|node\.?js", "ai"),
    "CCNA": (r"ccna", "net"),
    "CCNP": (r"ccnp", "net"),
    "Cisco": (r"cisco", "net"),
    "Routing & switching": (r"routing|switching|routers?|switches", "net"),
    "TCP/IP": (r"tcp/ip|tcp|subnet", "net"),
    "BGP / OSPF": (r"\bbgp\b|ospf|eigrp", "net"),
    "VLANs": (r"vlan", "net"),
    "Firewalls": (r"firewall", "net"),
    "Fortinet": (r"fortinet|fortigate", "net"),
    "Palo Alto": (r"palo alto", "net"),
    "VPN": (r"\bvpn\b|ipsec", "net"),
    "SD-WAN": (r"sd-?wan", "net"),
    "MPLS": (r"mpls", "net"),
    "Wireshark": (r"wireshark|packet capture", "net"),
    "Linux": (r"\blinux\b|bash|unix", "net de ai"),
    "Windows Server": (r"windows server|active directory|\bdns\b|\bdhcp\b", "net"),
    "VMware": (r"vmware|virtuali[sz]ation|hyper-v", "net"),
    "VoIP": (r"voip|\bsip\b|unified communications", "net"),
    "Network security": (r"network security|\bids\b|\bips\b|siem", "net"),
    "Ansible": (r"ansible|network automation", "net"),
    "Agile / Scrum": (r"agile|scrum|kanban", "da de ai net"),
    "English": (r"english|fluent", "da de ai net"),
    "German": (r"german|deutsch", "da de ai net"),
    "Communication": (r"communication skills|stakeholder", "da de ai net"),
}
SKILL_RE = {k: re.compile(v[0], re.I) for k, v in SKILLS.items()}


def skills_in(text: str) -> list[str]:
    return [k for k, rx in SKILL_RE.items() if rx.search(text or "")]


JSEARCH_QUERIES = [  # 6 calls/day ≈ 180/month, inside JSearch's free 200
    ("data analyst in Egypt", "eg"),
    ("power bi business intelligence in Egypt", "eg"),
    ("data engineer in Egypt", "eg"),
    ("AI engineer machine learning in Egypt", "eg"),
    ("RPA automation developer in Egypt", "eg"),
    ("network engineer in Egypt", "eg"),
]
JOBICY_TAGS = ["data analyst", "data engineer", "automation", "machine learning", "network engineer", "business intelligence"]


def get_json(url: str, headers: dict | None = None, timeout: int = 30):
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def classify(title: str, extra: str = "") -> str | None:
    t = (title or "").lower()
    if re.search(EXCLUDE, t) or re.search(r"test automation|qa automation|automation test|\bsdet\b", t):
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


def clean_text(html) -> str:
    """Job description as plain text (kept short) — used by the app to tailor a CV to one job."""
    t = re.sub(r"<(br|/p|/li|/h\d)[^>]*>", "\n", str(html or ""), flags=re.I)
    t = re.sub(r"<li[^>]*>", "\n• ", t, flags=re.I)
    t = re.sub(r"<[^>]+>", " ", t)
    t = re.sub(r"&nbsp;|&#160;", " ", t).replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").replace("&#39;", "'").replace("&quot;", '"')
    t = re.sub(r"[ \t]+", " ", t)
    return re.sub(r"\n\s*\n+", "\n", t).strip()


def job(src: str, raw_id, title, company, location, url, posted, remote=False, extra="", desc="") -> dict | None:
    title = re.sub(r"\s+", " ", str(title or "")).strip()
    url = str(url or "").strip()
    if not title or not url.startswith("https://"):
        return None
    track = classify(title, extra)
    if not track:
        return None
    jid = hashlib.md5(f"{src}|{raw_id or url}".encode()).hexdigest()[:14]
    return {"id": jid, "title": title[:160], "company": str(company or "")[:80], "location": str(location or ("Remote" if remote else ""))[:80],
            "remote": bool(remote), "url": url, "posted": norm_date(posted), "source": src, "track": track,
            "sk": skills_in(title + " " + re.sub(r"<[^>]+>", " ", str(desc or "")) + " " + str(extra or ""))[:20],
            "d": clean_text(desc)[:1800]}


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
        params = urllib.parse.urlencode({"query": q, "num_pages": 1, "country": country, "date_posted": "week"})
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
                      link, j.get("job_posted_at_datetime_utc") or j.get("job_posted_at_timestamp"), j.get("job_is_remote"),
                      desc=f"{j.get('job_description') or ''} {' '.join(sum((v for v in (j.get('job_highlights') or {}).values() if isinstance(v, list)), []))}")
        time.sleep(1)


def from_jobicy():
    for tag in JOBICY_TAGS:
        data = get_json("https://jobicy.com/api/v2/remote-jobs?" + urllib.parse.urlencode({"count": 50, "tag": tag}))
        for j in data.get("jobs") or []:
            yield job("Jobicy", j.get("id"), j.get("jobTitle"), j.get("companyName"), f"Remote · {j.get('jobGeo') or 'Anywhere'}",
                      j.get("url"), j.get("pubDate"), True, " ".join(j.get("jobIndustry") or []), desc=f"{j.get('jobExcerpt') or ''} {j.get('jobDescription') or ''}")
        time.sleep(1)


def from_remotive():
    data = get_json("https://remotive.com/api/remote-jobs?limit=300")
    for j in data.get("jobs") or []:
        yield job("Remotive", j.get("id"), j.get("title"), j.get("company_name"), f"Remote · {j.get('candidate_required_location') or 'Anywhere'}",
                  j.get("url"), j.get("publication_date"), True, f"{j.get('category', '')} {' '.join(j.get('tags') or [])}", desc=j.get("description"))


def from_arbeitnow():
    for page in (1, 2, 3):
        data = get_json(f"https://www.arbeitnow.com/api/job-board-api?page={page}")
        for j in data.get("data") or []:
            yield job("Arbeitnow", j.get("slug"), j.get("title"), j.get("company_name"), j.get("location") or "Germany",
                      j.get("url"), j.get("created_at"), j.get("remote"), " ".join(j.get("tags") or []), desc=j.get("description"))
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
    demand = {}
    egypt = re.compile(r"egypt|\beg\b|cairo|giza|alexandria|مصر|القاهرة|الجيزة", re.I)
    for scope, pool in (("all", jobs), ("eg", [j for j in jobs if egypt.search(j.get("location") or "")])):
        for tid in ("da", "de", "ai", "net"):
            tj = [j for j in pool if j.get("track") == tid and j.get("sk")]
            cnt = {}
            for j in tj:
                for k in j["sk"]:
                    cnt[k] = cnt.get(k, 0) + 1
            demand.setdefault(scope, {})[tid] = {"n": len(tj), "top": sorted(([k, v, round(v / len(tj) * 100)] for k, v in cnt.items()), key=lambda x: -x[1])[:25] if tj else []}
    catalog = {k: [v[0], v[1]] for k, v in SKILLS.items()}
    OUT.write_text(json.dumps({"updated": dt.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"), "sources": stats, "demand": demand, "skills": catalog, "jobs": jobs},
                              ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"saved {len(jobs)} jobs → {OUT.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
