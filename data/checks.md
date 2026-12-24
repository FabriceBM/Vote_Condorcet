# Checks on the data

Every check run on the data files of [`README.md`](README.md), with its result. Rerun them with
`python3 simulations/python/fetch_data.py --check` and `python3 -I simulations/python/real_ballots.py --check`.

## PrefLib 00002, Debian (24 Dec. 2026)

| # | Check | Result |
|---|---|---|
| 1 | Each of the 19 files has the SHA-256 pinned in `fetch_data.py` | ok |
| 2 | For each of the 8 `.soi` files: the number of voters, of options and of distinct ballots read by the parser equals the file's header and PrefLib's `metadata.csv` (`numVot`, `numAlt`, `numUniq`); no ballot ranks an option twice | ok, all 8 |
| 3 | PrefLib's `md5` column matches the file | ok, all 8, once the file is given Windows line endings (CRLF): PrefLib computes its checksums that way |
| 4 | Reading the `.soi` files with the unranked options tied at the bottom gives, voter by voter, the same pairwise preferences as PrefLib's `.toc` files | ok, all 8 |
| 5 | A Condorcet winner exists, as `metadata.csv` (`hasCondorcet`) says | ok, all 8. Schulze elects it in all 8 |
| 6 | The default option is never vetoed; the sensitivity line never vetoes more than the main one | ok, all 8 |
| 7 | **Winners against Debian's official results** | **Not done**: www.debian.org is not reachable. To do: compare each file's Condorcet winner with the published result at www.debian.org/vote/2002/vote_0001, 2003/vote_0002, 2005/vote_001, 2006/vote_002, 2007/vote_001, 2010/vote_001, 2012/vote_001 and the 1999 logo vote. **Two files to look at first:** in the 2003 file the Condorcet winner is labelled Bdale Garbee (252 to 228 against Martin Michlmayr), and in the 2006 file Steve McIntyre (213 to 190 against Anthony Towns). From memory, which is not a source, Michlmayr was elected in 2003 and Towns in 2006. If so, PrefLib's candidate labels may be misaligned in those two files. Who wins under each rule relative to Schulze does not depend on the labels, which is why the tables do not use names; if the ballots themselves were misread, the results for those years would have to be redone |
