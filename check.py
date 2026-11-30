"""Compare retrieval evidence across two saved runs against labeled cases."""
import argparse
import json
import sys
from pathlib import Path
from statistics import mean


def records(path, fields):
    items = {}
    for n, line in enumerate(path.read_text(encoding="utf8").splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        if not isinstance(row, dict) or not isinstance(row.get("id"), str) or not row["id"].strip():
            raise ValueError(f"{path}:{n}: expected a case id")
        key = row["id"]
        if key in items:
            raise ValueError(f"{path}:{n}: duplicate id {key}")
        for field, typ in fields.items():
            value = row.get(field)
            if not isinstance(value, typ) or (typ is str and not value.strip()):
                raise ValueError(f"{key}: invalid {field}")
            if typ is list and (not all(isinstance(s, str) and s.strip() for s in value) or len(set(value)) != len(value)):
                raise ValueError(f"{key}: {field} must contain unique source IDs")
        items[key] = row
    if not items:
        raise ValueError(f"{path}: empty dataset")
    return items


def assess(case, run, k):
    expected = set(case["sources"])
    hits = run["retrieved"][:k]
    citations = set(run["cited"])
    if not expected:
        passed = run["abstain"] and not citations
        return {"pass": passed, "recall": None, "reason": "ok" if passed else "expected_abstention"}
    recall = len(expected.intersection(hits)) / len(expected)
    if run["abstain"]:
        reason = "unexpected_abstention"
    elif not citations:
        reason = "missing_citation"
    elif not citations.issubset(expected.intersection(hits)):
        reason = "unsupported_citation"
    elif recall < 1:
        reason = "incomplete_retrieval"
    else:
        reason = "ok"
    return {"pass": reason == "ok", "recall": recall, "reason": reason}


def compare(path, baseline, candidate, k):
    if k < 1:
        raise ValueError("k must be positive")
    cases = records(path, {"slice": str, "sources": list})
    schema = {"retrieved": list, "cited": list, "abstain": bool}
    before, after = records(baseline, schema), records(candidate, schema)
    if set(cases) != set(before) or set(cases) != set(after):
        raise ValueError("All files must contain exactly the same case IDs")
    details = []
    for key, case in cases.items():
        details.append({"id": key, "slice": case["slice"], "baseline": assess(case, before[key], k),
                        "candidate": assess(case, after[key], k)})
    regressions = [r["id"] for r in details if r["baseline"]["pass"] and not r["candidate"]["pass"]]
    metrics = {}
    for label in sorted({r["slice"] for r in details}):
        subset = [r for r in details if r["slice"] == label]
        recalls = [r["candidate"]["recall"] for r in subset if r["candidate"]["recall"] is not None]
        metrics[label] = {"cases": len(subset), "baseline_passes": sum(r["baseline"]["pass"] for r in subset),
                          "candidate_passes": sum(r["candidate"]["pass"] for r in subset),
                          "candidate_mean_recall": mean(recalls) if recalls else None}
    return {"k": k, "regressions": regressions, "by_slice": metrics, "cases": details}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("labels", "baseline", "candidate"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--k", type=int, default=3)
    args = parser.parse_args()
    try:
        report = compare(args.labels, args.baseline, args.candidate, args.k)
    except (ValueError, OSError) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(report, indent=2))
    return int(bool(report["regressions"]))


if __name__ == "__main__":
    sys.exit(main())
