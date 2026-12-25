# Data

Register of every data file the note uses. Only public data enter the analysis. No data file is committed:
`simulations/python/fetch_data.py` downloads each one again at a pinned version, and checks it byte for byte
(SHA-256), into `data/raw/`, which git ignores. The checks run on the data are logged in [`checks.md`](checks.md).

## PrefLib 00002, Debian Project Data

| Field | Value |
|---|---|
| What | Ranked ballots of seven Debian Project Leader elections (2002, 2003, 2005, 2006, 2007, 2010, 2012) and of the Debian logo vote: 143 to 504 voters, 4 to 9 options each, one of them the default option (None Of The Above; Further Discussion in the logo vote) |
| Source | PrefLib (Mattei and Walsh, 2013; bib key `MatteiWalsh2013`), dataset 00002, published 17 Aug. 2013. The ballots were originally published by Debian at www.debian.org/vote/ |
| Version | GitHub repository [PrefLib/PrefLib-Data](https://github.com/PrefLib/PrefLib-Data), commit `03f5a88df70668ea0ab30062562fd57bf721d360` (27 Oct. 2026), folder `datasets/00002 - debian` |
| Files | `00002-0000000k.soi` (k = 1..8): the ballots, as strict orders over the options each voter ranked (Debian's ballots with their ties broken: `checks.md`, check 7); `.toc`: the same with the unranked options tied at the bottom; `metadata.csv`, `info.txt`; the repository's `LICENSE` |
| Licence | GNU GPL v3 (the repository's licence). This is why the files are not committed here: the repository holds only our aggregate results |
| Download | `python3 simulations/python/fetch_data.py` (sparse git clone into a new temporary directory, copy into `data/raw/preflib-00002-debian-03f5a88/`, SHA-256 check) |
| Used by | `simulations/python/real_ballots.py`, which writes `outputs/tables/real_ballots` and `real_vetoes` (Section 7.3 of the note) |
| Why not www.preflib.org or www.debian.org | www.preflib.org is not reachable from the project's cloud environment; the GitHub repository is PrefLib's own source for the site. www.debian.org is reachable from Dec. 2026 and serves the ballots as cast (tally sheets), used to check the PrefLib files (`checks.md`, check 7) |

### How the ballots are read

- **Unranked options** are tied at the bottom of the ballot. This is PrefLib's own reading (the `.toc` files)
  and Debian's: "Ranked options are considered preferred to all unranked options. [...] Unranked options are
  considered to be ranked equally with one another" (constitution v1.9, §A.5, item 1, read on 25 Dec. 2026).
- **Options ranked equally.** The same paragraph adds "Voters may rank options equally". PrefLib's files do not
  keep these ties: each tie between ranked options is broken in favour of the option listed first, the default
  option always last (`checks.md`, check 7). In 2003 and 2006 this changes the Condorcet winner. Whether the
  note keeps these files is the author's decision (`../manuscript/author-tasks.md`, §1).
- **What §A.5 says about acceptability.** "Options which the voters rank above the default option are options
  they find acceptable. Options ranked below the default options are options they find unacceptable." It says
  nothing of an option ranked equal to the default; the two veto lines below are the two ways to read it.
- **Veto line, main reading:** a voter vetoes every candidate they do not rank strictly above the default
  option.
- **Veto line, sensitivity:** a voter vetoes only the candidates they rank strictly below the default; a
  candidate left unranked, like the default, is then acceptable.
- **The default option is the status quo.** It is never vetoed, so the fallback of QVC never triggers, and a
  vote in which every candidate is excluded returns the default.
- **Candidate names are not used** in the tables: winners are given by their place in the Schulze ranking
  (see `checks.md`, check 4).

### Not used in the analysis

- The **general resolution votes** of Debian, which are closer to a group decision than the leader elections
  and often have several proposals, are not in PrefLib. They are on www.debian.org/vote/, in the same format.
- **Debian's official tallies** are on www.debian.org/vote/<year>/: for each vote, the page (outcome, beat
  matrix) and the tally sheet (every ballot as cast). `../tools/check_debian_results.py` reads them to check the
  PrefLib files (`checks.md`, check 7); they are not downloaded for the analysis. Debian's web pages are under
  the Open Publication License (material before 2012) or the MIT (Expat) License or the GNU GPL v2 or later
  (since 25 Jan. 2012; www.debian.org/license). The pages also list who voted, by name; nothing from them is
  committed.
