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
| Files | `00002-0000000k.soi` (k = 1..8): the ballots as cast, strict orders over the options each voter ranked; `.toc`: the same with the unranked options tied at the bottom; `metadata.csv`, `info.txt`; the repository's `LICENSE` |
| Licence | GNU GPL v3 (the repository's licence). This is why the files are not committed here: the repository holds only our aggregate results |
| Download | `python3 simulations/python/fetch_data.py` (sparse git clone into a new temporary directory, copy into `data/raw/preflib-00002-debian-03f5a88/`, SHA-256 check) |
| Used by | `simulations/python/real_ballots.py`, which writes `outputs/tables/real_ballots` and `real_vetoes` (Section 7.3 of the note) |
| Why not www.preflib.org or www.debian.org | When the files were chosen (24 Dec. 2026), neither host was reachable from the project's cloud environment. The GitHub repository is PrefLib's own source for the site. www.debian.org has since been reached: its tally sheets hold the same ballots with their ties (`checks.md`, check 7) |

### How the ballots are read

- **Unranked options** are tied at the bottom of the ballot. This is PrefLib's own reading (the `.toc` files),
  and Debian's: §A.5 of its constitution (v1.9) says "Ranked options are considered preferred to all unranked
  options. Voters may rank options equally. Unranked options are considered to be ranked equally with one
  another."
- **Equal ranks are lost in the PrefLib files.** Debian's ballots allow two options the same rank; PrefLib
  broke every such tie by option number, the lower number first (`checks.md`, check 7). This changes the
  Condorcet winner of 2003 and 2006. Whether §7.3 keeps these files is the author's decision
  (`../manuscript/author-tasks.md`).
- **Veto line, main reading:** a voter vetoes every candidate they do not rank strictly above the default
  option.
- **Veto line, sensitivity:** a voter vetoes only the candidates they rank strictly below the default; a
  candidate left unranked, like the default, is then acceptable.
- **The default option is the status quo.** It is never vetoed, so the fallback of QVC never triggers, and a
  vote in which every candidate is excluded returns the default.
- **Candidate names are not used** in the tables: winners are given by their place in the Schulze ranking
  (see `checks.md`, check 4).

### Not available here

- The **general resolution votes** of Debian, which are closer to a group decision than the leader elections
  and often have several proposals, are not in PrefLib. They are on www.debian.org/vote/.
- **Debian's official tallies**, on www.debian.org/vote/<year>/: read by `tools/check_debian_results.py` for
  check 7, not used by the tables. The general resolutions need `www.debian.org` too.
