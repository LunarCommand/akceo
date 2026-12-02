# How Akceo works

This document explains Akceo at three levels. Read as far as you need.

1. [In plain terms](#in-plain-terms): what Akceo is and why you might use it.
2. [The user's experience](#the-users-experience): what it's like to write, build and present a
   deck.
3. [Under the hood](#under-the-hood): how the code turns Markdown into a deck.

The exact file format is in [syntax.md](syntax.md), and the notes setup is in
[speaker-notes.md](speaker-notes.md).

---

## In plain terms

Akceo turns a text outline into a slide deck.

You write your slides as plain text, with a few simple marks for headings, lists and emphasis.
Akceo reads that text and produces one file that is the whole presentation. Double-click the
file and it opens in a web browser, ready to present.

```mermaid
flowchart LR
    outline["Your outline<br/>(a text file)"] --> akceo(["Akceo"])
    look["A look<br/>(a theme)"] --> akceo
    pictures["Your pictures"] --> akceo
    akceo --> deck["One presentation file<br/>(opens in any browser)"]
```

**Why work this way?**

- **You write, Akceo designs.** There are no boxes to drag or fonts to match. Every slide
  follows the same layout rules, so the deck looks consistent without effort.
- **One file, no surprises.** Pictures are packed inside the file. It works offline and on any
  computer, and nothing goes missing when you email it.
- **Change the look in one step.** The same outline can be rebuilt in a dark or light theme, or
  in your own brand colors.
- **Text is easy to keep.** A plain-text deck can be versioned, compared, reused and reviewed
  like any other document.
- **Private notes.** Your speaker notes open in a separate tab that the audience never sees.

**Who it's for:** people who present often and would rather write than lay out slides. Think
engineers, founders, and anyone giving a design review or a pitch.

**What it isn't:** a drawing tool. Akceo has six fixed layouts, and that restraint is the point.
If a slide needs free-form design, make that one image in another tool and drop it into a
`split` slide.

---

## The user's experience

### The whole journey

```mermaid
journey
    title Making and giving a talk with Akceo
    section Write
      Outline slides in deck.md: 5: Presenter
      Add images and pick a theme: 4: Presenter
      Write speaker notes: 4: Presenter
    section Build
      Run akceo build: 5: Presenter
      Fix any error it names: 3: Presenter
    section Rehearse
      Open deck.html and click through: 5: Presenter
      Edit, rebuild, refresh: 4: Presenter
    section Present
      Open notes beside the deck: 4: Presenter
      Share the deck tab in the call: 5: Presenter, Audience
```

### Writing

A deck is one Markdown file. A short config block at the top sets the title and theme. Then each
slide follows a `---` line, and a few header lines choose its layout:

```markdown
title: Q3 Review
theme: midnight

---

layout: title
kicker: Q3 review

# Shipping faster

---

kicker: The problem

## Builds take too long

- **Full rebuilds** on every change.
- CI queues back up at ==peak hours==.
```

There are six layouts: `title`, `bullets`, `split` (image beside text), `steps`, `table` and
`image` (an image on its own, with an optional heading and caption).
The inline marks are small: bold, a strong color, an accent color, dimmed asides, code and
links.

### Building

```sh
akceo build deck.md
```

It prints the output file, its size and the slide count:

```text
wrote deck.html (12 KB, 7 slides)
```

If the deck has warnings, it prints each one first and adds their count, as in
`(12 KB, 7 slides, 2 warnings)`.

If something is wrong, the build stops and says exactly where, instead of producing a broken
deck:

```text
akceo: deck.md:14: slide 3: the steps layout needs a 1. list
```

The message gives the file, the line, the slide number and what to change. Typos in keys, a key
on the wrong layout, a missing image and content a layout can't show are all caught this way.

### The edit loop

```mermaid
flowchart LR
    edit["Edit deck.md"] --> build["akceo build deck.md"]
    build -->|"error at file:line"| edit
    build -->|"wrote deck.html"| refresh["Refresh the browser tab"]
    refresh --> edit
```

### Presenting

Open `deck.html` in a browser.

| Action | Keys |
| --- | --- |
| Next slide | `→`, `Space`, `PageDown`, or click the right half |
| Previous slide | `←`, `PageUp`, or click the left half |
| First or last slide | `Home`, `End` |
| Full screen | `F` |

A thin progress bar runs along the bottom, with a slide counter in the corner. Selecting text
doesn't change slides, so you can copy from a slide mid-talk, and a click on a link follows the
link without changing the slide.

The address bar shows the current slide as `#N`. A link to `deck.html#4` opens slide 4, and a
reload after a rebuild brings you back to the slide you were on.

### Presenting with private notes

Your notes live in a Markdown file. You read them in `md-viewer.html`, a small page that
`akceo viewer` writes out. Put the deck and the viewer side by side in one Chrome window, and
share only the deck tab in your call. When you save the notes file, the viewer updates by itself.
[speaker-notes.md](speaker-notes.md) walks through the setup.

```mermaid
sequenceDiagram
    actor P as Presenter
    participant D as Deck tab
    participant V as Viewer tab
    participant M as Meet or Zoom
    actor A as Audience
    P->>D: open deck.html
    P->>V: open md-viewer.html, then the notes file
    P->>M: share the deck tab only
    M->>A: the slides, nothing else
    loop during the talk
        P->>D: arrow keys
        P->>V: glance at notes, scroll
    end
```

---

## Under the hood

### Design goals

- **Self-contained output.** The built page loads nothing from outside it. CSS, JavaScript and
  images are all inside it. Links out of the deck, and the deck's own address in its head tags,
  name a URL but load nothing.
- **Everything ships with it.** Two runtime dependencies: Pillow, for shrinking images, and
  mini-racer, a V8 engine that runs Mermaid's parser to check diagrams. A copy of Mermaid is
  vendored in `assets/vendor/mermaid/`. Nothing needs installing outside Python. The page uses
  plain JavaScript with no framework, plus Mermaid when the deck has a diagram.
- **Fail loudly and precisely.** Input is checked before anything is written. Every error names
  the file it's about, and errors in the deck also give the line and slide. Each also has a code
  that never changes, which `check --json` reports, so an agent can act on it.
- **Content and look are separate.** The deck says what's on each slide; the theme alone decides
  colors and fonts.

### Modules

```mermaid
flowchart TD
    cli["cli.py<br/>akceo build / check / themes / viewer / docs / init"] --> render["render.py<br/>build()"]
    cli --> report["report.py<br/>check()"]
    report --> render
    cli --> lint["lint.py<br/>find()"]
    report --> lint
    lint --> parse
    render --> parse["parse.py<br/>load(), validation"]
    parse --> files["files.py<br/>read_text()"]
    render --> themes["themes.py<br/>load(), token check"]
    themes --> files
    render --> images["images.py<br/>data_uri()"]
    render --> dimages["diagram_images.py<br/>inline()"]
    dimages --> images
    dimages --> parse
    dimages --> shape["shape_data.py<br/>blocks()"]
    render --> mermaid["mermaid.py<br/>Checker, config(), notice(), packed()"]
    dimages --> mermaid
    mermaid --> shape
    mermaid --> vendor[["assets/vendor/mermaid/<br/>mermaid.min.js · notices"]]
    render --> assets[["assets/<br/>page.html · base.css · deck.js · diagrams.js"]]
    themes --> builtin[["themes/<br/>midnight.css · paper.css"]]
    cli --> viewer[["assets/md-viewer.html"]]
    cli --> guide[["guide.md · assets/init-block.md"]]
    parse -.->|raises| err["errors.py<br/>DeckError"]
    themes -.->|raises| err
    images -.->|raises| err
    dimages -.->|raises| err
    mermaid -.->|raises| err
    files -.->|raises| err
```

| Module | Job |
| --- | --- |
| `cli.py` | Parses arguments, runs a command, writes the output, turns `DeckError` into a message and exit code 1, and Ctrl-C into exit code 130. `check` runs the build and writes nothing, and `check --json` prints what `report.py` returns, an error included. Both `check` and `build` print the deck's warnings from `lint.py`. `docs` prints the guide for agents, and `init` points to it from a folder's `AGENTS.md` and `CLAUDE.md`. |
| `report.py` | Runs the checks and returns the result as data, with the error's code and where it is, or the warnings: what `check --json` prints |
| `lint.py` | Gives the warnings for a parsed deck: what builds but probably isn't what the author meant. The parser finds the stray lines, such as Markdown akceo doesn't read, and keeps them on each slide, so a layout error that one causes can give the reason too; `lint.py` adds the warnings about whole slides |
| `render.py` | Runs the build: loads the deck and theme, embeds images, checks diagrams, renders each slide, fills the page template |
| `parse.py` | Turns Markdown into a validated `Deck`. All input rules live here, except those that need the image itself, such as a crop past its edge, which `images.py` checks. |
| `themes.py` | Finds a theme by name or path, checks that it sets every token, and reads the token values that Mermaid diagrams use |
| `images.py` | Turns an image file into a `data:` URI, cropping and shrinking raster images |
| `diagram_images.py` | Puts each image file that Mermaid reads in a node's `img:` into the diagram as a `data:` URI, through `images.py`, before the check |
| `shape_data.py` | Reads the `@{…}` shape data in a diagram the way Mermaid does, keeping where each value is, so the inlining can replace a value in place and the check can name its line |
| `mermaid.py` | Checks each `.mmd` diagram with Mermaid's parser in V8 and reports each node's image as Mermaid reads it, builds the theme's Mermaid config, and packs the vendored script for the page, with its license notices |
| `files.py` | Checks for and reads user files, turning read and decode failures into `DeckError` |
| `errors.py` | `DeckError`, the one exception type the CLI reports to the user. It carries a code from `CODES` and the places it's about, from the outside in, such as a slide and then a line in that slide's diagram. The warnings' codes, `WARNING_CODES`, live here too |

### The build pipeline

```mermaid
sequenceDiagram
    participant CLI as cli.py
    participant R as render.build
    participant P as parse.load
    participant T as themes.load
    participant I as images.data_uri
    participant D as diagram_images.inline
    participant M as mermaid.Checker
    participant L as lint.find
    CLI->>R: deck path, optional --theme
    R->>P: read and parse deck.md
    P-->>R: Deck (config + slides)
    R->>T: theme from --theme, else the deck's theme:, else midnight
    T-->>R: theme CSS
    loop each split or image slide with an image: line
        alt a .mmd diagram
            R->>M: diagram source
            M-->>R: each node's image, or DeckError with the diagram's line
            R->>D: diagram source and its nodes' images
            D->>I: each img: file, with its crop and size
            I-->>D: data URI
            D-->>R: source with the files inlined, or DeckError with the diagram's line
            R->>M: inlined source and the images in it
            M-->>R: ok, or DeckError with the diagram's line
        else any other image
            R->>I: image path, image-max, image-crop
            I-->>R: data URI
        end
    end
    Note over R: a slide with no image: line gets a dashed placeholder instead
    R->>R: render slides, fill page.html, add Mermaid if a slide has a diagram
    R-->>CLI: HTML, the parsed Deck
    CLI->>L: the parsed Deck
    L-->>CLI: warnings
    CLI->>CLI: write deck.html, print the warnings, then the summary
```

### Parsing

Parsing runs in stages, each working on the output of the one before:

```mermaid
flowchart LR
    text["deck.md text"] --> chunks["Split on --- lines<br/>(keeps line numbers)"]
    chunks --> config["First chunk:<br/>config block"]
    chunks --> slides["Each other chunk:<br/>a slide"]
    slides --> header["Header lines<br/>key: value"]
    slides --> body["Body lines"]
    body --> logical["Drop // notes, then join continuations<br/>(2-space indent, trailing \),<br/>keeping each line's number"]
    logical --> blocks["Group into blocks<br/>h1 h2 phase ul ol lead table note para"]
    header --> check{"Validate against<br/>the layout's contract"}
    blocks --> check
    check -->|ok| slide["Slide"]
    check -->|fail| error["DeckError<br/>file:line: slide N: …"]
```

Each layout has a contract, set in data at the top of `parse.py`:

- the header keys it accepts (`LAYOUT_KEYS`)
- the blocks it renders, and whether each may repeat (`LAYOUT_BLOCKS`)
- the blocks it requires (`REQUIRED_BLOCKS`)

Anything outside the contract is an error rather than something silently dropped.

The parsed result is a small, immutable data model:

```mermaid
classDiagram
    class Deck {
        path: Path
        config: dict
        slides: tuple~Slide~
        config_lines: dict
        title()
        framed(slide)
        has_links()
    }
    class Slide {
        number: int
        line: int
        meta: dict
        blocks: tuple~Block~
        stray: dict
        layout()
        first(kind)
        flag(key)
    }
    class Block {
        kind: str
        text: str
        body: str
        items: tuple
        rows: tuple
        line: int
    }
    Deck "1" --> "many" Slide
    Slide "1" --> "many" Block
```

### Rendering

`render_slide` writes one `<section class="slide">` per slide, choosing markup by layout. Inline
text goes through `inline()` in a fixed order. This order is why markup inside backticks stays
literal and why raw HTML is always escaped:

1. Set aside `` `code` `` spans, so nothing else touches them.
2. Set aside `[text](url)` links.
3. Escape HTML (`&`, `<`, `>`).
4. Apply `***strong***`, `**bold**`, `==accent==` and `((dim))`.
5. Put the code spans back, escaped.
6. Put each link back as an `<a>`, its text marked up on its own, so no mark runs across a
   link's edge. A link out of the deck gets `target="_blank" rel="noopener noreferrer"`; a link
   to a slide doesn't.
7. Turn hard line breaks into `<br>`.

The page comes from `assets/page.html`, which has six placeholders filled in one pass: title,
head tags, styles, slides, script and diagram scripts. The head tags come from the
`description`, `url` and `icon` config keys, and are empty without them. The diagram scripts
are empty unless a slide has a diagram. Filling them in one pass means slide text that happens to contain a
placeholder name is never replaced.

### Themes

```mermaid
flowchart LR
    base["base.css<br/>layout rules,<br/>colors via var(--token)"] --> pagestyle["The page's style block"]
    theme["theme CSS<br/>sets --bg, --accent, …<br/>may override rules"] --> pagestyle
    pagestyle --> page["deck.html"]
```

`base.css` holds only layout. Every color and font in it comes from a CSS custom property, such
as `var(--accent)`. A theme is a CSS file that sets those properties. It's added after
`base.css`, so it can also override any layout rule. `themes.load` rejects a theme that leaves
out a token, or that contains `</style`, which would end the style block early. The token list
is in [syntax.md](syntax.md#themes).

### Images

```mermaid
flowchart TD
    start["image: file on a split or image slide"] --> exists{"File exists?"}
    exists -->|no| e1["DeckError: image not found"]
    exists -->|yes| mmd{".mmd?"}
    mmd -->|yes| read["Parse with Mermaid in V8,<br/>reading each node's image"]
    read -->|"syntax error"| e3["DeckError with the<br/>diagram's line"]
    read --> inline["Inline each img: file<br/>through the same steps"]
    inline -->|"missing, a bad option,<br/>or not found in the text"| e6["DeckError with the<br/>diagram's line or node"]
    inline --> check["Check the inlined source"]
    check -->|"an outside link or load"| e7["DeckError with the<br/>diagram's line or node"]
    check -->|ok| src["Escaped source in a<br/>div for the page to draw"]
    mmd -->|no| svg{"SVG?"}
    svg -->|"yes, no crop"| raw["Embed the bytes unchanged"]
    svg -->|"yes, with a crop"| e5["DeckError: can't crop an SVG"]
    svg -->|no| fmt{"PNG, JPEG or WebP?"}
    fmt -->|no| e2["DeckError: unsupported format"]
    fmt -->|yes| upright["Rotate upright from EXIF"]
    upright --> crop{"image-crop?"}
    crop -->|"past the edge"| e4["DeckError giving the<br/>image's size"]
    crop -->|inside| cut["Crop"]
    crop -->|none| shrink["Shrink to image-max,<br/>never enlarge"]
    cut --> shrink
    shrink --> save["Re-save in the same format<br/>(JPEG and WebP at quality 90)"]
    raw --> uri["base64 data: URI in the img src"]
    save --> uri
```

A step Pillow can't complete, such as reading damaged EXIF data, stops the build with "can't
process image" and Pillow's reason.

Images are processed on every build, so replacing an image file and rebuilding just works.

### Diagrams

A `.mmd` diagram is checked at build time and drawn in the browser.

The check loads `mermaid.min.js` into V8 through mini-racer and calls Mermaid's own `parse()`.
V8 runs in a child process (`python -m akceo.mermaid`) that answers one diagram per line of JSON.
mini-racer can't interrupt JavaScript that runs after an `await`, and `parse()` is async, so a
diagram that sent Mermaid into a loop would otherwise hang the build. The child is killed when a
diagram takes over 10 seconds, on Ctrl-C, and when the build ends. Mermaid expects a browser, so `assets/mermaid-shims.js` is loaded first. It stands in for the
things `parse()` touches: DOMPurify's hooks, `TextEncoder`, `structuredClone` and `URL`. Mermaid
drops front matter, `%%{init}%%` lines, `%%` comments and leading blank lines before parsing,
so the line in its errors counts without them. `mermaid.py` repeats those steps, keeping each
character's original line, to report the line in the file. A YAML error, from front matter or
`@{…}` shape data, counts lines within that snippet instead. The check finds the snippet by parsing
the front matter, and then each `@{…}` block, on its own, and adds the snippet's line.

The diagram is parsed twice. The first parse is of the file as written. A syntax error stops the
build there, with Mermaid's message. Otherwise the worker also returns each flowchart node's
`img`, `w` and `h` as Mermaid read them. Then `diagram_images.py` replaces each of those images
that is a file path with the file's `data:` URI, read and shrunk by `images.data_uri` like a
slide's image. The path resolves against the diagram's folder, options after its `#` crop or
size it, and Mermaid's `w` and `h` give the size. The URI has no line breaks, and a value that
spanned lines is followed by as many, so every line keeps its number and Mermaid's errors still
point at the file. The page gets this inlined source, and the second parse checks it.

To replace a value, the inlining has to find it in the text. `shape_data.py` reads `@{…}` shape
data following the rules of Mermaid's flowchart lexer, in one pass over the diagram with front
matter, directives and comments blanked. It skips what the lexer reads as text: strings, edge
text such as `-- text -->`, and `accTitle` and `accDescr`. A block ends at the first `}` outside
double quotes, and the lexer turns a line break inside those quotes into `<br/>`. The inside is
YAML: a flow mapping on one line, or a block mapping when a line break is left, where a value
can run on, sit on the next line or be a `|` or `>` block. Only values Mermaid read as an image
are replaced, so shape data written as text in another diagram type is left alone too. An image
Mermaid read that the reader can't find stops the build, naming the node, instead of reaching
the page as a broken image. The tests hold the reader to what Mermaid itself reads for the same
shape data.

Before parsing, a diagram longer than Mermaid's `maxTextSize` stops the build: `parse()` doesn't
enforce that limit, but drawing does. The message lists how much each inlined image uses. After
parsing, the whole source is scanned for links and
loads that leave the deck (see [syntax.md](syntax.md#mermaid-diagrams)). Only `#` anchors and
`data:` URIs pass. Image nodes are checked from Mermaid's own reading: by then each node's `img`
must be a `data:` URI.

The scan is there for the message. What keeps the page self-contained is the
Content-Security-Policy in `page.html`, which lets the page run only its own inline scripts and
styles and load only `data:` images and fonts. Mermaid fetches label images while it draws, so
nothing done to the SVG afterwards could stop that load; the policy does. `diagrams.js` also
drops any link to outside the deck from the drawn SVG, so a click can't leave it.

The page gets the vendored Mermaid deflated and base64-encoded, which is under half its size,
then the theme's Mermaid config as JSON, then `diagrams.js` under a comment that carries
Mermaid's license and the notices of every package it bundles. That script unpacks Mermaid with
the browser's `DecompressionStream` and runs it as an inline script, which the
Content-Security-Policy allows, so the page still works opened straight from disk. It then waits
for the fonts to load and draws the diagrams one at a time. Each one is drawn with
the theme config if it has no frame, or Mermaid's defaults if it has one. The SVG replaces the
source, sized from its `viewBox` so the same CSS that fits an `<img>` to its frame fits the
diagram. A diagram that Mermaid can't draw, or any other error while drawing, shows the message
in place of that diagram, and the rest still draw.

`assets/vendor/mermaid/README.md` covers how the vendored copy is updated.

### Errors

Every problem the user can fix is a `DeckError`, with a message in one of these forms:

```text
deck.md:14: slide 3: the steps layout needs a 1. list
deck.md:2: unknown config key 'diagrams' (expected one of: title, description, url, icon, theme, images, image-frame)
theme brand.css doesn't set: --figure-bg
```

`cli.main` catches `DeckError`, prints `akceo: <message>` to stderr and exits with code 1.
`check --json` puts the error in the JSON it prints instead, and also exits with code 1. Ctrl-C
prints `akceo: interrupted` and exits with code 130. Anything else is a bug in Akceo, and it
shows a normal Python traceback.

### The page at runtime

`deck.js` is small. It shows one slide at a time by toggling an `active` class,
moves the progress bar and counter, and maps keys and clicks to next and previous. A click is
ignored while text is selected, and on a link, which it follows instead. On load it opens the slide named in the URL hash. On each move
it writes the new number back with `history.replaceState`, so stepping through slides doesn't
fill the browser history. A hash typed into the address bar moves to that slide.

In a deck with diagrams, `diagrams.js` draws them once, on load, including those on slides that
aren't showing yet. See [Diagrams](#diagrams).

### The guide for agents

`src/akceo/guide.md` ships in the package. It's the guide that `akceo docs` prints, for an AI
agent writing a deck. It isn't named `AGENTS.md`, because some coding agents read an `AGENTS.md`
as instructions for the folder it's in, and this one is about decks, not akceo's code.
`scripts/build_guide.py` generates it from `docs/agent/tldr.md`, `docs/syntax.md`,
`docs/agent/deck-recipes.md` and the demo deck, so the format reference has one source. A test
fails while the committed guide differs from what the script writes.

`akceo init` appends `assets/init-block.md` to a folder's `AGENTS.md` and `CLAUDE.md`, which is
where coding agents look for instructions. The block tells an agent to read the guide and to run
`akceo check` after every edit. It reads both files before it writes either, keeps each file's
line endings, and won't follow a link out of the folder. The block ends with an
`<!-- akceo-init -->` comment, so a second run finds it and changes nothing, and a write cut off
partway doesn't count as done.

### The notes viewer

`md-viewer.html` is a separate, self-contained page with its own small Markdown renderer. Live
refresh uses Chrome's File System Access API. That API is available to pages opened from disk,
so no server is needed.

```mermaid
sequenceDiagram
    actor P as Presenter
    participant V as md-viewer.html
    participant C as Chrome file access
    participant F as speaker-notes.md
    P->>V: click Open .md (or drop the file)
    V->>C: showOpenFilePicker()
    C-->>V: file handle
    V->>F: read, render, show "● watching"
    loop every 1.5 seconds
        V->>C: handle.getFile()
        C-->>V: file with lastModified
        alt lastModified changed
            V->>F: read and re-render, keep scroll position
        end
    end
    Note over V,F: If the read fails, show "file unavailable · open it again"
```

In browsers without that API, the viewer still opens files, but you drop the file again to
refresh.
