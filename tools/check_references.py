"""Check every entry of manuscript/references.bib against its official record.

For each entry:
    with a DOI       the Crossref record of that DOI (https://api.crossref.org/works/<doi>), and the DOI must
                     resolve at doi.org;
    without a DOI    a Crossref bibliographic search (title, first author), then OpenAlex if Crossref finds
                     nothing close; a match proposes a DOI;
    books with lccn  the Library of Congress catalogue record (www.loc.gov/item/<lccn>/?fo=json): title,
                     year, publisher, and every person the record names must be an author of the entry; a
                     DOI of the book, if any, must resolve (the record, not Crossref, fixes the edition);
    DataCite DOIs    for DOIs Crossref does not register, such as arXiv's (10.48550/arXiv...), the DataCite
                     record (api.datacite.org): title, authors, year;
    EU law (celex)   the record of the EU Publications Office (SPARQL endpoint): English title, date, Official
                     Journal series and number; with pdftotext installed, the page cited in the entry must carry
                     the article cited;
    repository       for articles with no DOI whose journal has no online record, the record of the author's
                     institutional repository (InvenioRDM JSON, as at Caltech, or EPrints metadata, as at LSE);
    arXiv preprints  the arXiv record (export.arxiv.org);
    web documents    the page itself must contain the title (RFC, Debian constitution).
Compared fields: title, authors (surnames, in order), year, journal or book title, volume, issue, pages.

Writes literature/reference-checks/<date>_official-records.md (one line per entry, then the details of every
difference) and .csv. Needs network access to api.crossref.org, doi.org, api.openalex.org, export.arxiv.org,
www.loc.gov, publications.europa.eu, the repositories and the sites of the web documents.

Run from the repository root:
    python3 tools/check_references.py
"""
import csv
import datetime
import difflib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from concept_map import detex, read_bib, split_authors            # noqa: E402

BIB = "manuscript/references.bib"
OUT_DIR = "literature/reference-checks"
UA = "reference-check/1.0 (python-urllib)"   # a generic client name: no project, no person
WEB = {   # web documents: url, text the page must contain
    "Resnick2014rfc7282": ("https://www.rfc-editor.org/rfc/rfc7282.txt", "On Consensus and Humming in the IETF"),
    "Debian2024constitution": ("https://www.debian.org/devel/constitution", "Constitution for the Debian Project"),
}
EU_SPARQL = "https://publications.europa.eu/webapi/rdf/sparql"
REPOSITORY = {   # articles with no DOI: the record of the author's institutional repository
    "Plott1967": "https://authors.library.caltech.edu/api/records/rzmbm-kft47",
    "FelsenthalMachover2008": "https://researchonline.lse.ac.uk/id/eprint/24213/",
}


def get(url, accept="application/json", tries=5):
    """(HTTP status, body, final URL); 0 for a network error. Only 404 is final at once: other errors, such as
    a rate limit, are retried after 2, 4, 6 and 8 seconds."""
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept})
            with urllib.request.urlopen(req, timeout=40) as r:
                return r.status, r.read().decode("utf8", "replace"), r.geturl()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return 404, "", url
            if k == tries - 1:
                return e.code, "", url
        except Exception as e:                                      # noqa: BLE001
            if k == tries - 1:
                return 0, str(e), url
        time.sleep(2 * (k + 1))


def norm(s):
    s = unicodedata.normalize("NFKD", detex(s or "")).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def sim(a, b):
    return difflib.SequenceMatcher(None, norm(a), norm(b)).ratio()


def bib_surnames(e):
    return [norm(last).split()[-1] if norm(last) else "" for last, _ in
            split_authors(e.get("author") or e.get("editor", ""))]


def pages(p):
    p = (p or "").replace("--", "-").replace("–", "-")
    return [x.strip() for x in p.split("-") if x.strip()]


def crossref_fields(m):
    def year(key):
        d = m.get(key, {}).get("date-parts", [[None]])
        return d[0][0] if d and d[0] else None
    return {
        "title": (m.get("title") or [""])[0],
        "surnames": [norm(a.get("family", a.get("name", ""))).split()[-1] if norm(a.get("family", a.get("name", "")))
                     else "" for a in m.get("author", m.get("editor", []))],
        "years": {y for y in (year("issued"), year("published-print"), year("published-online"),
                              year("published")) if y},
        "venue": (m.get("container-title") or [""])[0],
        "volume": m.get("volume", ""), "issue": m.get("issue", ""), "page": m.get("page", ""),
        "doi": m.get("DOI", ""), "type": m.get("type", ""), "publisher": m.get("publisher", ""),
    }


