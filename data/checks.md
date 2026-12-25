# Checks on the data

Every check run on the data files of [`README.md`](README.md), with its result. Rerun them with
`python3 simulations/python/fetch_data.py --check` and `python3 -I simulations/python/real_ballots.py --check`;
check 7 with `python3 -I tools/check_debian_results.py` (needs www.debian.org).

## PrefLib 00002, Debian (24 Dec. 2026; check 7, 25 Dec. 2026)

| # | Check | Result |
|---|---|---|
| 1 | Each of the 19 files has the SHA-256 pinned in `fetch_data.py` | ok |
| 2 | For each of the 8 `.soi` files: the number of voters, of options and of distinct ballots read by the parser equals the file's header and PrefLib's `metadata.csv` (`numVot`, `numAlt`, `numUniq`); no ballot ranks an option twice | ok, all 8 |
| 3 | PrefLib's `md5` column matches the file | ok, all 8, once the file is given Windows line endings (CRLF): PrefLib computes its checksums that way |
| 4 | Reading the `.soi` files with the unranked options tied at the bottom gives, voter by voter, the same pairwise preferences as PrefLib's `.toc` files | ok, all 8 |
| 5 | A Condorcet winner exists, as `metadata.csv` (`hasCondorcet`) says | ok, all 8. Schulze elects it in all 8 |
| 6 | The default option is never vetoed; the sensitivity line never vetoes more than the main one | ok, all 8 |
| 7 | **Winners against Debian's official results** (25 Dec. 2026, `python3 -I tools/check_debian_results.py`) | **The ballots are misread, the labels are right.** Details below |

### Check 7 in detail (25 Dec. 2026)

`tools/check_debian_results.py` reads, for each vote, the page Debian published at www.debian.org/vote/ (its
beat matrix and the winner it states) and Debian's tally sheet (every ballot, under a hashed alias).

| | 2002 | 2003 | 2005 | 2006 | 2007 | 2010 | 2012 | Logo (1999) |
|---|---|---|---|---|---|---|---|---|
| Vote page | `2002/vote_0001` | `2003/vote_0001` | `2005/vote_001` | `2006/vote_002` | `2007/vote_001` | `2010/vote_001` | `2012/vote_001` | `1999/vote_0004` |
| Ballots: tally sheet = PrefLib | 475 | 488 | 504 | 421 | 482 | 436 | 403 | 143 |
| Tally sheet reproduces Debian's beat matrix (logo: its 28 published pairs) | yes | yes | yes | yes | yes | yes | yes | yes |
| Ballots with tied ranks | 15 | 96 | 164 | 158 | 212 | 122 | 88 | 0 |
| Condorcet winner, Debian's ballots = winner Debian states | Garbee | **Michlmayr** | Robinson | **Towns** | Hocevar | Zacchiroli | Zacchiroli | Swirl |
| Condorcet winner, PrefLib file | Garbee | **Garbee** | Robinson | **McIntyre** | Hocevar | Zacchiroli | Zacchiroli | Swirl |

- **What PrefLib did.** Debian's ballots allow equal ranks (constitution §A.5: "Voters may rank options
  equally"). PrefLib's `.soi` files are the tally sheets, ballot for ballot, with every tie broken by
  option number, the lower number first. So in every one of the seven leader elections, a voter who ranked
  two options equally appears to prefer the one listed first. The candidate names are in Debian's order
  (the match of every ballot shows it), so the labels are right. The logo vote has no
  tied ballot and its file is exact.
- **The two files to look at first.** In 2003 the true count is Michlmayr 228, Garbee 224; PrefLib's tie
  breaks add 28 votes for Garbee (252 to 228). In 2006 the true count is Towns 190, McIntyre 184; PrefLib
  adds 29 for McIntyre (213 to 190). The memory of the previous session was right: Michlmayr and Towns
  were elected, and they are the Condorcet winners of Debian's ballots.
- **The note's tables** (`--impact` prints them recomputed on Debian's ballots, and writes nothing):
  - `real_ballots`: the columns QVC 25%, 33% and 50%, PVC, PAV, IRV and fallback are unchanged in all eight
    votes. Plurality, Borda and approval change in 2003, 2005 and 2006.
  - `real_vetoes`: the shares of voters vetoing the winner change in every leader election (2007: 28.2%
    against 25.9% now). The default option is listed last in every file, so a candidate a voter ranked
    equal to it lands above it in PrefLib: the files undercount vetoes. The PVC size changes in 2007 and the number of options excluded at 50% in 2010.
- **Decision for the author** (`../manuscript/author-tasks.md`): whether §7.3 keeps the PrefLib files.
  Nothing in the note, its tables or the downloaded data has been changed.
