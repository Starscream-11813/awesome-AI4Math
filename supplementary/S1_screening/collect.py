"""Collect candidate records under the search protocol of Section 1.5.2 of the article. Python 3.9+."""
import argparse
import csv
import hashlib
import io
import json
import re
import shutil
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET


TASKS = ("math word problem", "geometry solving", "theorem proving",
         "autoformalization", "mathematical discovery")
ARMS = {"M": ("large language model", "chain-of-thought", "reinforcement learning",
              "multi-agent", "neuro-symbolic"),
        "A": ("Lean", "proof assistant", "benchmark", "process reward model")}
SOURCES = {"S": "Scopus", "W": "Web of Science Core Collection", "I": "IEEE Xplore",
           "X": "arXiv", "C": "ACL Anthology"}
CATEGORIES = ("cs.CL", "cs.AI", "cs.LG", "cs.SC")
RECORD = ("source_id", "title", "authors", "year", "venue", "publication_date",
          "doi", "arxiv", "url", "abstract")
CANDIDATE = ("query_id", "source", "searched_utc", "source_row") + RECORD
RUN = ("query_id", "source", "searched_utc", "query", "scope_or_snapshot",
       "hits_reported", "rows_exported", "raw_files_sha256")


def queries():
    for sid, source in SOURCES.items():
        for number, task in enumerate(TASKS, 1):
            for arm, terms in ARMS.items():
                joined = " OR ".join(f'"{term}"' for term in terms)
                if sid == "S":
                    query = f'TITLE-ABS-KEY("{task}") AND TITLE-ABS-KEY({joined})'
                elif sid == "W":
                    query = f'TS=("{task}") AND TS=({joined})'
                elif sid == "I":
                    query = f'("{task}") AND ({joined})'
                elif sid == "X":
                    def fields(term):
                        return f'(ti:"{term}" OR abs:"{term}")'
                    categories = " OR ".join("cat:" + c for c in CATEGORIES)
                    query = (f'({categories}) AND {fields(task)} AND ('
                             + " OR ".join(fields(t) for t in terms)
                             + ') AND submittedDate:[199101010000 TO 202605312359]')
                else:
                    query = f'TITLE OR ABSTRACT contains "{task}" AND any of ({joined})'
                qid = f"{sid}{number}{arm}"
                yield qid, source, query, task, terms


