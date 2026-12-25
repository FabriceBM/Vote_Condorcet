# What changed, version by version

Each entry gives:
- what moved in the note's results when the method changed, and why;
- the headline numbers before and after;
- the generated tables, cell by cell (`python3 tools/results_diff.py OLD NEW`).

The newest entry comes first.

## v0.2 (unreleased), 24 Dec. 2026: prior work on hybrid ballots, real ballots, a sweep for DOIs

**No published number changed.** Every row and column of the tables of v0.1.1 is unchanged (compared cell
by cell); the tables only gain:
- a **PAV row** (preference approval voting) in `perf_spatial`, `perf_polarised`, `perf_impartial`,
  `manipulability` and `clones`. PAV is appended last to `RULES`, so the random draws of every other rule
  are the same;
- a **column E5** and a **PAV row** in `examples`;
- two **new tables**, `real_ballots` and `real_vetoes` (Debian ballots, §7.3).

What changed in the note:
- **Prior work** (§4.5): preference approval voting (Brams & Sanver 2009; Kamwa 2019, 2023), the
  impossibility of Kruger & Sanver (2021), collective consent (Dong et al. 2026), proportional veto with
  approval ballots (Halpern et al. 2025) and with generated statements (Chooi et al. 2026).
- **Proposition 9** (new): QVC(1/2) equals preference approval voting except when the majority-approved
  options form a cycle, where QVC stays in their Smith set and PAV takes the most approved; PAV is not
  independent of clones even when clones share their approval marks. Checked in `voting.py --check`.
  Example E5 added.
- **A correction.** §8.3 listed as open whether a rule can select from the proportional veto core and be
  independent of clones. Ianovski & Kondratev (arXiv v4, 2023, Proposition 15) proved that none can. §5.2
  now credits them and §8.3 asks a narrower question; the abstract says "every rule that selects from the
  proportional veto core".
- **Propositions 4–7** are presented as following from the properties of the Schulze method, and
  Proposition 2 is related to Wendel (1962).
- **Real ballots** (§7.3): eight Debian votes from PrefLib. QVC(1/3) and QVC(1/2) elect the Condorcet
  winner in all eight; QVC(1/4) differs in three (one runner-up, two defaults); unanimity keeps the default
  in all eight. The candidate labels of two PrefLib files are still to be checked (`../data/checks.md`).
  *Checked on 25 Dec.:* the labels are right, but PrefLib's files break the ties of Debian's ballots, which
  changes the Condorcet winner in 2003 and 2006 (`../data/checks.md`, check 7). No table changed; which
  ballots §7.3 uses is the author's decision (`author-tasks.md`, §1).
- **Declarations**: an AI-use statement, to be completed by the authors.
- **Bibliography**: 9 entries added (107); 3 DOIs found for entries that had none
  (`../literature/reference-checks/2026-12-24_doi-sweep.md`); all entries checked again against their
  records. *25 Dec.:* checked once more, with the two web documents out of reach the day before (RFC 7282,
  the Debian constitution); every entry is confirmed (`../literature/reference-checks/README.md`).

## v0.1.1, 22 Oct. 2026: the bibliography checked against the official records

**No result changed.** Every table is unchanged (`python3 tools/results_diff.py` reports none), and so is
the text.

`tools/check_references.py` compared the 98 entries of `references.bib` with their official records:
Crossref and doi.org, the Library of Congress catalogue for books without a DOI, the EU Publications Office
for the Treaty, the authors' institutional repositories for two articles without a DOI, arXiv, and the
publishers' pages. Kemeny (1959) was read on JSTOR by hand. The details are in
`../literature/reference-checks/README.md`.
- **All 98 entries are confirmed by their official record.** No entry is fabricated.
- **Corrections:**
  - 16 DOIs added, all resolving;
  - Library of Congress control numbers added to the 5 books without a DOI (Condorcet, Arrow,
    Buchanan & Tullock, Regenwetter et al., Tideman);
  - the EU Treaty cited at its page, OJ C 202, 7.6.2016, p. 24, with its ELI identifier;
  - Felsenthal & Machover (2008) linked to its LSE record, where the manuscript is free to read;
  - Balinski & Laraki dated 2011, as in the MIT Press record (2010 before);
  - issue numbers of Holliday & Pacuit, Glynia et al., Kondratev & Nesterov and Krick aligned on the
    records;
  - the second author of Kondratev & Nesterov given in full.
- **No entry is flagged any more,** down from 28. The last, Kemeny (1959), keeps its pages 577–591: the
  JSTOR record confirms them, against the 571 that some citing papers give.

The note's PDF of record is in `../versions/v0.1.1_2026-10-22/`.

## v0.1, 21 Oct. 2026: first version

There is no earlier version to compare against. During development, before the first commit, three
choices changed the numbers. The reasons are in `research-agenda.md` §3.

1. **The veto tolerance.** It moved from U(1.25, 2.25) to U(1.5, 2.5): about 50% of the options vetoed
   before, 35–40% after. With half the menu vetoed:
   - every QVC with θ ≤ 25% fell back in 60–100% of elections;
   - the measure "consensus found" was never defined, because no option was acceptable to all 101 voters.
     It was replaced by worst-off efficiency.
2. **The tie-break.** It moved from (fewest vetoes, Borda) to (fewest vetoes, Schulze on the tied set). The
   Borda step made clone-independent rules (Split Cycle, approval) show clone effects of 1–2% in the clone
   table. They are now 0.0–0.2%.
3. **Manipulability.** The small-coalition column (at most 10% of the voters) was added. With full
   coalitions, every QVC with θ < 1/2 was manipulable in about 100% of elections, which did not tell the
   rules apart.
