import base64
import io
import re
import shutil
import zlib
from pathlib import Path

import pytest
from PIL import Image, ImageChops, ImageStat

from akceo import cli, render
from akceo.cli import main

ROOT = Path(__file__).parents[1]
DEMO = ROOT / "examples" / "demo"
EXTERNAL_REF = re.compile(r"""(src|href)=["']?(https?:|//|\.{0,2}/)|<link|@import|url\(""")
# A link out of the deck loads nothing into it, so it's allowed, as long as it opens in a new tab.
# Nor do the page's canonical address and its icon, built in as a data: URI. The external-reference
# checks run on the page with these taken out.
OUTSIDE_LINK = re.compile(r'<a href="(?:https?|mailto):[^"]*"( target="_blank" rel="noopener noreferrer")?>')
HEAD_LINK = re.compile(r'<link rel="(?:canonical" href="https?://[^"]*|icon" href="data:image/[^"]*)">')
# The page carries Mermaid packed, so the full check reads everything else in it. Mermaid itself
# holds url(#marker) references inside its SVGs and CSS keywords such as @import as strings, so,
# unpacked, it gets a narrower check of its own: nothing that would load from outside. The browser
# itself refuses any outside load, whatever a diagram or theme tries.
CSP = (
    "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; script-src 'unsafe-inline'; "
    "style-src 'unsafe-inline'; img-src data:; font-src data:\">"
)
PACKED = re.compile(r'(<script type="application/octet-stream" id="mermaid-packed">)([^<]*)(</script>)')
OUTSIDE_LOAD = re.compile(r"""(src|href)=["']?(https?:|//)|(url\(|@import\s*(url\()?)["']?(https?:|//)""")
RASTER = re.compile(r"(data:image/(?:png|jpeg|webp);base64,)([A-Za-z0-9+/=]+)")
# How far two encodes of the same picture may differ, as the mean difference per channel out of
# 255. A different picture, or the same one cropped differently, differs by far more.
ENCODER_NOISE = 2.5


def without_allowed_links(page: str) -> str:
    return HEAD_LINK.sub("", OUTSIDE_LINK.sub("", page))


def unpacked(page: str) -> str:
    """The page with Mermaid unpacked in place. The packed bytes depend on the zlib that deflated
    them, while what they unpack to doesn't."""
    return PACKED.sub(lambda m: m[1] + zlib.decompress(base64.b64decode(m[2])).decode() + m[3], page)


def without_images(page: str) -> tuple[str, list[Image.Image]]:
    """The page with its PNG, JPEG and WebP images taken out, and those images. Their encoders,
    such as zlib-ng and libwebp, can give different bytes for the same picture on another CPU."""
    images: list[Image.Image] = []
    for m in RASTER.finditer(page):
        images.append(Image.open(io.BytesIO(base64.b64decode(m[2]))))
    return RASTER.sub(r"\1", page), images


def mean_difference(a: Image.Image, b: Image.Image) -> float:
    return sum(ImageStat.Stat(ImageChops.difference(a.convert("RGBA"), b.convert("RGBA"))).mean) / 4