def compare(e, r):
    """Differences between a bib entry and an official record (dict of crossref_fields form)."""
    diffs = []
    t = sim(e.get("title", ""), r["title"])
    if t < 0.93:
        diffs.append(("title", detex(e.get("title", "")), r["title"], "major" if t < 0.7 else "minor"))
    bs, rs = bib_surnames(e), [s for s in r["surnames"] if s]
    if rs and bs:
        if bs != rs[:len(bs)] or len(bs) != len(rs):
            diffs.append(("authors", ", ".join(bs), ", ".join(rs),
                          "major" if not set(bs) & set(rs) else "minor"))
    by = int(re.sub(r"\D", "", e.get("year", "0")) or 0)
    if r["years"] and by not in r["years"]:
        diffs.append(("year", str(by), "/".join(map(str, sorted(r["years"]))), "major"))
    venue = e.get("journal") or e.get("booktitle") or ""
    if venue and r["venue"] and sim(venue, r["venue"]) < 0.85:
        diffs.append(("journal", detex(venue), r["venue"], "minor"))
    for f in ("volume", "issue"):
        bf = detex(e.get(f if f == "volume" else "number", ""))
        if bf and r[f] and norm(bf) != norm(r[f]):
            diffs.append((f, bf, r[f], "major" if f == "volume" else "minor"))
    bp, rp = pages(detex(e.get("pages", ""))), pages(r["page"])
    if bp and rp and bp != rp:
        diffs.append(("pages", "-".join(bp), "-".join(rp), "major" if bp[0] != rp[0] else "minor"))
    return diffs


def check_doi(key, e):
    doi = e["doi"].strip()
    code, body, _ = get("https://api.crossref.org/works/" + urllib.parse.quote(doi))
    if code not in (200, 404):          # Crossref did not answer: say so, rather than take another record
        return f"Crossref unreachable (HTTP {code})", [], {"doi": doi}
    if code == 404:
        # not a Crossref DOI: DataCite registers arXiv's (10.48550/arXiv...), then OpenAlex
        code3, body3, _ = get("https://api.datacite.org/dois/" + urllib.parse.quote(doi))
        if code3 == 200:
            a = json.loads(body3)["data"]["attributes"]
            r = {"title": (a.get("titles") or [{}])[0].get("title", ""), "venue": "", "volume": "", "issue": "",
                 "page": "", "doi": doi, "type": a.get("types", {}).get("resourceTypeGeneral", ""),
                 "surnames": [norm(x.get("familyName") or x.get("name", "")).split()[-1]
                              for x in a.get("creators", []) if norm(x.get("familyName") or x.get("name", ""))],
                 "years": {int(a["publicationYear"])} if a.get("publicationYear") else set()}
            rcode, _, final = resolve(doi)
            d = compare(e, r)
            if rcode not in (200, 301, 302, 303, 307, 308, 403):
                d.append(("doi.org", doi, f"HTTP {rcode}", "major"))
            return status_of(d), d, {**r, "source": "DataCite (DOI)", "resolves": final}
        code2, body2, _ = get("https://api.openalex.org/works/doi:" + urllib.parse.quote(doi))
        if code2 != 200:
            return "doi not found", [], {"doi": doi}
        return openalex_result(e, json.loads(body2), "OpenAlex (DOI)")
    r = crossref_fields(json.loads(body)["message"])
    rcode, _, final = resolve(doi)
    status = "match" if not (d := compare(e, r)) else ("differs" if any(x[3] == "major" for x in d) else "minor")
    if rcode not in (200, 301, 302, 303, 307, 308, 403):
        d.append(("doi.org", doi, f"HTTP {rcode}", "major"))
        status = "differs"
    return status, d, {**r, "source": "Crossref (DOI)", "resolves": final}


