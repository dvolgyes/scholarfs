# scholarfs

## Development

```sh
uv sync
pre-commit install
uv run pytest -n auto --cov
```

The workflow `live.yml` runs `tests/s2live_test.py` every Monday with the repository secret `SEMANTIC_SCHOLAR_API_KEY`.

These weekly requests keep the key in use, because Semantic Scholar expires a key after two months without use.

To run the same tests locally, set the key in the environment, `.env.local` or `.env`:

```sh
SCHOLARFS_LIVE=1 uv run pytest tests/s2live_test.py
```

## Release

The `version` field in `pyproject.toml` is the single source of the version. A pushed tag `v<version>` starts the
release workflow.

```sh
uv version --bump patch
version=$(uv version --short)
git commit -am "Release $version"
git tag "v$version"
git push --atomic origin main "v$version"
```

A version is `MAJOR.MINOR.PATCH` in digits only, such as `1.4.2`. The release workflow ignores other tags and rejects
other versions.

The release workflow runs CI, checks that the tag names the package version, builds the sdist and the wheel, and creates
a GitHub release with them.

The workflow publishes to PyPI only when the repository variable `PYPI_PUBLISH` is `true`. Before that, register this
repository as a trusted publisher on PyPI, with the workflow `release.yml` and the environment `pypi`.
