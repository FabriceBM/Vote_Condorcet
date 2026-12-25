"""Literature search: candidate papers for the note, from OpenAlex and arXiv.

Two routes, both recorded:
    citations   every work that cites one of the seed entries of manuscript/references.bib (OpenAlex
                `cites:` filter), from the year given for that seed;
    queries     title-and-abstract searches in OpenAlex (from 2015) and in arXiv (cs.GT, econ.TH, cs.MA,
                cs.AI, physics.soc-ph), on the note's themes.
Works already in references.bib (same DOI, or the same normalised title) are marked, not dropped.

Output, in literature/reviews/<date>_search/:
    candidates.csv   one row per work: OpenAlex id or arXiv id, DOI, title, first authors, year, venue,
                     citations, the seeds and queries that found it, in_bib
    log.md           the seeds, the queries, and the number of hits of each
and, outside the repository (abstracts are the publishers' text), <out>/abstracts.jsonl for screening.

Needs api.openalex.org and export.arxiv.org. The requests carry a generic User-Agent and no e-mail address.
Responses are parsed as JSON or XML only; run it with `python3 -I`.

Run from the repository root:
    python3 -I tools/literature_search.py [--abstracts DIR]
"""
import argparse
import csv
import datetime
import json
import os
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import concept_map                                                # noqa: E402

BIB = "manuscript/references.bib"
OUT_ROOT = "literature/reviews"
UA = "literature-search/1.0 (bibliographic research script)"   # generic: no project or person
OPENALEX = "https://api.openalex.org/works"
ARXIV = "https://export.arxiv.org/api/query"

# Seeds: citation key, first publication year of the citing works to keep. The veto and consent papers
# are followed over all years; the large, general ones (clones, Condorcet methods) only from 2021.
SEEDS = [
    ("Moulin1981", 1981), ("Moulin1982", 1982), ("Mueller1978", 1978),
    ("IanovskiKondratev2021", 2020), ("IanovskiKondratev2020ext", 2020), ("KondratevIanovski2024", 2020),
    ("KondratevNesterov2020", 2019), ("BoutonLlorenteSaguerMalherbe2018", 2016),
    ("BoutonLlorenteSaguerMalherbe2017", 2016),
    ("BramsSanver2009", 2009), ("Kamwa2019PAV", 2019), ("Kamwa2023", 2023), ("KrugerSanver2021", 2021),
    ("HalpernProcacciaSuksompong2025", 2024), ("DongEtAl2026consent", 2026), ("ChooiEtAl2026", 2026),
    ("BramsKilgour2001", 2001), ("SertelYilmaz1999", 1999), ("Anbarci1993", 1993),
    ("BarberaCoelho2017", 2015), ("BarberaCoelho2022", 2020), ("LaslierNunezSanver2021", 2021),
    ("CaillouxNapolitanoSanver2022", 2022), ("Greenberg1979", 2010), ("Nakamura1979", 2015),
    ("Krick2017", 2017), ("Gersbach2024forms", 2023), ("Gersbach2025propose", 2025),
    ("GersbachValkanova2024", 2024), ("MiettinenVanberg2025", 2023), ("PiazoloVanberg2025", 2024),
    ("GlyniaThumXefteris2026", 2025), ("Schulze2011", 2021), ("HollidayPacuit2023splitcycle", 2022),
    ("HollidayPacuit2023stable", 2022), ("Tideman1987", 2021), ("Rohac2008", 2008),
    ("Resnick2014rfc7282", 2014),
]
# Leads of the DOI sweep (24 Dec. 2026), followed the same way.
LEAD_SEEDS = [("Kizilkaya & Kempe 2023, generalized veto core", "10.1145/3580507.3597798", 2023)]