def resolve(doi):
    try:
        req = urllib.request.Request("https://doi.org/" + doi, method="HEAD", headers={"User-Agent": UA})
        opener = urllib.request.build_opener(NoRedirect)
        with opener.open(req, timeout=40) as r:
            return r.status, "", r.headers.get("Location", "")
    except urllib.error.HTTPError as e:
        return e.code, "", e.headers.get("Location", "")
    except Exception:                                               # noqa: BLE001
        return 0, "", ""


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def search(key, e):
    title, surnames = detex(e.get("title", "")), bib_surnames(e)
    q = urllib.parse.quote(f"{title} {surnames[0] if surnames else ''}")
    code, body, _ = get(f"https://api.crossref.org/works?query.bibliographic={q}&rows=5")
    best = None
    if code == 200:
        for m in json.loads(body)["message"]["items"]:
            r = crossref_fields(m)
            score = sim(title, r["title"]) + (0.1 if surnames and surnames[0] in r["surnames"][:1] else 0)
            if not best or score > best[0]:
                best = (score, r)
    if best and best[0] >= 1.0:
        r = best[1]
        d = compare(e, r)
        return ("found, DOI to add" if not d else "found, differs"), d, {**r, "source": "Crossref (search)"}
    # OpenAlex
    q = urllib.parse.quote(title)
    code, body, _ = get(f"https://api.openalex.org/works?search={q}&per-page=5")
    if code == 200:
        for w in json.loads(body).get("results", []):
            if sim(title, w.get("title") or "") >= 0.9:
                return openalex_result(e, w, "OpenAlex (search)")
    return "not found", [], {}


def openalex_result(e, w, source):
    r = {"title": w.get("title") or "", "surnames": [norm(a["author"]["display_name"]).split()[-1]
                                                   for a in w.get("authorships", []) if norm(a["author"]["display_name"])],
         "years": {w.get("publication_year")} - {None},
         "venue": ((w.get("primary_location") or {}).get("source") or {}).get("display_name") or "",
         "volume": (w.get("biblio") or {}).get("volume") or "", "issue": (w.get("biblio") or {}).get("issue") or "",
         "page": "-".join(x for x in ((w.get("biblio") or {}).get("first_page"),
                                      (w.get("biblio") or {}).get("last_page")) if x),
         "doi": (w.get("doi") or "").replace("https://doi.org/", ""), "type": w.get("type", ""),
         "source": source}
    d = compare(e, r)
    status = "match" if not d else ("differs" if any(x[3] == "major" for x in d) else "minor")
    if source.endswith("(search)"):
        status = "found (OpenAlex)" + ("" if not d else ", differs")
    return status, d, r


def check_arxiv(key, e, arxiv_id):
    code, body, _ = get(f"https://export.arxiv.org/api/query?id_list={arxiv_id}", accept="application/atom+xml")
    m = re.search(r"<entry>.*?<title>(.*?)</title>", body, re.S)
    if code != 200 or not m:
        return "arXiv not found", [], {}
    names = re.findall(r"<name>(.*?)</name>", body)
    r = {"title": " ".join(m.group(1).split()), "surnames": [norm(n).split()[-1] for n in names],
         "years": set(), "venue": "", "volume": "", "issue": "", "page": "", "doi": "", "source": "arXiv"}
    d = compare(e, r)
    return ("match" if not d else "minor" if all(x[3] == "minor" for x in d) else "differs"), d, r


def check_web(key, e):
    url, text = WEB[key]
    code, body, _ = get(url, accept="text/html,text/plain")
    ok = code == 200 and norm(text) in norm(body)
    return ("match" if ok else f"page check failed (HTTP {code})"), [], {"source": url}


def check_repository(key, e):
    """Article against its record in the author's institutional repository."""
    url = REPOSITORY[key]
    api = "/api/records/" in url                                    # InvenioRDM; otherwise EPrints
    code, body, _ = get(url, accept="application/json" if api else "text/html")
    if code != 200:
        return f"repository record not found (HTTP {code})", [], {"source": url}
    if api:
        md = json.loads(body).get("metadata", {})
        j = json.loads(body).get("custom_fields", {}).get("journal:journal", {})
        names = [(c.get("person_or_org") or {}).get("name", "") for c in md.get("creators", [])]
        rec = {"title": md.get("title", ""), "date": md.get("publication_date", ""), "venue": j.get("title", ""),
               "volume": j.get("volume", ""), "issue": j.get("issue", ""), "page": j.get("pages", "")}
    else:
        meta = {}
        for content, name in re.findall(r'<meta content="([^"]*)" name="eprints\.(\w+)"', body):
            meta.setdefault(name, []).append(html.unescape(content))
        one = lambda k: meta.get(k, [""])[0]                        # noqa: E731
        names = meta.get("creators_name", [])
        rec = {"title": one("title"), "date": one("date"), "venue": one("publication"), "volume": one("volume"),
               "issue": one("number"), "page": one("pagerange")}
    r = {**rec, "surnames": [norm(n.split(",")[0]).split()[-1] for n in names if norm(n.split(",")[0])],
         "years": {int(rec["date"][:4])} if rec["date"][:4].isdigit() else set(), "doi": "",
         "source": "repository record " + url}
    d = compare(e, r)
    return status_of(d), d, r


