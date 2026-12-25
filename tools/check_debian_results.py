"""Check the PrefLib Debian files against Debian's own records (data/checks.md, check 7).

For each of the eight votes of PrefLib dataset 00002, this script downloads from www.debian.org:
    the vote page        the published outcome and, for the leader elections, the beat matrix
                         (tally[row x][col y]: the voters who rank x above y);
    the tally sheet      every ballot as cast: a vote block such as "-21--" gives, option by option, the rank
                         the voter gave it ("-": unranked); equal digits are options ranked equally;
    the results graph    the winner (the "powderblue" node), where the page does not name it in its text.
The logo vote of 1999 has a single results page, with the pairwise counts and the ballots.

It then reads the ballots as the constitution counts them (Appendix A.5: unranked options are ranked
equally with one another, below every ranked option; voters may rank options equally) and checks:
    1. the pairwise counts of the ballots equal the counts Debian published;
    2. their Condorcet winner is the winner Debian published;
    3. how PrefLib's file was made from them: the same ballots, with the ties between ranked options broken
       in favour of the option listed first;
    4. the Condorcet winner of PrefLib's file, and where it differs, the pairwise count that changed.
The candidate names are compared too.

The downloads are untrusted data: they go into a new, empty temporary directory, deleted at the end, and are
only parsed, never executed. The pages also list who voted (names, and in 1999 e-mail addresses): the script
reads only the vote blocks and prints nothing about any voter. Run it with python3 -I, after fetch_data.py:
    python3 -I tools/check_debian_results.py           # summary table in Markdown, for data/checks.md

Needs www.debian.org. Debian's web pages are under the Open Publication License (material before 2012) or
the MIT (Expat) License or the GNU GPL v2 or later (since 25 Jan. 2012), www.debian.org/license.
"""
import collections
import difflib
import html
import os
import re
import shutil
import sys
import tempfile
import unicodedata
import urllib.request
from html.parser import HTMLParser

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "simulations", "python"))
from fetch_data import DEST, check as check_preflib       # noqa: E402

SITE = "https://www.debian.org/vote/"
UA = "data-check/1.0 (python-urllib)"                      # a generic client name: no project, no person
# PrefLib file, vote page, tally sheet, results graph (paths under SITE). The 1999 logo vote has one page.
VOTES = [
    ("DPL 2002", "00002-00000001", "2002/vote_0001", "2002/tally.txt", "2002/vote_0001_results.dot"),
    ("DPL 2003", "00002-00000002", "2003/vote_0001", "2003/leader2003_tally.txt", "2003/vote_0001_results.dot"),
    ("DPL 2005", "00002-00000003", "2005/vote_001", "2005/leader2005_tally.txt", "2005/vote_001_results.dot"),
    ("DPL 2006", "00002-00000004", "2006/vote_002", "2006/vote_002_tally.txt", "2006/vote_002_results.dot"),
    ("DPL 2007", "00002-00000005", "2007/vote_001", "2007/vote_001_tally.txt", "2007/vote_001_results.dot"),
    ("DPL 2010", "00002-00000006", "2010/vote_001", "2010/vote_001_tally.txt", "2010/vote_001_results.dot"),
    ("DPL 2012", "00002-00000007", "2012/vote_001", "2012/vote_001_tally.txt", "2012/vote_001_results.dot"),
    ("Logo", "00002-00000008", "1999/vote_0004", "1999/result_0004", None),
]


def download(path, work):
    out = os.path.join(work, path.replace("/", "_"))
    req = urllib.request.Request(SITE + path, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r, open(out, "wb") as fh:
        fh.write(r.read())
    return open(out, encoding="utf8", errors="replace").read()


def key(name):
    """Name for comparison: no accents, case or punctuation (PrefLib writes "Raphal" for "Raphaël")."""
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]", "", s)


def same_name(a, b):
    """Same name, but for a dropped or changed letter ("Raphal", "DV" for "DG")."""
    a, b = key(a), key(b)
    return a == b or difflib.SequenceMatcher(None, a, b).ratio() >= 0.9 or (len(a) == len(b) == 2 and a[0] == b[0])