def test_builds_the_demo_deck_self_contained(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    out = tmp_path / "demo.html"
    assert main(["build", str(DEMO / "deck.md"), "-o", str(out)]) == 0
    assert re.fullmatch(rf"wrote {re.escape(str(out))} \(\d+ KB, 14 slides\)\n", capsys.readouterr().out)

    page = out.read_text()
    assert page.count('<section class="slide') == 14
    assert "__SLIDES__" not in page
    assert "data:image/svg+xml;base64," in page
    assert page.count(CSP) == 1
    assert page.index(CSP) < page.index("<style>")
    assert page.count('<div class="diagram bare"') == 2
    assert len(PACKED.findall(page)) == 1
    assert page.count("/*! Mermaid ") == 1
    links = OUTSIDE_LINK.findall(page)
    assert links and all(links), "every link out of the deck opens in a new tab"
    assert not EXTERNAL_REF.search(without_allowed_links(page))
    assert not OUTSIDE_LOAD.search(without_allowed_links(unpacked(page)))
    assert "Author note" not in page


def test_the_committed_demo_build_is_current(tmp_path: Path):
    out = tmp_path / "demo.html"
    assert main(["build", str(DEMO / "deck.md"), "-o", str(out)]) == 0
    committed = DEMO / "deck.html"
    stale = "examples/demo/deck.html is out of date: uv run akceo build examples/demo/deck.md"
    assert committed.is_file(), stale
    built, built_images = without_images(unpacked(out.read_text()))
    kept, kept_images = without_images(unpacked(committed.read_text()))
    # Compared without assert ==, whose diff of a page this size would swamp the message.
    if built != kept or len(built_images) != len(kept_images):
        pytest.fail(stale)
    for number, (image, kept_image) in enumerate(zip(built_images, kept_images, strict=True), 1):
        if image.size != kept_image.size or mean_difference(image, kept_image) > ENCODER_NOISE:
            pytest.fail(f"{stale} (image {number} of {len(kept_images)}, {kept_image.format}, differs)")


def test_default_output_sits_next_to_the_deck(tmp_path: Path):
    shutil.copytree(DEMO, tmp_path / "demo", ignore=shutil.ignore_patterns("*.html"))
    assert main(["build", str(tmp_path / "demo" / "deck.md")]) == 0
    assert (tmp_path / "demo" / "deck.html").is_file()


def test_theme_flag_overrides_the_deck(tmp_path: Path):
    out = tmp_path / "out.html"
    assert main(["build", str(DEMO / "deck.md"), "-o", str(out), "--theme", "paper"]) == 0
    assert "--bg: #f7f5f0;" in out.read_text()


def test_deck_paths_resolve_against_the_deck_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    (tmp_path / "talk" / "img").mkdir(parents=True)
    Image.new("RGB", (20, 20)).save(tmp_path / "talk" / "img" / "fig.png")
    shutil.copy(ROOT / "src" / "akceo" / "themes" / "paper.css", tmp_path / "talk" / "brand.css")
    (tmp_path / "talk" / "deck.md").write_text(
        "theme: brand.css\nimages: img\n---\nlayout: split\nimage: fig.png\n\n## Figure\n"
    )
    monkeypatch.chdir(tmp_path)
    assert main(["build", "talk/deck.md"]) == 0
    page = (tmp_path / "talk" / "deck.html").read_text()
    assert "data:image/png;base64," in page
    assert "--bg: #f7f5f0;" in page


def test_image_frame_setting_reaches_the_page(tmp_path: Path):
    Image.new("RGB", (20, 20)).save(tmp_path / "fig.png")
    (tmp_path / "deck.md").write_text(
        "image-frame: no\n---\nlayout: image\nimage: fig.png\n"
        "---\nlayout: image\nimage-frame: yes\nimage: fig.png\n"
    )
    assert main(["build", str(tmp_path / "deck.md")]) == 0
    page = (tmp_path / "deck.html").read_text()
    assert page.count('<img class="bare" src="data:image/png') == 1
    assert page.count('<img src="data:image/png') == 1
    assert "/*! Mermaid" not in page and "mermaid-packed" not in page and "mermaid-theme" not in page
    assert page.count(CSP) == 1


def test_a_diagram_image_file_is_inlined_into_the_page(tmp_path: Path):
    (tmp_path / "img").mkdir()
    Image.new("RGB", (40, 20)).save(tmp_path / "img" / "shot.png")
    (tmp_path / "img" / "flow.mmd").write_text('flowchart LR\n  a --> b@{ img: "shot.png", w: 40 }\n')
    (tmp_path / "deck.md").write_text("images: img\n---\nlayout: image\nimage: flow.mmd\n")
    page, _ = render.build(tmp_path / "deck.md")
    assert '<pre class="diagram-src">flowchart LR\n  a --&gt; b@{ img: "data:image/png;base64,' in page
    assert "shot.png" not in page


def test_diagram_image_errors_name_the_slide_and_the_diagram_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
):
    (tmp_path / "flow.mmd").write_text('flowchart LR\n  a --> b\n  b@{ img: "gone.png" }\n')
    deck = tmp_path / "deck.md"
    deck.write_text("---\n## One\n---\nlayout: image\nimage: flow.mmd\n")
    assert main(["build", str(deck)]) == 1
    assert capsys.readouterr().err == (
        f"akceo: {deck}:4: slide 2: {tmp_path / 'flow.mmd'}:3: image not found: {tmp_path / 'gone.png'}\n"
    )


