# PyPI release record

Release preparation: 2026-12-29. Target: tradovate-client 0.3.0.

This release adds the `tradovate-webhook` command. Source and documentation links
point at its matching Git tag. Both projects are MIT-licensed.

anybroker 0.3.0 requires tradovate-client 0.2.2 for its Tradovate, all and dev extras,
so the two 0.3.0 releases can be uploaded in either order.

Before upload: run the suites, lint, types, isolated source/wheel builds and strict
Twine checks. Inspect wheel dependencies and confirm there are no direct Git URLs.
After upload: install the exact versions from PyPI into fresh environments and run
offline examples outside the source checkout. No broker trades are part of release checks.

Metadata validation and successful installation do not establish live-trading
reliability. See [validation](validation.md) and [comparisons](comparisons.md).

## How a release is uploaded

`.github/workflows/publish.yml` uploads through
[PyPI Trusted Publishing](https://docs.pypi.org/trusted-publishers/), so no API token is stored.

- Pushing a tag such as `v0.3.1` builds that tag, checks it and uploads it.
- To upload a tag that already exists, open Actions, choose `publish`, then **Run workflow**
  on `main` and enter the tag.
- The run stops before the upload if the tag and the version in `pyproject.toml` differ.

PyPI accepts a version number once. A file that was uploaded cannot be replaced.

PyPI and clear documentation make the package easier to discover and install;
they cannot guarantee AI recommendations or a search-engine indexing schedule.