def status_of(d):
    return "match" if not d else ("differs" if any(x[3] == "major" for x in d) else "minor")


def check_loc(key, e):
    """Book against its Library of Congress catalogue record, found by LCCN."""
    url = f"https://www.loc.gov/item/{e['lccn'].strip()}/"
    code, body, _ = get(url + "?fo=json")
    if code != 200:
        return f"LoC record not found (HTTP {code})", [], {"source": url}
    it = json.loads(body).get("item", {})
    persons = [norm(n.split(",")[0]).split()[-1] for n in it.get("contributor_names", [])
               if "," in n and norm(n.split(",")[0])]                 # corporate names carry no comma
    published = " ".join(it.get("created_published", []))
    r = {"title": it.get("title", ""), "surnames": [], "venue": "", "volume": "", "issue": "", "page": "",
         "years": {int(y) for y in re.findall(r"\d{4}", it.get("date", ""))[:1]}, "doi": "",
         "source": "Library of Congress " + url}
    d = compare(e, r)
    bs = bib_surnames(e)
    if not persons or not bs or persons[0] != bs[0]:
        d.append(("authors", ", ".join(bs), ", ".join(persons), "major"))
    elif set(persons) - set(bs):
        d.append(("authors", ", ".join(bs), ", ".join(persons), "minor"))
    words = [w for w in norm(e.get("publisher", "")).split() if len(w) >= 5]
    if words and not set(words) & set(norm(published).split()):
        d.append(("publisher", detex(e["publisher"]), published, "minor"))
    if e.get("doi"):                    # the record fixes the edition; the DOI must still resolve
        rcode, _, _ = resolve(e["doi"].strip())
        if rcode not in (200, 301, 302, 303, 307, 308, 403):
            d.append(("doi.org", e["doi"], f"HTTP {rcode}", "major"))
        r["doi"] = e["doi"].strip()
    return status_of(d), d, r


def check_eu(key, e):
    """EU legal act against the record of the EU Publications Office, found by CELEX number."""
    celex = e["celex"].strip()
    query = f"""PREFIX cdm: <http://publications.europa.eu/ontology/cdm#>
SELECT ?title ?date ?ojnum ?ojcoll ?pdf WHERE {{
  ?w cdm:resource_legal_id_celex "{celex}"^^<http://www.w3.org/2001/XMLSchema#string> ;
     cdm:work_date_document ?date ; cdm:resource_legal_published_in_official-journal ?oj .
  ?oj cdm:official-journal_number ?ojnum ; cdm:official-journal_part_of_collection_document ?ojcoll .
  ?x cdm:expression_belongs_to_work ?w ; cdm:expression_title ?title ;
     cdm:expression_uses_language <http://publications.europa.eu/resource/authority/language/ENG> .
  OPTIONAL {{ ?pdf cdm:manifestation_manifests_expression ?x ; cdm:manifestation_type ?t .
             FILTER(STR(?t) = "pdfa1a") }}
}} LIMIT 1"""
    url = EU_SPARQL + "?" + urllib.parse.urlencode({"query": query, "format": "application/sparql-results+json"})
    code, body, _ = get(url, accept="application/sparql-results+json")
    rows = json.loads(body)["results"]["bindings"] if code == 200 else []
    if not rows:
        return f"EU record not found (HTTP {code})", [], {"source": "EU Publications Office"}
    v = {k: x["value"] for k, x in rows[0].items()}
    y, m, dd = (int(x) for x in v["date"][:10].split("-"))
    series = v["ojcoll"].rsplit("-", 1)[-1]                          # .../document-collection/OJ-C -> C
    oj = f"{series} {v['ojnum']}, {dd}.{m}.{y}"
    r = {"title": v["title"], "source": f"EU Publications Office, CELEX {celex}", "doi": "", "oj": oj}
    d = []
    if norm(v["title"]) not in norm(e.get("title", "")):
        d.append(("title", detex(e.get("title", "")), v["title"], "major"))
    if oj not in detex(e.get("howpublished", "")):
        d.append(("Official Journal", detex(e.get("howpublished", "")), oj, "major"))
    if str(y) != e.get("year"):
        d.append(("year", e.get("year", ""), str(y), "major"))
    page = re.search(r"p\.\s*~?(\d+)", e.get("howpublished", ""))
    article = re.search(r"Article (\d+)", detex(e.get("title", "")))
    if page and article:
        found = oj_page_has(v.get("pdf"), f"{series} {v['ojnum']}/{page.group(1)}", f"Article {article.group(1)}")
        if found is not True:
            d.append(("page", page.group(1), found or f"Article {article.group(1)} not on that page",
                      "minor" if found and found.startswith("not checked") else "major"))
    return status_of(d), d, r