LONG = 'flowchart LR\n  a@{ img: "gone.png" }\n' + "".join(f"  n{i} --> n{i + 1}\n" for i in range(3500))


@pytest.mark.parametrize(
    ("diagram", "message"),
    [
        # Mermaid's own error, not 'image not found' for a path the broken YAML ran together.
        (
            "flowchart LR\n  a@{ img: shot.png, label: Shot,\n      w: 40 }\n",
            ":2: bad indentation of a mapping entry",
        ),
        # Too long already, so its shape data isn't read at all.
        (
            LONG,
            f": the diagram is {len(LONG):,} characters long, over Mermaid's limit of 50,000; split it into "
            "smaller diagrams",
        ),
    ],
    ids=["yaml-error", "too-long"],
)
def test_a_diagram_is_checked_before_its_images_are_read(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], diagram: str, message: str
):
    (tmp_path / "flow.mmd").write_text(diagram)
    deck = tmp_path / "deck.md"
    deck.write_text("---\nlayout: image\nimage: flow.mmd\n")
    assert main(["check", str(deck)]) == 1
    assert capsys.readouterr().err == f"akceo: {deck}:2: slide 1: {tmp_path / 'flow.mmd'}{message}\n"


def test_image_crop_reaches_the_page(tmp_path: Path):
    Image.new("RGB", (400, 200)).save(tmp_path / "fig.png")
    (tmp_path / "deck.md").write_text("---\nlayout: image\nimage: fig.png\nimage-crop: 100, 50, 300, 150\n")
    page, _ = render.build(tmp_path / "deck.md")
    src = re.search(r'<img src="data:image/png;base64,([^"]+)"', page)
    assert src
    with Image.open(io.BytesIO(base64.b64decode(src[1]))) as im:
        assert im.size == (200, 100)


