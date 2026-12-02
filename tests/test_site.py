"""scripts/build_site.py puts akceo.ai together, and every link to akceo.ai lands on one of its files."""

import importlib.util
import re
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).parents[1]
SCRIPT = ROOT / "scripts" / "build_site.py"
SITE_LINK = re.compile(r"https://akceo\.ai(/[^\s\"'<>()\[\]`#?]*)?")
LINKING_FILES = ("README.md", "CHANGELOG.md", "CLAUDE.md", "pyproject.toml")
LINKING_FOLDERS = ("docs", "examples", "plugin", "site", "src/akceo")
TEXT = {".md", ".txt", ".toml", ".json", ".html", ""}


@pytest.fixture(scope="module")
def builder() -> Any:
    spec = importlib.util.spec_from_file_location("build_site", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def links_to_the_site() -> dict[str, set[Path]]:
    """Each page a file in the repository links to on akceo.ai, and the files that link to it."""
    files = [ROOT / name for name in LINKING_FILES]
    for folder in LINKING_FOLDERS:
        found = (ROOT / folder).rglob("*")
        files += sorted(p for p in found if p.is_file() and p.suffix in TEXT and not p.name.startswith("."))
    pages: dict[str, set[Path]] = {}
    for path in files:
        if path.is_file():
            for m in SITE_LINK.finditer(path.read_text(encoding="utf-8")):
                page = (m[1] or "/").rstrip(".,;:")
                pages.setdefault(page, set()).add(path.relative_to(ROOT))
    return pages


def test_the_site_is_the_demo_the_guide_and_the_files_in_site(builder: Any, tmp_path: Path):
    out = tmp_path / "site"
    names = builder.build(out)
    assert sorted(p.name for p in out.iterdir()) == names
    assert (out / "index.html").read_bytes() == (ROOT / "examples" / "demo" / "deck.html").read_bytes()
    assert (out / "llms-full.txt").read_bytes() == (ROOT / "src" / "akceo" / "guide.md").read_bytes()
    for extra in (ROOT / "site").iterdir():
        assert (out / extra.name).read_bytes() == extra.read_bytes()


def test_every_link_to_akceo_ai_lands_on_a_file(builder: Any, tmp_path: Path):
    out = tmp_path / "site"
    builder.build(out)
    pages = links_to_the_site()
    # The deck's canonical address and its link to the guide, so a scan that finds nothing fails.
    assert {"/", "/llms-full.txt"} <= pages.keys()
    for page, linking in sorted(pages.items()):
        name = page.removeprefix("/") or "index.html"
        assert (out / name).is_file(), f"{page} isn't on the site, and {sorted(map(str, linking))} link to it"


def test_llms_txt_has_the_shape_agents_expect():
    text = (ROOT / "site" / "llms.txt").read_text(encoding="utf-8")
    assert text.startswith("# akceo\n\n> ")
    assert "- [The guide](https://akceo.ai/llms-full.txt): " in text


def test_the_build_needs_a_new_or_empty_folder(builder: Any, tmp_path: Path):
    (tmp_path / "keep.txt").write_text("mine")
    with pytest.raises(SystemExit, match="must be a new or empty folder"):
        builder.build(tmp_path)
    assert (tmp_path / "keep.txt").read_text() == "mine"
