# Blood versions

Which versions of Blood bsoup works with. Blood is young, and a new version can break a program that worked
on the one before.

<!-- versions: written by tools/blood_versions.py -->
| Blood | Result | bsoup | Tested |
| --- | --- | --- | --- |
| 0.0.23 | Works | [`e5698db`](https://github.com/dallas-ng/bsoup/commit/e5698dbd8393c18fc0d3d158bd35ee75a5fb3843) | [2026-12-25](https://github.com/dallas-ng/bsoup/actions/runs/51794027733) |
| 0.0.22 | Works | [`3ed2ac4`](https://github.com/dallas-ng/bsoup/commit/3ed2ac45e0a18c93729f4dbcccd3db2be57acef7) | 2026-12-24, by hand |
| 0.0.21 | Works | [`3ed2ac4`](https://github.com/dallas-ng/bsoup/commit/3ed2ac45e0a18c93729f4dbcccd3db2be57acef7) | 2026-12-24, by hand |
| 0.0.20 | Works | [`3ed2ac4`](https://github.com/dallas-ng/bsoup/commit/3ed2ac45e0a18c93729f4dbcccd3db2be57acef7) | 2026-12-24, by hand |
| 0.0.19 | Works | [`3ed2ac4`](https://github.com/dallas-ng/bsoup/commit/3ed2ac45e0a18c93729f4dbcccd3db2be57acef7) | 2026-12-24, by hand |
<!-- /versions -->

| Result | What it means |
| --- | --- |
| Works | Every check in [How bsoup is tested](testing.md) passes on this version |
| **Fails** | At least one check fails. The date links to the run, which says which |
| Pending | The version is out, and hasn't been tested yet |

The "bsoup" column has the commit that was tested, which can be newer than the last release. A result isn't
tested again when bsoup changes.

## How a version gets here

Every day, [a workflow on GitHub](https://github.com/dallas-ng/bsoup/actions/workflows/blood.yml) looks for new
versions of Blood. It adds them here as pending, runs every check on each one, and writes down the result. The
date is that of the test. "By hand" means that it ran on a Mac, and not on GitHub.
