"""The text of ``llms.txt``: how this mount works, for a cold start."""

import json

from scholarfs.settings.model import Settings

TEXT = """\
# scholarfs

A filesystem of paper collections over Semantic Scholar (S2). The durable
library is the `data/` directory beside this mount; this tree is a view of it.
Run commands from the mount root.

## Layout

- `papers/<S2 paper ID>/`: canonical paper directory; not listed, reached by name.
  It resolves only papers that the library knows, and sends no request.
- `paperid/<ref>`: link to `papers/<id>`. `<ref>` is an S2 paper ID or
  `ARXIV:<id>`, `DOI:<doi>` (write `/` as `%2F`), `CorpusId:<n>`, `PMID:<n>`,
  `ACL:<id>`. An unknown reference costs one request.
- `collections/<name>/`: positive members. Siblings: `<name>-negative-sample/`,
  `<name>-hidden/`, `<name>-recommendation/`, `<name>.bibtex` (bibliography of
  the positive members), `<name>-recommendation.json`.
- `search/<query>[&limit=K]/`, `search-title/...`, `search-author/...`,
  `search-snippet/...`: name a directory to search; no `mkdir` is needed.
  Each holds `status.json`, `results.json`, `results.tsv` and the hits.
- `.paperfs/`: `config.json` (settings), `log.jsonl` (errors and warnings),
  `stats.json` (requests), `jobs.json` (background queue).

## Paper directories

`<id>-metadata.json`, `<id>.bib`, `<id>-abstract.md`, `<id>-manifest.json` and
`<id>.pdf` are the files of a paper; every name starts with its S2 paper ID, so
`cp collections/x/*/*.bib dir/` never collides. `attachments/` holds the
reader's files. An entry `<id> - <title>` in a list is the same paper as
`papers/<id>/`; lookup reads only the ID. `references`, `cited-by` and `authors`
in an entry are links: `grep -r` stops at them. Do not use `grep -R` or
`rg -L`: they follow links through the citation graph.

## Gestures

- `mkdir collections/<name>`: create a collection.
- `mkdir collections/<name>/<ref>`: set the label of that directory.
- `mv <entry> collections/<view>/`, `ln -s <path> collections/<view>/`: classify.
- `cp file.bib collections/<view>/`: import every entry of a BibTeX file.
- `rmdir <entry>` in `<name>/` hides it; in `-hidden/` or `-negative-sample/`
  it clears the label. Nothing under `data/papers/` is ever deleted.

## Requests

Listing and `stat` send no request, except: the first listing or entry lookup
of a query directory runs its search once; an unknown `paperid/<ref>` costs
one lookup. Reading `results.json` of a search that has not run runs it.
Leave PDFs out of text searches: `grep -r --exclude='*.pdf'`, `rg -g '!*.pdf'`.

## Not in this version

Relationship pages (`references/`, `cited-by/`), author directories, PDF
download, recommendations, Papers with Code and Hugging Face trees.

## Settings of this mount

"""


def guide(settings: Settings) -> str:
    """Return the text of ``llms.txt`` with the settings in effect."""
    return TEXT + json.dumps(settings.flat(), indent=2) + "\n"
