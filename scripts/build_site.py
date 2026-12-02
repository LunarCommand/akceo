"""Put akceo.ai together in a new folder, ready to deploy.

    python3 scripts/build_site.py OUT

The site is the committed demo build as index.html, the guide that `akceo docs --print` prints as
llms-full.txt, and the files in site/. A test keeps the demo build matching a fresh build of the
deck, so this only copies. .github/workflows/site.yml runs it and deploys the folder.
"""

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]
BUILT = {
    "index.html": ROOT / "examples" / "demo" / "deck.html",
    "llms-full.txt": ROOT / "src" / "akceo" / "guide.md",
}
EXTRAS = ROOT / "site"


def build(out: Path) -> list[str]:
    """Copy the site into out, which must be a new or empty folder. Returns the names written."""
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise SystemExit(f"{out} must be a new or empty folder")
    sources = dict(BUILT)
    for path in sorted(EXTRAS.iterdir()):
        if path.name in sources:
            raise SystemExit(f"site/{path.name} would replace the {path.name} this script writes")
        sources[path.name] = path
    out.mkdir(parents=True, exist_ok=True)
    for name, source in sources.items():
        shutil.copyfile(source, out / name)
    return sorted(sources)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 scripts/build_site.py OUT")
    out = Path(sys.argv[1])
    for name in build(out):
        print(f"wrote {out / name}")
