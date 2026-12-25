"""Check 7 of data/checks.md: the PrefLib Debian files against Debian's official results.

For each of the eight votes it downloads, into a new temporary directory, the vote page of www.debian.org
(the published beat matrix and the stated winner) and Debian's tally sheet (every ballot, under a hashed
alias), then checks:
    a. the tally sheet, read as Debian's constitution says (§A.5: equal numbers are ties, unranked options
       rank below every ranked one and equally with one another), gives the published beat matrix;
    b. the PrefLib .soi file is the tally sheet with each tie broken by option number (lower first) and the
       unranked options dropped, ballot for ballot;
    c. the Condorcet winner of the tally sheet and of the PrefLib file, and the winner Debian states.
The logo vote (1999) has no beat matrix: its result page lists every winning pair with its counts, and the
ballots, from which only the vote strings are read (the page also names the voters; nothing of it is kept).

Downloads are untrusted: they go to a new directory, are parsed as text only, and are deleted afterwards;
their SHA-256 is printed so a result can be traced to the bytes read. The requests carry a generic
User-Agent. Needs www.debian.org, and the PrefLib files (python3 simulations/python/fetch_data.py).

With --impact it also prints what the two tables of real_ballots.py (Section 7.3) would show with Debian's
own ballots, cell by cell against the committed tables. It writes nothing.

Run from the repository root:
    python3 -I tools/check_debian_results.py            # checks a-c
    python3 -I tools/check_debian_results.py --impact   # and the tables of Section 7.3 on Debian's ballots
"""
import collections
import hashlib
import os
import re
import shutil
import sys
import tempfile
import time
import urllib.request
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "simulations", "python"))
from real_ballots import DEST, FILES, parse                       # noqa: E402

UA = "debian-results-check/1.0 (data verification script)"     # generic: no project or person
BASE = "https://www.debian.org/vote/"
VOTES = [   # PrefLib file, vote page, tally sheet (or, for the logo vote, its result page)
    (FILES[0], "2002/vote_0001", "2002/tally.txt"),
    (FILES[1], "2003/vote_0001", "2003/leader2003_tally.txt"),
    (FILES[2], "2005/vote_001", "2005/leader2005_tally.txt"),
    (FILES[3], "2006/vote_002", "2006/vote_002_tally.txt"),
    (FILES[4], "2007/vote_001", "2007/vote_001_tally.txt"),
    (FILES[5], "2010/vote_001", "2010/vote_001_tally.txt"),
    (FILES[6], "2012/vote_001", "2012/vote_001_tally.txt"),
    (FILES[7], "1999/vote_0004", "1999/result_0004"),
]
LOGO_KEYS = ["ANTS", "SWIRL", "SEAL", "OLD", "FIXED", "DG", "MODIFIED", "FURTHER"]   # Debian's names, in order


def fetch(path, tmp):
    for k in range(3):
        try:
            req = urllib.request.Request(BASE + path, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
            break
        except Exception:                                           # noqa: BLE001
            if k == 2:
                raise
            time.sleep(3 * (k + 1))
    out = os.path.join(tmp, path.replace("/", "_"))
    with open(out, "wb") as fh:
        fh.write(data)
    return data.decode("utf8", "replace"), hashlib.sha256(data).hexdigest()


class Tables(HTMLParser):
    """Every table of a page, as rows of cell texts."""
    def __init__(self):
        super().__init__()
        self.tables, self.stack, self.cell = [], [], None

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.stack.append([])
        elif tag == "tr" and self.stack:
            self.stack[-1].append([])
        elif tag in ("td", "th") and self.stack:
            self.cell = []

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.stack and self.cell is not None:
            if not self.stack[-1]:
                self.stack[-1].append([])
            self.stack[-1][-1].append("".join(self.cell).strip())
            self.cell = None
        elif tag == "table" and self.stack:
            self.tables.append(self.stack.pop())

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)


def beat_matrix(page, m):
    """The published m x m beat matrix: tally[x][y] = voters preferring option x to option y."""
    p = Tables()
    p.feed(page)
    for tab in p.tables:
        rows = []
        for r in tab:
            ints = [int(c) if re.fullmatch(r"\d+", c) else None for c in r]
            if len(r) >= m and sum(v is not None for v in ints) >= m - 1:
                rows.append([v or 0 for v in ints[-m:]])
        if len(rows) >= m:
            M = rows[-m:]
            if all(M[i][i] == 0 for i in range(m)) and sum(map(sum, M)):
                return M
    return None


def stated_winner(page):
    """The winner as the page states it: "The winner of the election is X" (2002-2006), "The winners: Option
    k X" (2007-2012), "The winner is the X" (logo)."""
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", page))
    for pat in (r"winner of the election is ([A-Z][\w\-]*(?: [A-Z][\w\-]*)*)",
                r"The winners Option \d+ \"?([A-Z][\w\-]*(?: [A-Z][\w\-]*)*)",
                r"The winner is the ([A-Z]\w*)"):
        m = re.search(pat, text)
        if m:
            return re.sub(r"( I| Debian)$", "", m.group(1))
    return "?"


def pairwise(votes, m):
    """V[x][y] under §A.5: lower number preferred, equal numbers tied, unranked below all ranked options."""
    inf = 10 ** 6
    V = [[0] * m for _ in range(m)]
    for v in votes:
        r = [inf if x is None else x for x in v]
        for x in range(m):
            for y in range(m):
                if x != y and r[x] < r[y]:
                    V[x][y] += 1
    return V


def condorcet(V, names):
    m = len(names)
    w = [x for x in range(m) if all(V[x][y] > V[y][x] for y in range(m) if y != x)]
    return names[w[0]] if w else "none"


