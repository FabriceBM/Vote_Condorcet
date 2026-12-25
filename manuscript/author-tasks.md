# Next steps for the author

This file lists what Fabrice Borel-Mathurin needs to decide, check or extend to take the note from
draft v0.1 to a version that can be circulated. Tick tasks off in the pull request that closes them.

## 1. Decisions

| | Task | Where |
|---|---|---|
| [ ] | Title, author line, acknowledgements. The affiliation is set (ACPR – DEAR; Laboratoire SAF, Université Claude Bernard Lyon 1); the date line still says "Draft for discussion" | `metadata.tex` |
| [ ] | Confirm θ = 1/3 as the default, or choose 1/4 for a more consensual setting. New evidence: on the eight Debian votes, 1/4 changes the outcome in three (two of them to the default), 1/3 in none (Table 9); under the weak reading of the ballots, neither does | §6.5, §7.3, `research-agenda.md` §3 |
| [ ] | Approve the AI-use statement, completing its last sentence, and check ACPR's rules (disclaimer, clearance) before the note circulates outside ACPR | `sections/10_declarations.tex` |
| [ ] | Decide whether the status quo is protected (a Debian-style ratio) for the intended use case | §6.5 |
| [ ] | Decide on the revision round (on or off; its length) | §6.6 |
| [ ] | Decide the target: an internal note, a working paper, or a journal | below, §4 |
| [ ] | **Debian ballots (§7.3).** The PrefLib files lose the equal ranks of Debian's ballots (`../data/checks.md`, check 7). On Debian's own ballots the QVC, PVC, PAV, IRV and fallback columns of Table `real_ballots` are unchanged. Plurality, Borda and approval change in 2003, 2005 and 2006, and every veto share of `real_vetoes` changes (`--impact`). Options: **(1, recommended)** read the seven leader elections from Debian's tally sheets, pinned by SHA-256 in `fetch_data.py`, and keep PrefLib for the logo vote. Then rerun `real_ballots.py`, log it in `changes.md`, and revise the sentences of §7.3 that quote numbers: which rules differ and in how many votes, the 4–9% and 18–27% ranges, "a margin of six points or more" (the 2007 winner would be vetoed by 28.2%), and "exactly a quarter" in 2005. Also drop the caveat "not yet been checked". **(2)** Keep the PrefLib files and state the defect in §7.3 and the table notes. **(3)** Drop 2003 and 2006, which leaves the other five misread too: not recommended | §7.3, `real_ballots.py` |

## 2. Checks

| | Task | How |
|---|---|---|
| [x] | Confirm Kemeny (1959), the last entry marked `verify`: first page 577 or 571? Its only record is on JSTOR, which refuses automated access. With it, all 98 entries are confirmed by their official records (`../literature/reference-checks/README.md`) | Read on JSTOR [20026529](https://www.jstor.org/stable/20026529), 22 Oct. 2026: starts on page 577, 15 pages, so 577–591 |
| [ ] | Read the key papers in full; the reference checks used publisher pages and abstracts | Bouton et al. (2018), Moulin (1981, 1982), Ianovski & Kondratev (2021), Kondratev & Ianovski (2024), Kondratev & Nesterov (2020), Greenberg (1979), Holliday & Pacuit (2023) |
| [ ] | Check the characterisation of Majority Judgment as monotonic, and the Monotonic column of Table 3 for fallback bargaining and the majoritarian compromise | Balinski & Laraki (2011), Felsenthal (2012) |
| [x] | Check that Debian's 3:1 ratio for constitutional amendments is unchanged in constitution v1.9 | Confirmed on debian.org, 22 Oct. 2026: "Amend this constitution, provided they agree with a 3:1 majority"; default option "None of the above"; quorum 3Q |
| [ ] | Proofread the propositions and proofs (Appendix A), in particular Proposition 2(ii), Lemma 10 and the new Proposition 9 | |
| [x] | Check the Debian files against Debian's official results, 2003 and 2006 first. Done 25 Dec. 2026: the labels are right, but PrefLib broke every tied rank of Debian's ballots by option number. That makes Garbee (2003) and McIntyre (2006) Condorcet winners instead of Michlmayr and Towns, Debian's elected leaders. The logo vote is exact. Decision below | `../data/checks.md`, check 7; `python3 -I tools/check_debian_results.py` |
| [ ] | Read the 24 tier-A papers of the literature review of 25 Dec. 2026 and decide which to cite (options at its end). First: Kizilkaya & Kempe (2025), for θ and §8.3; Camps, Mora & Saümell (2014) and García-Lapresta & Martínez-Panero (2025), for the novelty of Proposition 9 | `../literature/reviews/2026-12-25_review.md` |
| [ ] | Read in full the prior work added in Dec. 2026: Ianovski & Kondratev, arXiv v4 (its Proposition 15 answers the old open question of §8.3), Dong et al. (2026), Kamwa (2023), Brams & Sanver (2009) | `../literature/reference-checks/2026-12-24_doi-sweep.md` |

## 3. Extensions, by value

1. **Real ballots.** Done for the eight Debian votes of PrefLib (§7.3, `real_ballots.py`). Next:
   Debian's general resolutions, which set several proposals against each other (need www.debian.org), and
   other PrefLib sets with a default option or an approval line.
2. **Robustness of the simulation:**
   - 1, 3 and 5 dimensions;
   - other numbers of options (5, 12, 20);
   - another veto tolerance;
   - heterogeneous proposal activity (flooding by one bloc).

   All are one-parameter changes in `cultures.py`.
3. **Strategic vetoing in more depth:**
   - optimal coalition strategies rather than three heuristics;
   - the minimum coalition size needed to manipulate, per rule.
4. **The revision round:** simulate a second round in which a compromise proposal is added when the
   fallback triggers.
5. **Open question §8.3.** The old question is answered: no rule that selects from the proportional veto
   core is independent of clones (Ianovski & Kondratev, Proposition 15). The new one: is a weaker
   proportional guarantee, for instance veto power weighted by approval support (Dong et al. 2026),
   compatible with independence of clones?

## 4. Outlets (to check against each one's scope)

| Option | Fit |
|---|---|
| Internal or technical note | As is, after §1–2 |
| *Social Choice and Welfare*, *Public Choice*, *Group Decision and Negotiation* | Needs extension 1 or 3, and a sharper statement of the new results: Propositions 2, 3 and 8, and the design argument |
| *Mathematical Social Sciences* | If the open question of §8.3 gets an answer |
| A practitioner outlet (governance, cooperatives, standards bodies) | §6 and §8.4, shortened |
