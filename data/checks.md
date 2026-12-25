# Checks on the data

Every check run on the data files of [`README.md`](README.md), with its result. Rerun them with
`python3 simulations/python/fetch_data.py --check` and `python3 -I simulations/python/real_ballots.py --check`;
check 7, against Debian's own records, with `python3 -I tools/check_debian_results.py` (needs www.debian.org).

## PrefLib 00002, Debian (24 Dec. 2026)

| # | Check | Result |
|---|---|---|
| 1 | Each of the 19 files has the SHA-256 pinned in `fetch_data.py` | ok |
| 2 | For each of the 8 `.soi` files: the number of voters, of options and of distinct ballots read by the parser equals the file's header and PrefLib's `metadata.csv` (`numVot`, `numAlt`, `numUniq`); no ballot ranks an option twice | ok, all 8 |
| 3 | PrefLib's `md5` column matches the file | ok, all 8, once the file is given Windows line endings (CRLF): PrefLib computes its checksums that way |
| 4 | Reading the `.soi` files with the unranked options tied at the bottom gives, voter by voter, the same pairwise preferences as PrefLib's `.toc` files | ok, all 8 |
| 5 | A Condorcet winner exists, as `metadata.csv` (`hasCondorcet`) says | ok, all 8. Schulze elects it in all 8 |
| 6 | The default option is never vetoed; the sensitivity line never vetoes more than the main one | ok, all 8 |
| 7 | **Winners against Debian's official results** | Not done on 24 Dec.: www.debian.org was not reachable. Done on 25 Dec., below |

## Check 7: the files against Debian's own records (25 Dec. 2026)

Rerun with `python3 -I tools/check_debian_results.py`, after `fetch_data.py`. For each vote, the script
downloads from www.debian.org the vote page (published outcome, and the beat matrix of the leader
elections), the tally sheet (every ballot as cast) and the results graph. It reads the ballots as Debian
counts them, constitution §A.5: unranked options are ranked equally with one another and below every ranked
option, and voters may rank options equally. The pages also list who voted; the script reads only the vote
blocks and prints nothing about any voter. The table is its output.

| Vote | Debian page | Ballots | With a tie | Tying a candidate with the default | Counts = published | Published winner | Condorcet winner, Debian's ballots | PrefLib = Debian's ballots, ties broken by option number | Names agree | Condorcet winner, PrefLib |
|---|---|---|---|---|---|---|---|---|---|---|
| DPL 2002 | [2002/vote_0001](https://www.debian.org/vote/2002/vote_0001) | 475 | 15 (3%) | 3 | yes | Bdale Garbee | Bdale Garbee | yes | yes | Bdale Garbee |
| DPL 2003 | [2003/vote_0001](https://www.debian.org/vote/2003/vote_0001) | 488 | 96 (20%) | 13 | yes | Martin Michlmayr | Martin Michlmayr | yes | yes | Bdale Garbee (**not the winner**) |
| DPL 2005 | [2005/vote_001](https://www.debian.org/vote/2005/vote_001) | 504 | 164 (33%) | 18 | yes | Branden Robinson | Branden Robinson | yes | yes | Branden Robinson |
| DPL 2006 | [2006/vote_002](https://www.debian.org/vote/2006/vote_002) | 421 | 158 (38%) | 15 | yes | Anthony Towns | Anthony Towns | yes | yes | Steve McIntyre (**not the winner**) |
| DPL 2007 | [2007/vote_001](https://www.debian.org/vote/2007/vote_001) | 482 | 212 (44%) | 31 | yes | Sam Hocevar | Sam Hocevar | yes | yes | Sam Hocevar |
| DPL 2010 | [2010/vote_001](https://www.debian.org/vote/2010/vote_001) | 436 | 122 (28%) | 9 | yes | Stefano Zacchiroli | Stefano Zacchiroli | yes | yes | Stefano Zacchiroli |
| DPL 2012 | [2012/vote_001](https://www.debian.org/vote/2012/vote_001) | 403 | 88 (22%) | 8 | yes | Stefano Zacchiroli | Stefano Zacchiroli | yes | yes | Stefano Zacchiroli |
| Logo | [1999/vote_0004](https://www.debian.org/vote/1999/vote_0004) | 143 | 0 (0%) | 0 | yes | SWIRL | SWIRL | yes | yes | Swirl |

- **DPL 2003**: Martin Michlmayr against Bdale Garbee: 228 to 224 on Debian's ballots, 228 to 252 in PrefLib's file.
- **DPL 2006**: Anthony Towns against Steve McIntyre: 190 to 184 on Debian's ballots, 190 to 213 in PrefLib's file.

All checks passed: Debian's counts and winners reproduced from its ballots, PrefLib's files explained by the tie-break, the names in agreement.

**Findings.**

- **The candidate labels are right in all eight files.** The names, in order, are Debian's (PrefLib writes
  "Raphal" for "Raphaël" in 2007 and "DV" for "DG" in the logo vote).
- **Debian's own counts are reproduced.** Read as §A.5 says, the tally sheets give the beat matrix published
  on each vote page, cell by cell, and its Condorcet winner is the winner Debian announced, in all eight votes.
- **The ballots were misread, not mislabelled.** Debian's ballots may rank options equally; PrefLib's `.soi`
  files hold strict orders only. Each file is Debian's ballots, voter for voter, with every tie between ranked
  options broken in favour of the option listed first on the ballot. This touches the seven leader
  elections, 3% to 44% of their ballots (column "With a tie"); the logo vote has no tie and its file is exact.
  The default option is always listed last, so a candidate ranked equal to the default becomes a candidate
  ranked above it (column "Tying a candidate with the default").
- **In 2003 and 2006 this changes the Condorcet winner**, so the files' winners are not Debian's: Martin
  Michlmayr won in 2003 and Anthony Towns in 2006, as remembered on 24 Dec. The pairwise counts that flip are
  in the notes under the table. In the other six votes the Condorcet winner is the same.
- The tables of the note (`real_ballots`, `real_vetoes`) are computed on PrefLib's files, so they describe
  the ballots with the ties broken, in all seven leader elections, not only 2003 and 2006. Whether to keep
  them, read Debian's tally sheets instead, or drop years is the author's decision
  (`../manuscript/author-tasks.md`, §1). No table has been changed.
- **A correction to the list of 24 Dec.:** `2003/vote_0002` is a constitutional amendment (the move to the
  Schulze method). The 2003 leader election is `2003/vote_0001`.

The checks of the table, as the script runs them: the ballots of the tally sheet number as many as PrefLib's
voters; their pairwise counts equal the published ones; their Condorcet winner is the published winner;
broken by option number, they are PrefLib's ballots; the names agree. All pass for the eight votes.