def impact(official):
    """real_ballots.main() on Debian's ballots (ties kept) for the leader elections, PrefLib's for the logo
    vote (identical, check b), printed against outputs/tables/*.csv; nothing is written."""
    import csv
    import real_ballots as rb
    from voting import Election
    os.chdir(ROOT)

    def load(line="strict"):
        out = []
        for f in rb.FILES:
            head, names, ballots = rb.parse(os.path.join(rb.DEST, f + ".soi"))
            if f in official:
                ballots = [(1, [[x for x in range(len(names)) if v[x] == r]
                                for r in sorted({r for r in v if r is not None})]) for v in official[f]]
            U = rb.utilities(ballots, len(names))
            d = next(k for k, x in enumerate(names) if x.lower() in rb.DEFAULTS)
            acc = U > U[:, [d]] if line == "strict" else U >= U[:, [d]]
            acc[:, d] = True
            lab = rb.label(head)
            out.append((lab, Election(U, acc, sq=d, names=[rb.short(x, lab == "Logo") for x in names])))
        return out

    got = {}
    rb.load = load
    rb.write_table = lambda name, header, rows, *a, **k: got.__setitem__(name, (header, rows))
    rb.main()
    for name, (header, rows) in got.items():
        now = list(csv.reader(open(os.path.join("outputs", "tables", name + ".csv"), encoding="utf8")))
        print(f"\n  {name}: {', '.join(header)}")
        for new, old in zip(rows, now[1:]):
            new = [str(x) for x in new]
            print(f"    {' | '.join(new)}" + ("" if new == old else f"\n      now: {' | '.join(old)}"))


def main():
    tmp = tempfile.mkdtemp(prefix="debian-results-")
    official = {}
    ok, misread, flipped = True, [], []
    try:
        print("Check 7: PrefLib's Debian files against Debian's official results (www.debian.org/vote/)")
        for f, page_path, tally_path in VOTES:
            head, names, soi = parse(os.path.join(DEST, f + ".soi"))
            m = len(names)
            page, h1 = fetch(page_path, tmp)
            tally, h2 = fetch(tally_path, tmp)
            logo = tally_path.endswith("result_0004")
            if logo:
                body = re.sub(r"<[^>]+>", " ", tally)
                votes = [[None if c == "-" else int(c) for c in s]
                         for s in re.findall(r"(?m)\s([0-9\-]{%d})\s*$" % m, body)]
                pub, cur = {}, None
                for a, b, x, y in re.findall(r"([A-Z]+)[^\n]*\(\d\w\w place\)|Dominates ([A-Z]+)[^\[]*\[(\d+) - (\d+)\]",
                                             body):
                    if a:
                        cur = a
                    else:
                        pub[(LOGO_KEYS.index(cur), LOGO_KEYS.index(b))] = (int(x), int(y))
            else:
                votes = [[None if c == "-" else int(c, 36) for c in s]
                         for s in re.findall(r"(?m)^V:\s+(\S{%d})\s" % m, tally)]
                M = beat_matrix(page, m)
            V = pairwise(votes, m)
            if not logo:
                official[f] = votes
            if logo:
                a = bool(pub) and all((V[i][j], V[j][i]) == xy for (i, j), xy in pub.items())
                what = f"{len(pub)} published pairs"
            else:
                a = M is not None and V == M
                what = "published beat matrix"
            conv = collections.Counter(tuple(sorted((x for x in range(m) if v[x] is not None),
                                                    key=lambda x: (v[x], x))) for v in votes)
            pref = collections.Counter()
            for cnt, groups in soi:
                pref[tuple(g[0] for g in groups)] += cnt
            b = conv == pref
            ties = sum(1 for v in votes if len([r for r in v if r is not None]) != len({r for r in v if r is not None}))
            P = pairwise([[next((k for k, g in enumerate(groups) if x in g), None) for x in range(m)]
                          for cnt, groups in soi for _ in range(cnt)], m)
            cw_d, cw_p = condorcet(V, names), condorcet(P, names)
            said = stated_winner(page if not logo else page + tally)
            c = cw_d.split()[-1].lower() in said.lower()
            ok &= a and c and len(votes) == int(head["NUMBER VOTERS"])
            if b and ties:
                misread.append(head["TITLE"])
            if cw_d != cw_p:
                flipped.append(f"{head['TITLE']} ({cw_p} instead of {cw_d})")
            print(f"\n  {head['TITLE']}: {len(votes)} ballots on the tally sheet, {head['NUMBER VOTERS']} in PrefLib")
            print(f"    page {page_path} sha256 {h1[:16]}…  tally {tally_path} sha256 {h2[:16]}…")
            print(f"    a. tally sheet reproduces the {what:<26} {'ok' if a else 'NO'}")
            print(f"    b. PrefLib = tally with ties broken by option number   {'yes' if b else 'NO'}"
                  f" ({ties} ballots with tied ranks)")
            print(f"    c. Condorcet winner: Debian's ballots {cw_d}; PrefLib {cw_p}"
                  f"{'' if cw_d == cw_p else '  <-- differs'}; Debian states: {said}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\nDebian's tally sheets reproduce its published results and stated winners." if ok else
          "\nSome tally sheet does not reproduce Debian's published result: see above.")
    print(f"PrefLib breaks tied ranks by option number in {len(misread)} of {len(VOTES)} votes; "
          f"the Condorcet winner differs in {len(flipped)}: {'; '.join(flipped) or 'none'}.")
    if "--impact" in sys.argv:
        print("\nThe tables of Section 7.3 with Debian's ballots (a line 'now:' follows each row that differs)")
        impact(official)
    return ok


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
