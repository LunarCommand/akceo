# Releasing Akceo

Pushing a version tag, such as `v0.1.0`, runs `.github/workflows/release.yml`. It tests the
package, builds it, publishes it to PyPI as `akceo`, creates a GitHub Release whose notes are
that version's section of `CHANGELOG.md`, and deploys the site, <https://akceo.ai/>.

## One-time setup

1. **PyPI trusted publisher.** On PyPI, add a trusted publisher for the project `akceo`. Before the
   first release the project doesn't exist yet, so add it as a *pending* publisher under your
   account's publishing settings. Use these values:

   | Field | Value |
   | --- | --- |
   | Owner | `LunarCommand` |
   | Repository | `akceo` |
   | Workflow | `release.yml` |
   | Environment | `pypi` |

   PyPI then trusts that workflow, so no API token is stored in GitHub.

2. **GitHub environment.** In the repository settings, create an environment named `pypi`. Adding
   yourself as a required reviewer is optional; it makes every publish wait for your approval.

3. **Cloudflare Pages.** The site is the Cloudflare Pages project `akceo`, made with Direct
   Upload, with `main` as its production branch and `akceo.ai` and `www.akceo.ai` as custom
   domains. In the repository settings, add two secrets: `CF_API_TOKEN`, an API token that can
   edit Cloudflare Pages, and `CF_ACCOUNT_ID`. `.github/workflows/site.yml` deploys with them.

## Release steps

1. **Bring the changelog up to date.** Every change since the last release that a user would
   notice belongs in the `Unreleased` section of `CHANGELOG.md`. Compare with
   `git log --oneline <last tag>..main`.

2. **Check the docs.** For each change in the release, search the docs for the old wording, file
   names and option descriptions, and update them: `README.md`, `docs/syntax.md`,
   `docs/how-it-works.md`, `docs/speaker-notes.md`, `docs/agent/`, the plugin's skill
   (`plugin/skills/deck/SKILL.md`), `CLAUDE.md` and the `--help` text in `src/akceo/cli.py`.

3. **Set the version and date**, on a branch, in one commit:
   - `pyproject.toml`: `version = "0.2.0"`. `akceo --version` reads it from the installed
     package.
   - `plugin/.claude-plugin/plugin.json`: `"version": "0.2.0"`, the same. Claude Code offers
     users the plugin again only when this changes, so a changed skill reaches them with the
     release. A test fails while the two differ.
   - `CHANGELOG.md`: rename `## [Unreleased]` to `## [0.2.0] - YYYY-MM-DD` with the date you'll tag
     on, and add a new empty `## [Unreleased]` above it.
   - Run `uv lock`, so `uv.lock` records the new version.
   - Run `uv run python scripts/build_guide.py`, so the guide for agents names the new
     version.

4. **Review what's about to ship.** Before merging, look at the full change since the last
   release (`git diff <last tag>..HEAD`) next to the new changelog section. Then merge to `main`.

5. **Tag and push**, from the merged `main`:

   ```sh
   git checkout main && git pull
   git tag -s -m "akceo 0.2.0" v0.2.0
   git push origin v0.2.0
   ```

   The tag must match the version in `pyproject.toml`. If the changelog date isn't today, fix it
   before tagging. `-s` signs the tag with your key, so GitHub shows it as Verified, and a signed
   tag needs the message that `-m` gives it.

6. **The workflow does the rest:**
   - checks that the tag matches `pyproject.toml` and that `CHANGELOG.md` has a section for it,
     dated within a day of the tag
   - runs ruff, pyright and pytest
   - builds the sdist and the wheel
   - publishes both to PyPI, waiting for approval if the `pypi` environment requires it
   - creates the GitHub Release with the changelog section as its notes and the files attached
   - deploys akceo.ai from the tagged commit: the demo, the guide as `llms-full.txt`, and the
     files in `site/`

## Checking a release

- PyPI: <https://pypi.org/project/akceo/>
- GitHub: the repository's Releases page
- The site: <https://akceo.ai/> shows the demo, and <https://akceo.ai/llms-full.txt> names the
  new version near the top
- A clean install: `uv tool install akceo==0.2.0`, then `akceo --version` and a build of
  `examples/demo/deck.md`
- The plugin: in a Claude Code session with the marketplace added from GitHub, run
  `/plugin marketplace update akceo`, and `/plugin` lists `akceo` at the new version

## Versions

Akceo follows semantic versioning. While the version is below 1.0, a minor release (0.x.0) may
change the deck format or the command line; a patch release (0.1.x) only fixes bugs.

## Troubleshooting

**The workflow didn't start.** The tag has to match `v[0-9]*.[0-9]*.[0-9]*` and be pushed to
GitHub. A tag created only locally does nothing.

**"tag … doesn't match version …".** The tag and `pyproject.toml` disagree. Delete the tag
(`git tag -d v0.2.0 && git push origin :refs/tags/v0.2.0`), fix the version on `main`, and tag
again.

**"CHANGELOG.md has no '## [0.2.0] - YYYY-MM-DD' heading".** Step 3 was missed, or the heading
isn't exactly that form. Same fix as above.

**"the 0.2.0 heading is dated …; date it the day you tag".** The changelog date has to be the
release day, give or take one day for time zones. Fix the date on `main`, delete the tag and tag
again.

**The publish step fails.** Check that the PyPI trusted publisher's owner, repository, workflow file
and environment exactly match the values in the setup table, and that the `pypi` environment exists.

**The site job fails.** The package is already on PyPI, so don't tag again. Fix the cause,
often the `CF_API_TOKEN` or `CF_ACCOUNT_ID` secret, then re-run the failed job from the
workflow run's page. To deploy a release to the site again later, run the Site workflow by hand
and choose the release's tag.

**A version was published with a mistake.** PyPI never lets a version number be used twice, even
after deleting it. Fix the mistake and release the next patch version. If needed, yank the bad one
on PyPI, which hides it from new installs without breaking pinned ones.
