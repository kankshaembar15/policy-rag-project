"""15-question retrieval/abstention evaluation on the bundled public-document excerpts."""
from pathlib import Path
import json
from app import LocalRAG, Chunk, load_embedder, answer_question, DEFAULT_THRESHOLD

ROOT = Path(__file__).parent
DOCS = ROOT / "data" / "sample_docs"

# Expected keywords are deliberately conservative: the retrieved evidence must contain
# the expected fact. Five questions are explicitly outside the bundled documents.
CASES = [
    {"q": "How many days of earned annual leave do GitLab India team members receive?", "answerable": True, "keywords": ["18 days", "earned leave"]},
    {"q": "How many days of earned leave accrue each month?", "answerable": True, "keywords": ["1.5 days", "per month"]},
    {"q": "What is the maximum earned leave balance workers can accrue?", "answerable": True, "keywords": ["45 days"]},
    {"q": "How many earned leave days can workers carry over each year?", "answerable": True, "keywords": ["30 days", "carry over"]},
    {"q": "How long is maternity leave in the GitLab India excerpt?", "answerable": True, "keywords": ["26 weeks"]},
    {"q": "How many annual sick leave days are listed for India?", "answerable": True, "keywords": ["12 days", "sick leave"]},
    {"q": "What must be included in copies or substantial portions of MIT-licensed software?", "answerable": True, "keywords": ["copyright notice", "permission notice"]},
    {"q": "Does the MIT License provide a warranty?", "answerable": True, "keywords": ["without warranty"]},
    {"q": "What does GitHub's privacy statement describe?", "answerable": True, "keywords": ["personal data", "github"]},
    {"q": "Who is the Data Controller for most personal data when an employer supplies a GitHub account?", "answerable": True, "keywords": ["school or employer", "data controller"]},
    {"q": "What is the company's monthly meal allowance?", "answerable": False, "keywords": []},
    {"q": "How many paid mental health days are employees entitled to?", "answerable": False, "keywords": []},
    {"q": "What is the required cybersecurity incident reporting deadline in hours?", "answerable": False, "keywords": []},
    {"q": "What is the annual work-from-home equipment stipend?", "answerable": False, "keywords": []},
    {"q": "How many days of bereavement leave are provided?", "answerable": False, "keywords": []},
]


def main():
    chunks = []
    for path in sorted(DOCS.glob("*.txt")):
        text = path.read_text(encoding="utf-8")
        # One-page source excerpts; uploaded PDFs retain their actual page numbers.
        chunks.append(Chunk(text, path.name, 1))
    engine = LocalRAG(chunks, load_embedder())
    rows = []
    for case in CASES:
        result = answer_question(engine, case["q"], DEFAULT_THRESHOLD, False, "", "")
        declined = not result["found"]
        if case["answerable"]:
            passed = result["found"] and all(k.lower() in " ".join(s["quote"] for s in result["sources"]).lower() for k in case["keywords"])
        else:
            passed = declined
        rows.append({"question": case["q"], "expected": "answer" if case["answerable"] else "decline", "actual": "answer" if result["found"] else "decline", "pass": bool(passed)})
    answerable = [r for r, c in zip(rows, CASES) if c["answerable"]]
    unanswerable = [r for r, c in zip(rows, CASES) if not c["answerable"]]
    passed = sum(r["pass"] for r in rows)
    report = {
        "total_questions": len(rows),
        "overall_pass": f"{passed}/{len(rows)}",
        "answerable_supported": f"{sum(r['pass'] for r in answerable)}/{len(answerable)}",
        "out_of_scope_correctly_declined": f"{sum(r['pass'] for r in unanswerable)}/{len(unanswerable)}",
        "cases": rows,
    }
    print(json.dumps(report, indent=2))
    (ROOT / "evaluation_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

if __name__ == "__main__":
    main()