def test_crop_errors_name_the_slide(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    Image.new("RGB", (400, 200)).save(tmp_path / "fig.png")
    deck = tmp_path / "deck.md"
    deck.write_text("---\n## One\n---\nlayout: image\nimage: fig.png\nimage-crop: 0, 0, 500, 100\n")
    assert main(["build", str(deck)]) == 1
    assert capsys.readouterr().err == (
        f"akceo: {deck}:4: slide 2: the crop 0, 0, 500, 100 goes past the edge of {tmp_path / 'fig.png'}, "
        "which is 400 by 200 pixels\n"
    )


def test_diagram_frames_pick_the_colors(tmp_path: Path):
    (tmp_path / "flow.mmd").write_text("flowchart LR\n  a --> b\n")
    (tmp_path / "deck.md").write_text(
        "---\nlayout: image\nimage: flow.mmd\n---\nlayout: image\nimage-frame: no\nimage: flow.mmd\n"
    )
    assert main(["build", str(tmp_path / "deck.md")]) == 0
    page = (tmp_path / "deck.html").read_text()
    assert page.count('<div class="diagram" role="img" aria-label="" data-mermaid="default">') == 1
    assert page.count('<div class="diagram bare" role="img" aria-label="" data-mermaid="theme">') == 1
    assert page.count('<pre class="diagram-src">flowchart LR\n  a --&gt; b\n</pre>') == 2
    assert page.count("/*! Mermaid") == 1
    assert page.count('<script type="application/octet-stream" id="mermaid-packed">') == 1
    assert '<script type="application/json" id="mermaid-theme">{"theme": "base", ' in page


def test_a_theme_needs_the_link_tokens_only_for_a_deck_with_links(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
):
    tokens = ("bg", "line", "text", "muted", "strong", "accent", "accent2", "figure-bg", "figure-shadow")
    (tmp_path / "old.css").write_text(
        ":root {\n" + "".join(f"  --{t}: #000;\n" for t in (*tokens, "font", "mono", "link")) + "}\n"
    )
    deck = tmp_path / "deck.md"
    deck.write_text("theme: old.css\n---\n## A\n\n- see `[code](https://x.example)`\n")
    assert main(["build", str(deck)]) == 0
    capsys.readouterr()

    deck.write_text("theme: old.css\n---\n## A\n\n- see [the docs](https://x.example)\n")
    assert main(["build", str(deck)]) == 1
    assert capsys.readouterr().err == (
        f"akceo: {deck}:1: theme old.css doesn't set --link-hover, --link-underline, which the deck's "
        "links need\n"
    )


def test_errors_exit_1_with_a_message(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    assert main(["build", str(tmp_path / "missing.md")]) == 1
    assert capsys.readouterr().err == f"akceo: {tmp_path / 'missing.md'}: no such file\n"


def test_ctrl_c_exits_130_with_one_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
):
    # Without the KeyboardInterrupt branch in main, the interrupt escapes, and pytest would
    # stop the whole run on it; catching it here turns that into this test failing.
    def interrupted(*args: object) -> tuple[str, int]:
        raise KeyboardInterrupt

    monkeypatch.setattr(render, "build", interrupted)
    deck = tmp_path / "deck.md"
    deck.write_text("---\n## One\n")
    for command in (["build", str(deck)], ["check", str(deck)]):
        try:
            code = main(command)
        except KeyboardInterrupt:
            pytest.fail("main let Ctrl-C escape")
        assert code == 130
        assert capsys.readouterr() == ("", "akceo: interrupted\n")
    assert not (tmp_path / "deck.html").exists()


def test_image_errors_name_the_slide(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    deck = tmp_path / "deck.md"
    deck.write_text("---\n## One\n---\nlayout: split\nimage: gone.png\n\n## Two\n")
    assert main(["build", str(deck)]) == 1
    assert f"{deck}:4: slide 2: image not found: {tmp_path / 'gone.png'}" in capsys.readouterr().err


def test_diagram_errors_name_the_slide_and_the_diagram_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
):
    (tmp_path / "flow.mmd").write_text("flowchart LR\n  a --> b\n  b --> c(x]\n")
    deck = tmp_path / "deck.md"
    deck.write_text("---\n## One\n---\nlayout: image\nimage: flow.mmd\n")
    assert main(["build", str(deck)]) == 1
    assert capsys.readouterr().err == (
        f"akceo: {deck}:4: slide 2: {tmp_path / 'flow.mmd'}:3: Parse error: "
        "Expecting 'PE', 'TAGEND', 'UNICODE_TEXT', 'TEXT', 'TAGSTART', got 'SQE'\n"
    )
    assert not (tmp_path / "deck.html").exists()


def test_missing_diagram(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    deck = tmp_path / "deck.md"
    deck.write_text("---\nlayout: image\nimage: gone.mmd\n")
    assert main(["build", str(deck)]) == 1
    assert f"{deck}:2: slide 1: image not found: {tmp_path / 'gone.mmd'}" in capsys.readouterr().err


@pytest.mark.parametrize("suffix", ["png", "mmd"])
def test_a_name_too_long_for_the_system_is_not_found(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], suffix: str
):
    name = "a" * 300 + "." + suffix
    deck = tmp_path / "deck.md"
    deck.write_text(f"---\nlayout: image\nimage: {name}\n")
    assert main(["build", str(deck)]) == 1
    assert f"{deck}:2: slide 1: image not found: {tmp_path / name}" in capsys.readouterr().err


def test_check_reports_without_writing(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    shutil.copytree(DEMO, tmp_path / "demo", ignore=shutil.ignore_patterns("*.html"))
    deck = tmp_path / "demo" / "deck.md"
    assert main(["check", str(deck)]) == 0
    assert capsys.readouterr().out == f"ok: {deck} (14 slides)\n"
    assert not (tmp_path / "demo" / "deck.html").exists()

    (tmp_path / "demo" / "loop.mmd").write_text("flowchrt TD\n")
    assert main(["check", str(deck)]) == 1
    assert "loop.mmd:1: Mermaid doesn't recognise the diagram type" in capsys.readouterr().err
    assert not (tmp_path / "demo" / "deck.html").exists()


def test_site_metadata_reaches_the_page(tmp_path: Path):
    Image.new("RGB", (600, 300)).save(tmp_path / "logo.png")
    (tmp_path / "deck.md").write_text(
        'title: Akceo\ndescription: Decks "for" agents & <people>\nurl: https://akceo.ai/\nicon: logo.png\n'
        "---\n## One\n"
    )
    page, _ = render.build(tmp_path / "deck.md")
    head = page[page.index("<title>") : page.index("<style>")]
    icon = re.search(r'<link rel="icon" href="data:image/png;base64,([^"]+)">', head)
    assert icon
    with Image.open(io.BytesIO(base64.b64decode(icon[1]))) as im:
        assert im.size == (256, 128)
    described = 'content="Decks &quot;for&quot; agents &amp; &lt;people&gt;"'
    assert head.replace(icon[0], "ICON") == (
        "<title>Akceo</title>\n"
        f'<meta name="description" {described}>\n'
        f'<meta property="og:description" {described}>\n'
        '<link rel="canonical" href="https://akceo.ai/">\n'
        '<meta property="og:url" content="https://akceo.ai/">\n'
        '<meta property="og:type" content="website">\n'
        '<meta property="og:title" content="Akceo">\n'
        '<meta name="twitter:card" content="summary">\n'
        "ICON\n"
    )
    assert page.count(CSP) == 1
    assert not EXTERNAL_REF.search(without_allowed_links(page))


@pytest.mark.parametrize(
    ("config", "present", "absent"),
    [
        ("description: D\n", ['name="description"', "og:title", "twitter:card"], ["canonical", "og:url"]),
        (
            "url: https://x.example/\n",
            ["canonical", "og:title", "twitter:card"],
            ["description", "og:description"],
        ),
        ("icon: logo.svg\n", ['<link rel="icon" href="data:image/svg+xml;base64,'], ["og:", "twitter:"]),
    ],
    ids=["description", "url", "icon"],
)
def test_each_metadata_key_adds_only_its_own_tags(
    tmp_path: Path, config: str, present: list[str], absent: list[str]
):
    (tmp_path / "logo.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg"/>')
    (tmp_path / "deck.md").write_text(f"{config}---\n## One\n")
    page, _ = render.build(tmp_path / "deck.md")
    head = page[: page.index("<style>")]
    assert all(tag in head for tag in present)
    assert not any(tag in head for tag in absent)


def test_a_deck_without_metadata_keys_gets_no_extra_tags(tmp_path: Path):
    (tmp_path / "deck.md").write_text("title: T\n---\n## One\n")
    page, _ = render.build(tmp_path / "deck.md")
    assert (
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>T</title>\n<style>'
        in page
    )


def test_icon_errors_name_the_deck(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    deck = tmp_path / "deck.md"
    deck.write_text("icon: gone.png\n---\n## One\n")
    assert main(["check", str(deck)]) == 1
    assert capsys.readouterr().err == f"akceo: {deck}:1: icon: image not found: {tmp_path / 'gone.png'}\n"


def test_bad_theme_in_deck_names_the_deck(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    deck = tmp_path / "deck.md"
    deck.write_text("theme: neon\n---\n## One\n")
    assert main(["build", str(deck)]) == 1
    assert capsys.readouterr().err.startswith(f"akceo: {deck}:1: unknown theme 'neon'")


def test_themes_command(capsys: pytest.CaptureFixture[str]):
    assert main(["themes"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].startswith("midnight  ") and lines[0].endswith("(default)")
    assert lines[1].startswith("paper     ")


def test_viewer_is_written_to_the_working_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
    monkeypatch.chdir(tmp_path)
    assert main(["viewer"]) == 0
    assert capsys.readouterr().out == "wrote md-viewer.html\n"
    page = (tmp_path / "md-viewer.html").read_text()
    assert page == (ROOT / "src" / "akceo" / "assets" / "md-viewer.html").read_text()
    assert "showOpenFilePicker" in page
    assert not EXTERNAL_REF.search(page)


def test_viewer_out_may_be_a_folder_or_a_file(tmp_path: Path):
    assert main(["viewer", "-o", str(tmp_path)]) == 0
    assert (tmp_path / "md-viewer.html").is_file()
    assert main(["viewer", "-o", str(tmp_path / "notes.html")]) == 0
    assert (tmp_path / "notes.html").is_file()


GUIDE = ROOT / "src" / "akceo" / "guide.md"
SECTION = (ROOT / "src" / "akceo" / "assets" / "init-block.md").read_text()
NEXT = "next: run akceo docs --print and read the guide before writing a deck\n"


def test_docs_prints_where_the_guide_is(capsys: pytest.CaptureFixture[str]):
    assert main(["docs"]) == 0
    path = Path(capsys.readouterr().out.removesuffix("\n"))
    assert path.is_absolute() and path.read_text() == GUIDE.read_text()


def test_docs_print_prints_the_guide(capsys: pytest.CaptureFixture[str]):
    assert main(["docs", "--print"]) == 0
    assert capsys.readouterr().out == GUIDE.read_text()


def test_init_writes_both_files(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    assert main(["init", str(tmp_path)]) == 0
    assert (tmp_path / "AGENTS.md").read_text() == (tmp_path / "CLAUDE.md").read_text() == SECTION
    out = capsys.readouterr().out
    assert out == f"wrote {tmp_path / 'AGENTS.md'}\nwrote {tmp_path / 'CLAUDE.md'}\n{NEXT}"


@pytest.mark.parametrize(
    ("existing", "after"),
    [
        ("# Notes\n\nKeep it short.\n", "# Notes\n\nKeep it short.\n\n" + SECTION),
        ("# Notes", "# Notes\n\n" + SECTION),
        ("# Notes\n\n\n", "# Notes\n\n\n" + SECTION),
        ("# Notes  \n", "# Notes  \n\n" + SECTION),
        ("\n", "\n" + SECTION),
        # A file with Windows line endings keeps them, and the section takes them too.
        (
            "# Notes\r\n\r\nKeep it short.\r\n",
            ("# Notes\n\nKeep it short.\n\n" + SECTION).replace("\n", "\r\n"),
        ),
    ],
)
def test_init_appends_to_a_file_that_exists(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], existing: str, after: str
):
    (tmp_path / "CLAUDE.md").write_bytes(existing.encode())
    assert main(["init", str(tmp_path)]) == 0
    assert (tmp_path / "CLAUDE.md").read_bytes() == after.encode()
    assert f"added the akceo section to {tmp_path / 'CLAUDE.md'}\n" in capsys.readouterr().out


def test_init_again_changes_nothing(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    (tmp_path / "CLAUDE.md").write_text("# Notes\n")
    main(["init", str(tmp_path)])
    before = {path.name: path.read_text() for path in tmp_path.iterdir()}
    capsys.readouterr()
    assert main(["init", str(tmp_path)]) == 0
    assert {path.name: path.read_text() for path in tmp_path.iterdir()} == before
    assert capsys.readouterr().out == (
        f"{tmp_path / 'AGENTS.md'} already has the akceo section\n"
        f"{tmp_path / 'CLAUDE.md'} already has the akceo section\n{NEXT}"
    )


def test_init_dry_run_changes_nothing(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    (tmp_path / "CLAUDE.md").write_text("# Notes\n")
    assert main(["init", "--dry-run", str(tmp_path)]) == 0
    assert [path.name for path in tmp_path.iterdir()] == ["CLAUDE.md"]
    assert (tmp_path / "CLAUDE.md").read_text() == "# Notes\n"
    assert capsys.readouterr().out == (
        f"would write {tmp_path / 'AGENTS.md'}\n"
        f"would add the akceo section to {tmp_path / 'CLAUDE.md'}\n{NEXT}"
    )


def test_init_defaults_to_the_working_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
    monkeypatch.chdir(tmp_path)
    assert main(["init"]) == 0
    assert capsys.readouterr().out == f"wrote AGENTS.md\nwrote CLAUDE.md\n{NEXT}"


@pytest.mark.parametrize("name", ["decks", "x" * 300])
def test_init_needs_a_folder(tmp_path: Path, capsys: pytest.CaptureFixture[str], name: str):
    # Path.is_dir() raises for a name too long on Python 3.12 and 3.13, which was a traceback.
    assert main(["init", str(tmp_path / name)]) == 1
    assert capsys.readouterr().err == f"akceo: {tmp_path / name}: not a folder\n"


def test_the_section_ends_with_the_marker_init_looks_for():
    # Last, so a write cut off partway leaves no marker, and the next run adds the section again.
    assert SECTION.count(cli.INIT_MARKER) == 1
    assert SECTION.endswith(cli.INIT_MARKER + "\n")


def test_init_reads_both_files_before_writing_either(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    (tmp_path / "CLAUDE.md").write_bytes("caf\xe9\n".encode("latin-1"))
    assert main(["init", str(tmp_path)]) == 1
    assert [path.name for path in tmp_path.iterdir()] == ["CLAUDE.md"]
    assert capsys.readouterr().err == (
        f"akceo: {tmp_path / 'CLAUDE.md'}:1: not valid UTF-8 text; save the file as UTF-8\n"
    )


@pytest.mark.parametrize("target", ["../outside/notes.md", "../outside/missing.md"])
def test_init_leaves_a_link_out_of_the_folder_alone(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], target: str
):
    (tmp_path / "outside").mkdir()
    (tmp_path / "outside" / "notes.md").write_text("# Mine\n")
    (tmp_path / "decks").mkdir()
    (tmp_path / "decks" / "CLAUDE.md").symlink_to(target)
    assert main(["init", str(tmp_path / "decks")]) == 1
    assert sorted(path.name for path in (tmp_path / "outside").iterdir()) == ["notes.md"]
    assert (tmp_path / "outside" / "notes.md").read_text() == "# Mine\n"
    assert [path.name for path in (tmp_path / "decks").iterdir()] == ["CLAUDE.md"]
    err = capsys.readouterr().err
    assert err.startswith(f"akceo: {tmp_path / 'decks' / 'CLAUDE.md'} links to ")
    assert err.endswith(f", outside {tmp_path / 'decks'}; akceo init writes only inside it\n")


def test_init_refuses_a_link_to_nothing(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    (tmp_path / "CLAUDE.md").symlink_to("notes/CLAUDE.md")
    assert main(["init", str(tmp_path)]) == 1
    assert [path.name for path in tmp_path.iterdir()] == ["CLAUDE.md"]
    assert capsys.readouterr().err.endswith("notes/CLAUDE.md, which doesn't exist\n")


@pytest.mark.parametrize(
    ("agents", "dry_run", "verb"),
    [
        ("# Agents\n", False, "added the akceo section to"),
        ("# Agents\n", True, "would add the akceo section to"),
        # CLAUDE.md links to an AGENTS.md that doesn't exist yet, and the run creates it.
        (None, False, "wrote"),
        (None, True, "would write"),
    ],
)
def test_init_adds_the_section_once_to_two_names_for_one_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], agents: str | None, dry_run: bool, verb: str
):
    if agents is not None:
        (tmp_path / "AGENTS.md").write_text(agents)
    (tmp_path / "CLAUDE.md").symlink_to("AGENTS.md")
    assert main(["init", *(["--dry-run"] if dry_run else []), str(tmp_path)]) == 0
    assert capsys.readouterr().out == (
        f"{verb} {tmp_path / 'AGENTS.md'}\n"
        f"{tmp_path / 'CLAUDE.md'} is the same file as {tmp_path / 'AGENTS.md'}\n{NEXT}"
    )
    if not dry_run:
        assert (tmp_path / "AGENTS.md").read_text() == (agents + "\n" if agents else "") + SECTION


def test_packaged_assets_contain_no_raw_control_characters():
    # A raw NUL in a JavaScript regex is turned into U+FFFD by the HTML parser, which makes the whole
    # viewer script a syntax error while every Python test still passes. Escapes must stay as text.
    package = ROOT / "src" / "akceo"
    paths = [p for p in (*package.rglob("assets/**/*"), *package.glob("themes/*.css")) if p.is_file()]
    assert package / "assets" / "vendor" / "mermaid" / "mermaid.min.js" in paths
    assert len(paths) >= 12
    for path in paths:
        text = path.read_text(encoding="utf-8")
        bad = {hex(ord(c)) for c in text if (ord(c) < 32 and c not in "\n\t") or 0xE000 <= ord(c) <= 0xF8FF}
        assert not bad, f"{path.name}: {sorted(bad)}"