class Tables(HTMLParser):
    """The cells of every table of a page."""
    def __init__(self):
        super().__init__()
        self.tables, self.row, self.cell = [], None, None

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.tables.append([])
        elif tag == "tr" and self.tables:
            self.row = []
            self.tables[-1].append(self.row)
        elif tag in ("td", "th") and self.row is not None:
            self.cell = []
            self.row.append(self.cell)

    def handle_endtag(self, tag):
        if tag in ("td", "th"):
            self.cell = None

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)


def published_matrix(page, m):
    """The beat matrix of a vote page: the table with m rows whose last m cells are numbers, one blank."""
    p = Tables()
    p.feed(page)
    for table in p.tables:
        rows = []
        for r in table:
            tail = ["".join(c).replace("\xa0", " ").strip() for c in r][-m:]
            if len(tail) == m and all(re.fullmatch(r"\d*", x) for x in tail) and sum(x == "" for x in tail) == 1:
                rows.append([int(x) if x else 0 for x in tail])
        if len(rows) == m:
            return rows
    return None


def published_winner(page, dot):
    """Winner named in the page's text, else the winner node of the results graph."""
    text = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", page)).split())
    m = re.search(r"The winner of the election is ([^.<]+?)(?:\.| I would)", text)
    if m:
        return m.group(1).strip()
    if dot:
        m = re.search(r'"([^"\\]+)(?:\\n[\d.]+)?"\s*\[[^\]]*color="powderblue"', dot)
        if m:
            return m.group(1).strip()
    return None


def read_tally(text):
    """Option names and vote blocks of a leader-election tally sheet."""
    names, blocks = [], []
    for line in text.splitlines():
        m = re.match(r"\s*V:\s*(\S+)\s+\S+", line)
        if m:
            blocks.append(m.group(1))
            continue
        m = re.search(r"Option\s+(\d+)-*>?:\s*(.+?)\s*$", line)
        if m:
            names.append(m.group(2))
    return names, blocks


def read_logo(page):
    """Option names, vote blocks, published pairwise counts and winner of the 1999 logo vote."""
    text = html.unescape(re.sub(r"<[^>]+>", "", page))
    head, _, ack = text.partition("Final Vote Ack")
    cols = {}
    for line in ack.splitlines():
        m = re.match(r"\s*(\S.*?)\s-+\+(\|*)\s*$", line)
        if m:
            cols[m.group(1)] = len(m.group(2))
    m = len(cols)
    names = [n for n, bars in sorted(cols.items(), key=lambda kv: -kv[1])]   # column k has m - k bars
    blocks = [ln.split()[-1] for ln in ack.splitlines()
              if ln.split() and re.fullmatch(r"[0-9-]{%d}" % m, ln.split()[-1])]
    pub, cur = [[None] * m for _ in range(m)], None
    for line in head.splitlines():
        s = line.strip()
        if re.match(r".+ \(\d+\w+ place\)$", s):
            cur = names.index(s.rsplit(" (", 1)[0])
            continue
        d = re.match(r"Dominates (.+?) \[(\d+) - (\d+)\]", s)
        if d and cur is not None:
            j = names.index(d.group(1))
            pub[cur][j], pub[j][cur] = int(d.group(2)), int(d.group(3))
    for i in range(m):
        pub[i][i] = 0
    w = re.search(r'"(.+?)" wins by dominating all others', head)
    return names, blocks, pub, (w.group(1) if w else None)


def ranks(block):
    """{option (0-based): rank}; unranked options are absent. Ranks are digits, or letters past 9."""
    return {i: int(ch, 36) for i, ch in enumerate(block) if ch != "-"}


def matrix_of_blocks(blocks, m):
    """Pairwise counts as in Appendix A.5: ranked above unranked, equal ranks count for neither."""
    P = [[0] * m for _ in range(m)]
    for b in blocks:
        r = ranks(b)
        for a in r:
            for c in range(m):
                if c != a and (c not in r or r[a] < r[c]):
                    P[a][c] += 1
    return P


