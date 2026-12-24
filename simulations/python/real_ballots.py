"""The rules of the note on real ballots: the Debian elections of PrefLib (dataset 00002).

Debian elects its Project Leader, and chose its logo, by ranked ballots counted with a Condorcet method
(the Schulze method since 2003; Debian Constitution, appendix A). Every ballot also ranks a default option,
"None Of The Above" (or "Further Discussion" in the logo vote), and an option that a voter ranks at or below
the default is one they would rather not see win: the closest thing to a veto mark that real ballots carry.

Reading of the ballots (data/README.md):
  - options left unranked are tied at the bottom of the ballot (PrefLib's .toc files, checked below);
  - veto line, main reading: a voter vetoes every option they do not rank strictly above the default;
  - veto line, sensitivity: a voter vetoes only the options they rank strictly below the default (an option
    left unranked with the default is then acceptable);
  - the default option is the status quo: it is never vetoed, so the fallback of QVC never triggers, and an
    election in which every candidate is excluded returns the default.

Writes outputs/tables/real_ballots.{csv,tex} (winners of each rule) and real_vetoes.{csv,tex} (how many
voters veto the winners, and what each quota excludes).

Run from the repository root, after fetch_data.py:
    python3 simulations/python/real_ballots.py           # tables
    python3 simulations/python/real_ballots.py --check   # checks of the data and of the reading
"""
import csv
import hashlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # works under python3 -I too
import numpy as np

from fetch_data import DEST, check as check_files
from voting import Election, Outcome, _widest, condorcet_winner, pvc, run, write_table

FILES = [f"00002-0000000{k}" for k in range(1, 9)]
DEFAULTS = ("none of the above", "further discussion")     # the default option, in any capitalisation
RULES = ["Plurality", "IRV", "Borda", "Approval", "PAV", "Fallback", "PVC + Schulze", "QVC 25%", "QVC 33%",
         "QVC 50%"]                      # unanimity is reported in the notes of the table
HEAD = {"Plurality": "Plur.", "IRV": "IRV", "Borda": "Borda", "Approval": "Appr.", "PAV": "PAV",
        "Fallback": "Fallb.", "PVC + Schulze": "PVC", "Unanimity": "Unan.", "QVC 25%": "Q 25%",
        "QVC 33%": "Q 33%", "QVC 50%": "Q 50%"}


def parse(path):
    """Header fields and ballots of a PrefLib .soi or .toc file: [(count, [group, ...])], each group a list of
    0-based options, best first (.soi: one option per group; .toc: {a,b} is a tie)."""
    head, ballots = {}, []
    with open(path, encoding="utf8") as fh:
        for line in fh:
            line = line.strip()
            if line.startswith("#"):
                key, _, val = line[1:].partition(":")
                head[key.strip()] = val.strip()
            elif line:
                count, _, order = line.partition(":")
                groups, depth, cur = [], 0, []
                for tok in order.replace("{", ",{,").replace("}", ",},").split(","):
                    tok = tok.strip()
                    if tok == "{":
                        depth, cur = 1, []
                    elif tok == "}":
                        depth = 0
                        groups.append(cur)
                    elif tok:
                        (cur.append if depth else lambda x: groups.append([x]))(int(tok) - 1)
                ballots.append((int(count), groups))
    m = int(head["NUMBER ALTERNATIVES"])
    names = [head[f"ALTERNATIVE NAME {k}"] for k in range(1, m + 1)]
    return head, names, ballots


def utilities(ballots, m):
    """One row per voter: an option in the j-th group from the top scores (number of groups - j); options
    left unranked form a last group, tied at the bottom."""
    rows = []
    for count, groups in ballots:
        ranked = {x for g in groups for x in g}
        rest = [x for x in range(m) if x not in ranked]
        gs = groups + ([rest] if rest else [])
        u = np.zeros(m)
        for j, g in enumerate(gs):
            u[g] = len(gs) - j
        rows += [u] * count
    return np.array(rows)


def label(head):
    t = head["TITLE"]
    return "Logo" if "Logo" in t else "DPL " + t.split()[1]


