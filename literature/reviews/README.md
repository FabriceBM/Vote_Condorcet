# Literature reviews

Systematic searches for work the note may have missed, each with its method, its screening and the record
check of every paper it recommends.

| File | Review |
|---|---|
| [`2026-12-25_review.md`](2026-12-25_review.md) | OpenAlex and arXiv, 25 Dec. 2026: citations of 38 seed entries plus 39 topic searches, 5,199 works screened, 24 tier-A and 45 tier-B papers by section of the note, each checked in Crossref or DataCite. Nothing added to the bibliography yet: the options are at the end |
| [`2026-12-25_search/`](2026-12-25_search/) | Its data: `log.md` (seeds, queries, hits), `candidates.csv` (every work found), `screened.csv` (the papers kept, with their record check) |

The first review, by Consensus (Oct. 2026), is summarised in
[`../consensus-2026-10_review-notes.md`](../consensus-2026-10_review-notes.md); its report is not
committed (licence).

Rerun the search (needs api.openalex.org and export.arxiv.org):

```bash
python3 -I tools/literature_search.py --abstracts /path/outside/the/repository
```
