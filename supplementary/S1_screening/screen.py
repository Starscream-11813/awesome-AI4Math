"""Prepare a decision ledger, check its stage transitions, and export included records."""
import argparse
import csv
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from collect import CANDIDATE, norm, write_csv


HERE = Path(__file__).resolve().parent
FIELDS = ("record_id",) + CANDIDATE + (
    "possible_duplicates", "dedup_status", "duplicate_of", "dedup_by", "dedup_note",
    "title_abstract", "ta_by", "ta_reason", "full_text", "ft_by", "ft_reason",
    "decision_evidence", "topic", "primary_code", "secondary_codes", "task", "method",
    "modality", "supervision", "benchmark", "performance_protocol", "coded_by")
REASONS = {"E1", "E2", "E3", "E4", "I1", "I2", "I3", "I4", "I5"}


def read_csv(path):
    csv.field_size_limit(16 * 1024 * 1024)
    with path.open(newline="", encoding="utf-8-sig") as f:
        header = csv.DictReader(f)
        if not header.fieldnames or len(set(header.fieldnames)) != len(header.fieldnames):
            raise ValueError(f"{path.name}: missing or duplicated column headers.")
        rows = list(header)
        if any(None in row or None in row.values() for row in rows):
            raise ValueError(f"{path.name}: a row has a different field count from the header.")
        return header.fieldnames, rows


def manifest_path(ledger):
    return ledger.with_name(ledger.name + ".manifest.json")


def write_manifest(ledger, rows):
    """Record the identifiers of every prepared row, so that a report can detect deleted, added, or repeated rows."""
    ids = [r["record_id"] for r in rows]
    body = {"ledger": ledger.name, "count": len(ids),
            "sha256": hashlib.sha256("\n".join(ids).encode()).hexdigest(), "record_ids": ids}
    with manifest_path(ledger).open("x", encoding="utf-8") as f:
        json.dump(body, f, indent=1)
        f.write("\n")


def check_manifest(rows, manifest):
    if not manifest.exists():
        raise ValueError(f"No manifest at {manifest.name}; `prepare` writes one beside the ledger "
                         "(or pass --manifest), and completeness cannot be judged without it.")
    expected = json.loads(manifest.read_text(encoding="utf-8"))["record_ids"]
    if len(expected) != len(set(expected)):
        raise ValueError(f"{manifest.name}: repeated identifiers in the manifest.")
    found = [r["record_id"] for r in rows]
    missing = sorted(set(expected) - set(found))
    extra = sorted(set(found) - set(expected))
    if missing or extra:
        raise ValueError(f"Ledger rows differ from {manifest.name}: {len(missing)} missing "
                         f"({', '.join(missing[:3])}), {len(extra)} not prepared ({', '.join(extra[:3])}).")
    return len(expected)


def screening_counts():
    data = json.loads((HERE / "screening_counts.json").read_text(encoding="utf-8"))
    stages = data["stages"]
    for before, removed, after in (("candidates", "duplicates", "title_abstract"),
                                   ("title_abstract", "ta_excluded", "full_text"),
                                   ("full_text", "ft_excluded", "included")):
        if stages[before] - stages[removed] != stages[after]:
            raise ValueError("Inconsistent screening arithmetic.")
    axes = data["axes"]
    if sum(x["total"] for x in axes.values()) != stages["included"]:
        raise ValueError("Primary axis totals differ from the included count.")
    for axis in axes.values():
        if sum(s["n"] for s in axis["subcategories"].values()) != axis["total"]:
            raise ValueError("Subcategory counts differ from an axis total.")
    return data


def signatures(row):
    doi = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", row["doi"].casefold()).strip()
    arxiv = re.sub(r"v\d+$", "", row["arxiv"].casefold().strip())
    if doi:
        yield "doi", doi
    if arxiv:
        yield "arxiv", arxiv
    if row["source"] and row["source_id"]:
        yield "accession", (row["source"], row["source_id"])
    if row["title"] and row["year"]:
        yield "title_year", (norm(row["title"]), row["year"])


def prepare(paths):
    seen_runs, rows, groups = set(), [], defaultdict(list)
    for path in paths:
        _, logs = read_csv(path / "search_log.csv")
        headers, records = read_csv(path / "candidates.csv")
        if len(logs) != 1 or not set(CANDIDATE).issubset(headers):
            raise ValueError(f"{path}: expected one search log and a complete candidate export.")
        log = logs[0]
        if len(records) != int(log["rows_exported"]):
            raise ValueError(f"{path}: inconsistent exported row count.")
        if len(records) < int(log["hits_reported"]):
            print(f"{path}: exported {len(records)} of {log['hits_reported']} hits; "
                  "ledger counts cover exported rows only.", file=sys.stderr)
        # Include saved input fingerprints and the query log in record identity.
        run = hashlib.sha256(json.dumps(log, sort_keys=True).encode()).hexdigest()[:16]
        if run in seen_runs:
            raise ValueError(f"Identical run supplied twice: {path}")
        seen_runs.add(run)
        for number, record in enumerate(records, 1):
            if str(number) != record["source_row"] or any(record[k] != log[k] for k in ("query_id", "source", "searched_utc")):
                raise ValueError(f"{path}: candidate provenance differs from search log.")
            identifier = f"{run}-{number}"
            row = dict(record, record_id=identifier)
            for sig in signatures(row):
                groups[sig].append(identifier)
            rows.append(row)
    for row in rows:
        neighbors = {v for sig in signatures(row) for v in groups[sig]}
        neighbors.discard(row["record_id"])
        row["possible_duplicates"] = "|".join(sorted(neighbors))
    return rows