def read_soi(path):
    names, ballots = {}, []
    for line in open(path, encoding="utf8"):
        line = line.strip()
        if line.startswith("# ALTERNATIVE NAME"):
            k, v = line[len("# ALTERNATIVE NAME "):].split(":", 1)
            names[int(k)] = v.strip()
        elif line and not line.startswith("#"):
            count, order = line.split(":")
            ballots.append((int(count), tuple(int(x) - 1 for x in order.split(","))))
    return [names[k] for k in sorted(names)], ballots


def matrix_of_orders(ballots, m):
    P = [[0] * m for _ in range(m)]
    for count, order in ballots:
        pos = {x: i for i, x in enumerate(order)}
        for a in pos:
            for c in range(m):
                if c != a and (c not in pos or pos[a] < pos[c]):
                    P[a][c] += count
    return P


def condorcet(P):
    m = len(P)
    return next((a for a in range(m) if all(P[a][c] > P[c][a] for c in range(m) if c != a)), None)


def main():
    if not check_preflib(verbose=False):
        sys.exit("The PrefLib files are missing or do not match their pinned SHA-256: run fetch_data.py first.")
    work = tempfile.mkdtemp(prefix="debian-")                  # a new, empty directory for the downloads
    rows, notes, ok = [], [], True
    try:
        for lab, soi, page_path, tally_path, dot_path in VOTES:
            names, ballots = read_soi(os.path.join(DEST, soi + ".soi"))
            m = len(names)
            page = download(page_path, work)
            if lab == "Logo":
                dnames, blocks, pub, win = read_logo(download(tally_path, work))
                win = win or published_winner(page, None)
            else:
                dnames, blocks = read_tally(download(tally_path, work))
                pub = published_matrix(page, m)
                win = published_winner(page, download(dot_path, work) if dot_path else None)
            n = len(blocks)
            P = matrix_of_blocks(blocks, m)
            tied = sum(len(set(ranks(b).values())) < len(ranks(b)) for b in blocks)
            d = next(k for k, x in enumerate(names) if key(x) in ("noneoftheabove", "furtherdiscussion"))
            with_default = sum(any(r == ranks(b).get(d) for o, r in ranks(b).items() if o != d) for b in blocks)
            broken = collections.Counter(tuple(sorted(ranks(b), key=lambda o: (ranks(b)[o], o))) for b in blocks)
            pref = collections.Counter()
            for count, order in ballots:
                pref[order] += count
            names_ok = len(dnames) == m and all(same_name(a, b) for a, b in zip(dnames, names))
            cw, cwp = condorcet(P), condorcet(matrix_of_orders(ballots, m))
            win_ok = win is not None and cw is not None and same_name(win, dnames[cw])
            checks = [len(blocks) == sum(pref.values()), pub == P, win_ok, broken == pref, names_ok]
            ok &= all(checks)
            yes = lambda x: "yes" if x else "**no**"                    # noqa: E731
            rows.append(f"| {lab} | [{page_path}]({SITE}{page_path}) | {n} | {tied} ({100 * tied / n:.0f}%) "
                        f"| {with_default} | {yes(pub == P)} | {win} | {dnames[cw] if cw is not None else 'none'} "
                        f"| {yes(broken == pref)} | {yes(names_ok)} "
                        f"| {names[cwp] if cwp is not None else 'none'}"
                        f"{'' if cwp == cw else ' (**not the winner**)'} |")
            if cwp != cw:
                Q = matrix_of_orders(ballots, m)
                notes.append(f"- **{lab}**: {dnames[cw]} against {names[cwp]}: {P[cw][cwp]} to {P[cwp][cw]} on "
                             f"Debian's ballots, {Q[cw][cwp]} to {Q[cwp][cw]} in PrefLib's file.")
    finally:
        shutil.rmtree(work, ignore_errors=True)
    print("| Vote | Debian page | Ballots | With a tie | Tying a candidate with the default "
          "| Counts = published | Published winner | Condorcet winner, Debian's ballots "
          "| PrefLib = Debian's ballots, ties broken by option number | Names agree | Condorcet winner, PrefLib |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    print("\n".join(rows))
    if notes:
        print("\n" + "\n".join(notes))
    print(f"\nAll checks {'passed' if ok else 'did not pass'}: Debian's counts and winners reproduced from its "
          "ballots, PrefLib's files explained by the tie-break, the names in agreement.")
    return ok


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