def write_csv(path, columns, rows):
    with path.open("x", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def digest(path):
    sha = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            sha.update(block)
    return sha.hexdigest()


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def val(node, path):
    child = node.find(path)
    return " ".join("".join(child.itertext()).split()) if child is not None else ""


def norm(text):
    return " " + " ".join(re.findall(r"\w+", text.casefold().replace("_", " "))) + " "


def emit_run(folder, qid, source, stamp, query, scope, reported, records, fingerprints):
    rows = [dict(query_id=qid, source=source, searched_utc=stamp, source_row=i, **record)
            for i, record in enumerate(records, 1)]
    if any(not r["title"].strip() for r in rows):
        raise ValueError("Missing title. Correct the format mapping or preserve the row with an explicit unavailable-title note.")
    write_csv(folder / "candidates.csv", CANDIDATE, rows)
    write_csv(folder / "search_log.csv", RUN, [
        dict(query_id=qid, source=source, searched_utc=stamp, query=query,
             scope_or_snapshot=scope, hits_reported=reported, rows_exported=len(rows),
             raw_files_sha256=json.dumps(fingerprints, ensure_ascii=False))])


def acl_records(xml_path, task, terms):
    paths = sorted(xml_path.glob("*.xml")) if xml_path.is_dir() else [xml_path]
    if not paths:
        raise ValueError("Supply a collection XML file or an ACL data/xml directory.")
    fingerprints = {}
    rows = []
    for path in paths:
        tree = ET.parse(path).getroot()
        if tree.tag != "collection":
            raise ValueError(f"Expected collection XML in {path}")
        collection = tree.attrib["id"]
        fingerprints[path.name] = digest(path)
        for volume in tree.findall("volume"):
            vid = volume.attrib["id"]
            year = volume.findtext("meta/year", "")
            for paper in volume.findall("paper"):
                title, abstract = val(paper, "title"), val(paper, "abstract")
                fields = (norm(title), norm(abstract))
                if not any(norm(task) in f for f in fields):
                    continue
                if not any(norm(term) in f for term in terms for f in fields):
                    continue
                number = paper.attrib["id"]
                if "." in collection:
                    pid = f"{collection}-{vid}.{number}"
                else:
                    workshop = (collection.startswith("W") or collection == "C69"
                                or (collection == "D19" and 50 <= int(vid) <= 66))
                    width = 2 if workshop else 1
                    pid = f"{collection}-{vid.zfill(width)}{number.zfill(4 - width)}"
                people = [" ".join(filter(None, (val(a, "first"), val(a, "last"))))
                          for a in paper.findall("author")]
                rows.append(dict(source_id=pid, title=title, abstract=abstract, year=year,
                                 venue=val(volume, "meta/booktitle"),
                                 publication_date=" ".join(filter(None, (val(volume, "meta/month"), year))),
                                 authors="; ".join(people), doi=val(paper, "doi"), arxiv="",
                                 url=f"https://aclanthology.org/{pid}/"))
    return rows, fingerprints


def arxiv_records(folder, query):
    ns = "{http://www.w3.org/2005/Atom}"
    total_tag = "{http://a9.com/-/spec/opensearch/1.1/}totalResults"
    rows, seen, fingerprints = [], set(), {}
    total = None
    while total is None or len(rows) < total:
        args = dict(search_query=query, start=len(rows), max_results=100,
                    sortBy="submittedDate", sortOrder="ascending")
        url = "https://export.arxiv.org/api/query?" + urlencode(args)
        with urlopen(Request(url, headers={"User-Agent": "AI4Math-survey-search/1.0"}), timeout=90) as resp:
            page = resp.read()
        file = folder / f"arxiv-{len(rows):07d}.xml"
        file.write_bytes(page)
        fingerprints[file.name] = digest(file)
        tree = ET.fromstring(page)
        page_total = tree.findtext(total_tag)
        if page_total is None or (total is not None and int(page_total) != total):
            raise ValueError("API error or changing result set. Restart, or split the date window and record the new queries.")
        total = int(page_total)
        entries = tree.findall(ns + "entry")
        if total and not entries:
            raise ValueError("Pagination ended early. No complete run was written.")
        for entry in entries:
            link = entry.findtext(ns + "id", "")
            if "/abs/" not in link or link in seen:
                raise ValueError("Unrecognized entry or repeated arXiv result page.")
            seen.add(link)
            pid = link.split("/abs/", 1)[1]
            rows.append(dict(source_id=pid, title=val(entry, ns + "title"),
                             authors="; ".join(val(a, ns + "name") for a in entry.findall(ns + "author")),
                             year=val(entry, ns + "published")[:4],
                             publication_date=val(entry, ns + "published")[:10], venue="arXiv",
                             doi=val(entry, "{http://arxiv.org/schemas/atom}doi"),
                             arxiv=pid, url=link, abstract=val(entry, ns + "summary")))
        if len(rows) < total:
            time.sleep(3.1)
    if len(rows) != total:
        raise ValueError("Retrieved row count differs from arXiv's reported total.")
    return rows, fingerprints


def ris_records(text):
    rows, current, field = [], {}, None
    for line in text.splitlines():
        m = re.match(r"^([A-Z0-9]{2})  -\s?(.*)", line)
        if m:
            field, value = m.groups()
            if field == "TY" and current:
                raise ValueError("RIS record missing ER delimiter.")
            if field == "ER":
                def get(*tags):
                    return next(("; ".join(current[t]) for t in tags if t in current), "")
                rows.append(dict(source_id=get("AN", "ID"), title=get("TI", "T1", "CT"),
                                 authors=get("AU", "A1"), year=get("PY", "Y1", "DA")[:4],
                                 venue=get("T2", "JO", "JF"), publication_date=get("DA", "Y1", "PY"),
                                 doi=get("DO"), arxiv="", url=get("UR"), abstract=get("AB", "N2")))
                current, field = {}, None
            else:
                current.setdefault(field, []).append(value.strip())
        elif line.strip() and field:
            current[field][-1] += " " + line.strip()
    if current:
        raise ValueError("Incomplete final RIS record.")
    if not rows and text.strip():
        raise ValueError("No RIS records recognized.")
    return rows


def import_records(path):
    raw = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() == ".ris":
        return ris_records(raw)
    reader = csv.DictReader(io.StringIO(raw))
    if "title" not in (reader.fieldnames or []):
        raise ValueError("Use UTF-8 RIS or mapped CSV with a lowercase title column. See README.")
    return [{k: (row.get(k) or "").strip() for k in RECORD} for row in reader]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("queries", help="Print the query for each source, task block, and arm as CSV.")
    acl = sub.add_parser("acl", help="Search a local ACL Anthology XML snapshot.")
    acl.add_argument("query_id")
    acl.add_argument("xml", type=Path)
    acl.add_argument("snapshot", help="Commit SHA and collection coverage of the input.")
    arc = sub.add_parser("arxiv", help="Fetch a complete arXiv Atom result set.")
    arc.add_argument("query_id")
    arc.add_argument("--query", help="Exact override, e.g. a documented narrower submission-date window.")
    imp = sub.add_parser("import", help="Import an archived external search or manual expansion.")
    imp.add_argument("query_id")
    imp.add_argument("export", type=Path)
    imp.add_argument("--searched-utc", required=True, help="Actual ISO timestamp with timezone.")
    imp.add_argument("--scope", required=True, help="Collection, fields, UI filters, export batches or citation seed.")
    imp.add_argument("--source", help="Required for custom queries and expansion routes.")
    imp.add_argument("--query", help="Exact query as run, or seed/direction for manual additions.")
    imp.add_argument("--hits", type=int, required=True, help="Result count for this query or expansion.")
    for p in (acl, arc, imp):
        p.add_argument("output_dir", type=Path, help="New directory for this query run.")
    args = parser.parse_args()
    schedule = {q[0]: q[1:] for q in queries()}
    if args.cmd == "queries":
        import sys
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(("query_id", "source", "query"))
        writer.writerows((qid, source, q) for qid, (source, q, _, _) in schedule.items())
        return
    if args.output_dir.exists():
        parser.error("Choose a new output directory to preserve previous runs.")
    s, q, task, terms = schedule.get(args.query_id, (None, None, None, None))
    stamp = now()
    if args.cmd == "import":
        s, q = args.source or s, args.query or q
        if not s or not q:
            parser.error("Provide --source and --query for a query outside the schedule.")
        stamp = datetime.fromisoformat(args.searched_utc.replace("Z", "+00:00"))
        if stamp.tzinfo is None:
            parser.error("Use a timezone-aware --searched-utc.")
        stamp = stamp.astimezone(timezone.utc).isoformat(timespec="seconds")
    if args.cmd == "acl" and s != "ACL Anthology" or args.cmd == "arxiv" and s != "arXiv":
        parser.error("Choose the corresponding source-specific query ID from queries.")
    if args.cmd == "arxiv" and args.query:
        q = args.query
    args.output_dir.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output_dir.parent) as tmp:
        folder = Path(tmp) / "run"
        folder.mkdir()
        if args.cmd == "acl":
            records, prints = acl_records(args.xml, task, terms)
            scope, hits = args.snapshot, len(records)
        elif args.cmd == "arxiv":
            records, prints = arxiv_records(folder, q)
            scope, hits = "arXiv Atom API; category and initial submission date in query", len(records)
        else:
            records = import_records(args.export)
            scope, hits = args.scope, args.hits
            if hits < len(records):
                parser.error("Exported rows exceed the declared result count.")
            raw_dir = folder / "raw"
            raw_dir.mkdir()
            copy = raw_dir / args.export.name
            shutil.copyfile(args.export, copy)
            prints = {"raw/" + copy.name: digest(copy)}
        emit_run(folder, args.query_id, s, stamp, q, scope, hits, records, prints)
        folder.rename(args.output_dir)


if __name__ == "__main__":
    main()