def short(name, logo):
    """Table label: NOTA for the default; a candidate's surname; a logo's name."""
    if name.lower() == DEFAULTS[0]:
        return "NOTA"
    if name.lower() == DEFAULTS[1]:
        return "Further disc."
    return name if logo else name.split()[-1]


def load(line="strict"):
    """The eight elections, as (label, Election) with the veto line `line` ("strict" or "weak")."""
    out = []
    for f in FILES:
        head, names, ballots = parse(os.path.join(DEST, f + ".soi"))
        U = utilities(ballots, len(names))
        d = next(k for k, x in enumerate(names) if x.lower() in DEFAULTS)
        acc = U > U[:, [d]] if line == "strict" else U >= U[:, [d]]
        acc[:, d] = True
        lab = label(head)
        out.append((lab, Election(U, acc, sq=d, names=[short(x, lab == "Logo") for x in names])))
    return out


def schulze_rank(e):
    """Place of each option in the Schulze ranking: 1 + the number of options that beat it by widest path."""
    N = e.N()
    P = _widest(np.where(N > N.T, N, 0))
    return 1 + (P.T > P).sum(1)


def place(e, x, rank):
    """Table cell for a winner x: the default option, or x's place in the Schulze ranking (1st = winner)."""
    if x == e.sq:
        return "default"
    k = int(rank[x])
    return f"{k}{'st' if k == 1 else 'nd' if k == 2 else 'rd' if k == 3 else 'th'}"


def winner_name(e, rule):
    """(label, Outcome) of a rule. Approval is counted among the candidates: the default is acceptable to every
    voter by construction."""
    if rule == "Approval":
        v = e.vetoes().astype(float)
        v[e.sq] = np.inf
        best = np.flatnonzero(v == v.min())
        assert len(best) == 1, "tie in approval"
        return e.names[int(best[0])], Outcome(int(best[0]), [int(best[0])])
    o = run(e, rule)
    return e.names[o.winner], o


def check():
    ok = True

    def report(name, good):
        nonlocal ok
        ok &= bool(good)
        print(f"  {name:<74} {'ok' if good else 'FAILED'}")

    report("files present, SHA-256 as pinned in fetch_data.py", check_files(verbose=False))
    meta = {r["file"]: r for r in csv.DictReader(open(os.path.join(DEST, "metadata.csv"), encoding="utf8"),
                                                 delimiter=";")}
    for f in FILES:
        head, names, ballots = parse(os.path.join(DEST, f + ".soi"))
        n, m = sum(c for c, _ in ballots), len(names)
        md = meta[f + ".soi"]
        # PrefLib's md5 column is computed on the file with Windows line endings
        raw = open(os.path.join(DEST, f + ".soi"), "rb").read().replace(b"\n", b"\r\n")
        good = (n == int(head["NUMBER VOTERS"]) == int(md["numVot"]) and m == int(md["numAlt"])
                and len(ballots) == int(head["NUMBER UNIQUE ORDERS"]) == int(md["numUniq"])
                and hashlib.md5(raw).hexdigest() == md["md5"]
                and all(len({x for g in gs for x in g}) == sum(map(len, gs)) for _, gs in ballots))
        # the reading of unranked options (tied at the bottom) is PrefLib's own .toc file
        _, _, tb = parse(os.path.join(DEST, f + ".toc"))
        U, Ut = utilities(ballots, m), utilities(tb, m)
        same = (U.shape == Ut.shape
                and sorted(map(tuple, (U[:, :, None] > U[:, None, :]).reshape(n, -1)))
                == sorted(map(tuple, (Ut[:, :, None] > Ut[:, None, :]).reshape(n, -1))))
        e = Election(U, np.ones(U.shape, bool))
        cw = condorcet_winner(e)
        report(f"{label(head):<9} {n} voters, {m} options, {len(ballots)} orders = header and metadata; md5", good)
        report(f"{label(head):<9} .soi with unranked tied at the bottom = PrefLib's .toc", same)
        report(f"{label(head):<9} a Condorcet winner exists (metadata hasCondorcet = {md['hasCondorcet']})",
               (cw is not None) == (md["hasCondorcet"] == "True"))
    # the readings of the veto line, on the parsed elections
    for (lab, e), (_, w) in zip(load("strict"), load("weak")):
        d = e.sq
        report(f"{lab:<9} default never vetoed; weak line vetoes no more than the strict one",
               e.vetoes()[d] == 0 and w.vetoes()[d] == 0 and (w.vetoes() <= e.vetoes()).all())
    return ok


