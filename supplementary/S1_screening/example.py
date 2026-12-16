"""Apply the codebook to six worked examples drawn from the surveyed literature."""
import argparse
import json
import tempfile
from pathlib import Path

from collect import RECORD, digest, emit_run, now, write_csv
from screen import FIELDS, HERE, manifest_path, prepare, read_csv, review, write_manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", type=Path)
    args = parser.parse_args()
    if args.output_dir.exists():
        parser.error("Choose a new output directory.")
    args.output_dir.parent.mkdir(parents=True, exist_ok=True)
    _, examples = read_csv(HERE / "worked_examples.csv")
    annotations = {r["citation_key"]: r for r in examples}
    records = []
    for key, example in annotations.items():
        record = {k: example.get(k, "") for k in RECORD}
        record.update(source_id=key, url=example["url"])
        records.append(record)
    with tempfile.TemporaryDirectory(dir=args.output_dir.parent) as tmp:
        folder = Path(tmp) / "example"
        run = folder / "input"
        run.mkdir(parents=True)
        emit_run(run, "ILLUSTRATION", "Surveyed references (worked examples)", now(),
                 "Six worked examples selected by citation key", "Worked example",
                 len(records), records, {"worked_examples.csv": digest(HERE / "worked_examples.csv")})
        rows = list(prepare([run]))
        write_csv(folder / "blank_ledger.csv", FIELDS, rows)
        write_manifest(folder / "blank_ledger.csv", rows)
        role = "worked example"
        for r in rows:
            a = annotations[r["source_id"]]
            r.update(dedup_status="retain", dedup_by=role, ta_by=role)
            if a["decision"] == "exclude":
                r.update(title_abstract="exclude", ta_reason=a["reason"])
            else:
                r.update(title_abstract="advance", full_text="include",
                         decision_evidence=a["rationale"] + " " + a["url"], ft_by=role, topic=a["task"],
                         coded_by=role)
                for k in ("primary_code", "secondary_codes", "task", "method", "modality",
                          "supervision", "benchmark", "performance_protocol"):
                    r[k] = a[k]
        ledger = folder / "worked_ledger.csv"
        write_csv(ledger, FIELDS, rows)
        summary, included = review(ledger, manifest_path(folder / "blank_ledger.csv"))
        summary["basis"] = "Worked coding examples on six selected references"
        write_csv(folder / "illustrative_inclusions.csv", FIELDS, included)
        report = json.dumps(summary, indent=2)
        (folder / "summary.json").write_text(report + "\n", encoding="utf-8")
        folder.rename(args.output_dir)
    print(report)


if __name__ == "__main__":
    main()