def review(ledger, manifest=None):
    headers, rows = read_csv(ledger)
    if not set(FIELDS).issubset(headers):
        raise ValueError("Ledger columns are missing.")
    ids = {r["record_id"]: r for r in rows}
    if len(ids) != len(rows) or "" in ids:
        raise ValueError("Duplicate or empty record IDs.")
    expected = check_manifest(rows, manifest or manifest_path(ledger))
    data = screening_counts()
    axis_for = {code: a for a, v in data["axes"].items() for code in v["subcategories"]}
    counts, axes, codes = Counter(candidates=len(rows)), Counter(), Counter()
    included = []
    for r in rows:
        def fail(message):
            raise ValueError(f"{r['record_id']}: {message}")

        def require(*cols):
            missing = [k for k in cols if not r[k].strip()]
            if missing:
                fail("Missing " + ", ".join(missing))

        def blank(*cols):
            populated = [k for k in cols if r[k].strip()]
            if populated:
                fail("Unexpected fields at this stage: " + ", ".join(populated))

        dedup, ta, ft = r["dedup_status"], r["title_abstract"], r["full_text"]
        stage_cols = ("title_abstract", "ta_by", "ta_reason")
        ft_cols = ("full_text", "ft_by", "ft_reason", "decision_evidence")
        code_cols = ("topic", "primary_code", "secondary_codes", "task", "method", "modality",
                     "supervision", "benchmark", "performance_protocol", "coded_by")
        if dedup not in ("", "retain", "duplicate"):
            fail("dedup_status must be empty, retain or duplicate.")
        if not dedup:
            counts["pending_dedup"] += 1
            blank("duplicate_of", "dedup_by", "dedup_note", *stage_cols, *ft_cols, *code_cols)
            continue
        require("dedup_by")
        if dedup == "duplicate":
            require("duplicate_of", "dedup_note")
            target = ids.get(r["duplicate_of"])
            if target is None or target["dedup_status"] != "retain":
                fail("duplicate_of must identify a retained row.")
            blank(*stage_cols, *ft_cols, *code_cols)
            counts["duplicates"] += 1
            continue
        blank("duplicate_of")
        counts["title_abstract"] += 1
        if not ta:
            counts["pending_title_abstract"] += 1
            blank("ta_reason", "ta_by", *ft_cols, *code_cols)
            continue
        require("ta_by")
        if ta == "exclude":
            if r["ta_reason"] not in REASONS:
                fail("Select an I1–I5 or E1–E4 exclusion reason.")
            blank(*ft_cols, *code_cols)
            counts["ta_excluded"] += 1
            continue
        if ta != "advance":
            fail("title_abstract must be empty, advance or exclude.")
        blank("ta_reason")
        counts["full_text"] += 1
        if not ft:
            counts["pending_full_text"] += 1
            blank("ft_by", "ft_reason", "decision_evidence", *code_cols)
            continue
        require("ft_by", "decision_evidence")
        if ft == "exclude":
            if r["ft_reason"] not in REASONS:
                fail("Select an I1–I5 or E1–E4 exclusion reason.")
            blank(*code_cols)
            counts["ft_excluded"] += 1
            continue
        if ft != "include":
            fail("full_text must be empty, include or exclude.")
        blank("ft_reason")
        require("topic", "primary_code", "task", "method", "modality", "supervision",
                "benchmark", "performance_protocol", "coded_by")
        secondary = [v.strip() for v in r["secondary_codes"].split("|") if v.strip()]
        primary = r["primary_code"]
        if primary not in axis_for or any(v not in axis_for for v in secondary):
            fail("Unknown primary/secondary category code.")
        if len(secondary) != len(set(secondary)) or primary in secondary:
            fail("A primary or secondary code is repeated.")
        counts["included"] += 1
        axes[axis_for[primary]] += 1
        codes[primary] += 1
        included.append(r)
    keys = list(data["stages"]) + ["pending_dedup", "pending_title_abstract", "pending_full_text"]
    # complete: every prepared row is present exactly once and carries a final decision
    return ({"basis": "new row-level decisions", "stages": {k: counts[k] for k in keys},
             "prepared_rows": expected,
             "complete": not any(counts[k] for k in keys if k.startswith("pending")),
             "primary_axes": dict(axes), "primary_codes": dict(codes)}, included)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)
    commands.add_parser("counts", help="Check the arithmetic of the screening counts and category totals.")
    p = commands.add_parser("prepare", help="Write a new blank manual decision ledger.")
    p.add_argument("output", type=Path)
    p.add_argument("runs", nargs="+", type=Path)
    p = commands.add_parser("report", help="Validate decisions and compute observed counts.")
    p.add_argument("ledger", type=Path)
    p.add_argument("--included", type=Path, help="New CSV for rows with completed inclusion decisions.")
    p.add_argument("--manifest", type=Path, help="Manifest written by prepare (default: beside the ledger).")
    args = parser.parse_args()
    if args.cmd == "counts":
        print(json.dumps(screening_counts(), indent=2, ensure_ascii=False))
    elif args.cmd == "prepare":
        rows = prepare(args.runs)
        write_csv(args.output, FIELDS, rows)
        write_manifest(args.output, rows)
    else:
        summary, included = review(args.ledger, args.manifest)
        if args.included:
            write_csv(args.included, FIELDS, included)
        print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