def main():
    strict, weak = load("strict"), load("weak")
    rows, stuck = [], 0
    for lab, e in strict:
        stuck += run(e, "Unanimity").deadlock
        rank = schulze_rank(e)
        sch = run(e, "Schulze").winner
        assert rank[sch] == 1 and condorcet_winner(e) == sch
        row = [lab, e.n, e.m - 1]
        for r in RULES:
            _, o = winner_name(e, r)
            row.append("=" if o.winner == sch else place(e, o.winner, rank))
        rows.append(row)
    write_table(
        "real_ballots", ["Election", "Voters", "Cand."] + [HEAD[r] for r in RULES], rows,
        "Real ballots: the winner of each rule in eight Debian votes",
        "Debian Project Leader elections (DPL) and the logo vote. Cand.: candidates, not counting the default "
        "option (None Of The Above; Further Discussion in the logo vote), which every ballot ranks. Schulze, "
        "the rule Debian uses, elects the Condorcet winner in all eight. A cell is = when a rule elects the "
        "same candidate; otherwise it gives the place of that rule's winner in the Schulze ranking (2nd, 3rd), "
        "or the default option. A voter vetoes every candidate they do not "
        "rank strictly above the default; the default is the status quo and is never vetoed. Unanimity, which "
        f"keeps the default unless some candidate is acceptable to every voter, keeps it in {stuck} of the "
        f"{len(strict)} votes. Rules as in "
        "Table~\\ref{tab:examples}; Appr.: approval voting, the candidate that most voters rank above the "
        "default; "
        "Fallb.: fallback bargaining.",
        "PrefLib, dataset 00002 \\citep{MatteiWalsh2013}", script="simulations/python/real_ballots.py",
        size="footnotesize", long_share=0.5)

    rows = []
    for (lab, e), (_, w) in zip(strict, weak):
        sch = run(e, "Schulze").winner
        cand = [x for x in range(e.m) if x != e.sq]
        row = [lab, e.n,
               f"{100 * e.vetoes()[sch] / e.n:.1f}", f"{100 * w.vetoes()[sch] / w.n:.1f}",
               f"{100 * min(e.vetoes()[x] for x in cand) / e.n:.1f}"]
        for theta in (0.25, 1 / 3, 0.5):
            row.append(sum(e.vetoes()[x] >= theta * e.n - 1e-9 for x in cand))
        row.append(sum(w.vetoes()[x] >= e.n / 3 - 1e-9 for x in cand))
        row.append(len(pvc(e)))
        rows.append(row)
    write_table(
        "real_vetoes", ["Election", "Voters", "Winner: vetoed by (%)", "Winner, weak line (%)",
                        "Least vetoed (%)", "Excl. 25%", "Excl. 33%", "Excl. 50%", "Excl. 33%, weak",
                        "PVC size"], rows,
        "Real ballots: how many voters veto the winner, and what each quota excludes",
        "Same elections as Table~\\ref{tab:real_ballots}. Winner: the Schulze (Condorcet) winner. Vetoed by: "
        "share of voters who do not rank it strictly above the default option; weak line: share who rank it "
        "strictly below the default (an option left unranked with the default is then acceptable). Least vetoed: "
        "the smallest such share among the candidates. Excl. $x$: number of candidates vetoed by at least a "
        "share $x$ of the voters, which QVC with $\\theta = x$ excludes. PVC size: number of options, the "
        "default included, in the proportional veto core.",
        "PrefLib, dataset 00002 \\citep{MatteiWalsh2013}", script="simulations/python/real_ballots.py",
        size="footnotesize", long_share=0.62)
    print("  real_ballots, real_vetoes: 8 elections")


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(0 if check() else 1)
    main()