OPENALEX_QUERIES = [
    "proportional veto core", "veto core voting", "voting by veto", "proportional veto principle",
    "veto rule social choice", "minority veto voting rule", "veto power committee voting",
    "majority rule with veto", "unanimity rule committee deliberation", "consent decision making sociocracy",
    "collective consent voting", "blocking minority qualified majority voting",
    "Condorcet winner veto", "Condorcet consistent compromise rule", "compromise voting rule ranked ballots",
    "fallback bargaining", "preference approval voting", "ranking and approval ballot",
    "independence of clones voting rule", "clone independent Condorcet method",
    "Schulze method", "split cycle voting", "deadlock voting quota", "Nakamura number core stability",
    "status quo bias unanimity", "consensus decision making voting procedure",
    "plurality veto", "metric distortion veto", "mutual minority criterion",
]
ARXIV_QUERIES = [
    'abs:"veto core"', 'abs:"proportional veto"', 'ti:veto AND abs:voting', 'abs:"plurality veto"',
    'abs:"collective consent"', 'abs:"independence of clones"', 'abs:"preference approval"',
    'abs:"mutual minority"', 'abs:"Condorcet" AND abs:"veto"', 'abs:"unanimity" AND abs:"veto"',
]
ARXIV_CATS = "(cat:cs.GT OR cat:econ.TH OR cat:cs.MA OR cat:cs.AI OR cat:physics.soc-ph)"


def get(url, accept="application/json", tries=4):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read().decode("utf8", "replace")
        except Exception as e:                                      # noqa: BLE001
            if k == tries - 1:
                raise RuntimeError(f"{url}: {e}") from e
            time.sleep(3 * (k + 1))