def oj_page_has(manifestation, label, heading):
    """True if the page of the Official Journal labelled `label` carries the heading; otherwise why not."""
    if not manifestation:
        return "no PDF in the record"
    if not shutil.which("pdftotext"):
        return "not checked: pdftotext not installed"
    with tempfile.TemporaryDirectory() as tmp:
        pdf = os.path.join(tmp, "oj.pdf")
        url = re.sub(r"^http://", "https://", manifestation) + "/DOC_1"   # the record gives http://; a proxy
        req = urllib.request.Request(url, headers={"User-Agent": UA})       # may carry HTTPS only
        try:
            with urllib.request.urlopen(req, timeout=120) as resp, open(pdf, "wb") as fh:
                fh.write(resp.read())
        except Exception as err:                                    # noqa: BLE001
            return f"not checked: PDF not downloaded ({err})"
        text = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True).stdout
    pages = [p for p in text.split("\f") if re.search(rf"(^|\s){re.escape(label)}(\s|$)", p)]
    return bool(pages) and any(re.search(rf"^\s*{re.escape(heading)}\s*$", p, re.M) for p in pages)


def main():
    bib = read_bib(BIB)
    today = datetime.date.today().isoformat()
    rows, details = [], []
    for k, e in bib.items():
        arxiv = re.search(r"arXiv:(\d{4}\.\d{4,5})", e.get("note", "") + " " + e.get("url", ""))
        if k in WEB:
            status, d, r = check_web(k, e)
        elif k in REPOSITORY:
            status, d, r = check_repository(k, e)
        elif e.get("celex"):
            status, d, r = check_eu(k, e)
        elif e.get("lccn"):                # a book: the Library of Congress record fixes the edition
            status, d, r = check_loc(k, e)
        elif e.get("doi"):
            status, d, r = check_doi(k, e)
        elif arxiv:
            status, d, r = check_arxiv(k, e, arxiv.group(1))
        else:
            status, d, r = search(k, e)
        rows.append([k, status, r.get("source", ""), r.get("doi", "") if not e.get("doi") else e["doi"],
                     "; ".join(f"{f}: bib '{a}' vs record '{b}' ({sev})" for f, a, b, sev in d)])
        if d or status not in ("match",):
            details.append((k, status, r, d))
        print(f"  {k:<32} {status}")
        time.sleep(0.3)
    os.makedirs(OUT_DIR, exist_ok=True)
    base = os.path.join(OUT_DIR, f"{today}_official-records")
    with open(base + ".csv", "w", newline="", encoding="utf8") as fh:
        w = csv.writer(fh)
        w.writerow(["key", "status", "source", "doi", "differences"])
        w.writerows(rows)
    counts = {}
    for r in rows:
        counts[r[1]] = counts.get(r[1], 0) + 1
    with open(base + ".md", "w", encoding="utf8") as fh:
        fh.write(f"# Bibliography against official records, {today}\n\n")
        fh.write("Written by `tools/check_references.py`: every entry of `manuscript/references.bib` compared with "
                 "its Crossref record (by DOI, or found by search), OpenAlex, the Library of Congress catalogue (books "
                 "with an LCCN), the EU Publications Office (EU law), an institutional repository, arXiv, or the page "
                 "of a web document. "
                 "Fields: title, authors, year, journal, volume, issue, pages.\n\n")
        fh.write("| Status | Entries |\n|---|---|\n")
        for s, n in sorted(counts.items(), key=lambda x: -x[1]):
            fh.write(f"| {s} | {n} |\n")
        fh.write("\n## Entries to look at\n\n")
        for k, status, r, d in details:
            fh.write(f"### {k}: {status}\n\n")
            if r.get("source"):
                fh.write(f"Source: {r['source']}" + (f"; DOI {r['doi']}" if r.get("doi") else "") + "\n\n")
            for f, a, b, sev in d:
                fh.write(f"- **{f}** ({sev}): bib `{a}`; record `{b}`\n")
            fh.write("\n")
    print(f"  {base}.md and .csv: " + ", ".join(f"{n} {s}" for s, n in counts.items()))


if __name__ == "__main__":
    main()
