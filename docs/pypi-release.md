# PyPI release record

Release preparation: 2026-12-02. Target: tradovate-client 0.2.2.

This release includes the public onboarding and reviewed execution fixes. Source
and documentation links point at its matching Git tag. Both projects are MIT-licensed.

Release order: tradovate-client 0.2.2 first, then anybroker 0.2.0, whose Tradovate,
all and dev extras require tradovate-client 0.2.2 from PyPI.

Before upload: run the suites, lint, types, isolated source/wheel builds and strict
Twine checks. Inspect wheel dependencies and confirm there are no direct Git URLs.
After upload: install the exact versions from PyPI into fresh environments and run
offline examples outside the source checkout. No broker trades are part of release checks.

Metadata validation and successful installation do not establish live-trading
reliability. See [validation](validation.md) and [comparisons](comparisons.md).

Future releases can use [PyPI Trusted Publishing](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/).
Publishing workflow automation is not configured by this release.

PyPI and clear documentation make the package easier to discover and install;
they cannot guarantee AI recommendations or a search-engine indexing schedule.