def norm_title(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\\[a-z]+|[{}]", "", s)
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def read_bib():
    return {k: {"doi": f.get("doi", "").strip().lower(), "title": norm_title(f.get("title", ""))}
            for k, f in concept_map.read_bib(BIB).items()}


def abstract_of(w):
    inv = w.get("abstract_inverted_index") or {}
    pos = sorted((p, word) for word, ps in inv.items() for p in ps)
    return " ".join(word for _, word in pos)


def oa_record(w):
    auth = [a["author"]["display_name"] for a in (w.get("authorships") or [])][:4]
    src = ((w.get("primary_location") or {}).get("source") or {}).get("display_name") or ""
    doi = (w.get("doi") or "").replace("https://doi.org/", "").lower()
    return {"id": w["id"].rsplit("/", 1)[-1], "doi": doi, "title": (w.get("title") or "").strip(),
            "authors": "; ".join(auth), "year": w.get("publication_year") or "", "venue": src,
            "cited_by": w.get("cited_by_count", 0), "type": w.get("type") or "", "abstract": abstract_of(w)}


def oa_pages(params, cap=2000):
    """All works for an OpenAlex filter or search, by cursor paging."""
    params = dict(params, **{"per-page": "200", "cursor": "*"})
    got = []
    while params["cursor"] and len(got) < cap:
        data = json.loads(get(OPENALEX + "?" + urllib.parse.urlencode(params)))
        got += [oa_record(w) for w in data.get("results", [])]
        params["cursor"] = (data.get("meta") or {}).get("next_cursor")
        time.sleep(0.2)
    return got


def oa_by_doi(doi):
    try:
        return oa_record(json.loads(get(OPENALEX + "/doi:" + urllib.parse.quote(doi))))
    except RuntimeError:
        return None


def arxiv_search(q, cap=300):
    ns = {"a": "http://www.w3.org/2005/Atom"}
    params = {"search_query": f"({q}) AND {ARXIV_CATS}", "start": 0, "max_results": cap,
              "sortBy": "submittedDate", "sortOrder": "descending"}
    root = ET.fromstring(get(ARXIV + "?" + urllib.parse.urlencode(params), accept="application/atom+xml"))
    out = []
    for e in root.findall("a:entry", ns):
        aid = e.findtext("a:id", "", ns).rsplit("/abs/", 1)[-1]
        base = re.sub(r"v\d+$", "", aid)
        auth = [a.findtext("a:name", "", ns) for a in e.findall("a:author", ns)][:4]
        out.append({"id": "arXiv:" + base, "doi": ("10.48550/arxiv." + base).lower(),
                    "title": " ".join(e.findtext("a:title", "", ns).split()), "authors": "; ".join(auth),
                    "year": e.findtext("a:published", "", ns)[:4], "venue": "arXiv", "cited_by": "",
                    "type": "preprint", "abstract": " ".join(e.findtext("a:summary", "", ns).split())})
    time.sleep(3)                                                   # arXiv asks for 3 s between calls
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--abstracts", default=None, help="directory for abstracts.jsonl (outside the repository)")
    args = ap.parse_args()
    today = datetime.date.today().isoformat()
    out_dir = os.path.join(OUT_ROOT, f"{today}_search")
    os.makedirs(out_dir, exist_ok=True)
    bib = read_bib()
    bib_dois = {v["doi"] for v in bib.values() if v["doi"]}
    bib_titles = {v["title"]: k for k, v in bib.items() if v["title"]}

    works, hits, log = {}, {}, []

    def add(recs, tag):
        for r in recs:
            key = r["doi"] or r["id"]
            if r["doi"].startswith("10.48550/arxiv."):              # one record per arXiv paper
                key = r["doi"]
            prev = works.get(key)
            if prev is None or (prev["venue"] == "arXiv" and r["venue"] != "arXiv"):
                works[key] = r
            hits.setdefault(key, set()).add(tag)

    seeds = [(k, bib[k]["doi"], y) for k, y in SEEDS if bib.get(k, {}).get("doi")]
    seeds += [(name, doi, y) for name, doi, y in LEAD_SEEDS]
    for key, doi, y0 in seeds:
        rec = oa_by_doi(doi)
        if rec is None:
            log.append(f"| seed | {key} | `{doi}` | not in OpenAlex | |")
            continue
        recs = oa_pages({"filter": f"cites:{rec['id']},from_publication_date:{y0}-01-01"})
        add(recs, "cites:" + key)
        log.append(f"| seed | {key} | `{doi}` ({rec['id']}, cited {rec['cited_by']}) | from {y0} | {len(recs)} |")
        print(f"seed {key}: {len(recs)}", file=sys.stderr)

    for q in OPENALEX_QUERIES:
        recs = oa_pages({"filter": "from_publication_date:2015-01-01", "search": q}, cap=200)
        add(recs, "openalex:" + q)
        log.append(f"| OpenAlex query | {q} | title, abstract, full text where held | from 2015, top 200 by relevance | {len(recs)} |")
        print(f"query {q}: {len(recs)}", file=sys.stderr)

    for q in ARXIV_QUERIES:
        recs = arxiv_search(q)
        add(recs, "arxiv:" + q)
        log.append(f"| arXiv query | `{q}` | {ARXIV_CATS} | newest 300 | {len(recs)} |")
        print(f"arxiv {q}: {len(recs)}", file=sys.stderr)

    rows = []
    for key, r in works.items():
        in_bib = ""
        if r["doi"] and r["doi"] in bib_dois:
            in_bib = "doi"
        elif norm_title(r["title"]) in bib_titles:
            in_bib = "title:" + bib_titles[norm_title(r["title"])]
        rows.append(dict(r, hits=" | ".join(sorted(hits[key])), n_hits=len(hits[key]), in_bib=in_bib))
    rows.sort(key=lambda r: (-r["n_hits"], str(r["year"])), reverse=False)

    fields = ["id", "doi", "title", "authors", "year", "venue", "type", "cited_by", "n_hits", "hits", "in_bib"]
    with open(os.path.join(out_dir, "candidates.csv"), "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    if args.abstracts:
        os.makedirs(args.abstracts, exist_ok=True)
        with open(os.path.join(args.abstracts, "abstracts.jsonl"), "w", encoding="utf8") as f:
            for r in rows:
                f.write(json.dumps({k: r[k] for k in ("id", "doi", "title", "year", "abstract")}) + "\n")
    with open(os.path.join(out_dir, "log.md"), "w", encoding="utf8") as f:
        f.write(f"# Literature search, {today}\n\nWritten by `tools/literature_search.py`. "
                f"{len(rows)} distinct works; {sum(1 for r in rows if r['in_bib'])} already in "
                "`references.bib`.\n\n| Route | Seed or query | Identifier or scope | Window | Hits |\n"
                "|---|---|---|---|---|\n")
        f.write("\n".join(log) + "\n")
    print(f"{len(rows)} works -> {out_dir}", file=sys.stderr)


if __name__ == "__main__":
    main()
