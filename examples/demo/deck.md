title: akceo: slide decks your agent can build
description: Your AI agent writes the deck in Markdown, akceo checks it, and you get one HTML file that opens anywhere, offline, with nothing to install.
url: https://akceo.ai/
icon: icon.svg
theme: midnight
// This deck is akceo.ai. It talks to people; agents get the guide linked on slides 1 and 13.
// source.png and slide.webp are screenshots of slide 2. Retake them when it changes.

---

layout: title
kicker: Built for agents. Humans welcome.
meta: Slide decks your agent can build, in one HTML file · For agents: [the guide](https://akceo.ai/llms-full.txt) · [open in Claude](https://claude.ai/new?q=Help%20me%20make%20a%20slide%20deck%20with%20akceo.%20Read%20the%20guide%20at%20https%3A%2F%2Fakceo.ai%2Fllms-full.txt%20first.)

# akceo

---

kicker: Built for agents

## Your agent writes it. akceo checks it.

> Ask for a deck, get a deck. ==No dragging boxes around.==

- It reads a guide written for agents, so it doesn't guess at the format.
- Every mistake comes back with a line number, so it fixes its own work.
- Diagrams are text too, so it draws those while it's at it.

((You still get the final say. Probably.))

---

layout: split
kicker: Humans welcome
image: source.png
image-alt: The Markdown behind the slide before this one, open in an editor: a kicker, a heading, a lead line, three bullets and a closing line
image-crop: 40, 40, 2124, 1084
image-max: 1600
image-wide: yes
image-frame: no

## Or write it yourself

### write
plain Markdown, in any editor

### check
`akceo check` points at the line that's wrong

### build
`akceo build` writes the page

*If you've written a README, you've written a deck.*

---

layout: split
kicker: Portable
image: flow.svg
image-alt: deck.md and a theme go into akceo build, which writes deck.html

## One file.\
That's the whole deck.

### email it
an attachment, not a link to a folder they can't open

### drop it in chat
no "can you give me access?"

### open it on a plane
no wifi, no problem

### find it in five years
no account to log in to, no server to shut down

*Images and diagrams travel inside the file.*

---

layout: table
kicker: Compared
dim-last-column: yes

## akceo vs. the usual suspects

| | akceo | A slide app |
| --- | --- | --- |
| **To open it** | Any browser | The app, and maybe a license |
| **To send it** | The file | A link, and hope about the permissions |
| **Offline** | Always | It depends |
| **Your agent writes it** | That's the point | With some wrestling |
| **The source** | Text you can read | A file only the app understands |

---

kicker: Private by design

## Nothing phones home

> The page loads nothing from anywhere. Not a font, not a script, not a pixel.

- No trackers, so nobody learns you opened it.
- No CDN, so nothing it needs can go missing later.
- Your browser enforces it, because the page says so in its own security policy.

---

layout: image
kicker: Diagrams
image: before.mmd
image-frame: no
image-alt: Two ways to make a deck. The old way opens a slide app, nudges a box and nudges it back, forever. With akceo, you say what you mean, and it's done.

## Diagrams are text, too

Mermaid draws this from a dozen lines of text, in the deck's own colors. ((The loop on the left is not a bug. It's a lifestyle.))

---

layout: image
kicker: The loop
image: loop.mmd
image-frame: no
image-alt: A request becomes deck.md, akceo check sends it back until it's right, and the result is a slide, shown as a real screenshot

## From brief to slide

That last box is a real slide, inside a diagram, inside a slide. ((It's slides all the way down.))

---

layout: steps
kicker: How it goes

## From ask to applause

You talk, your agent types, and akceo keeps it honest.

1. Ask for a deck: who it's for, how long, and what to draw on.
2. Approve the outline before a single slide exists.
3. Your agent writes, runs `akceo check`, and fixes things until it says `ok`.
4. Open the page, press **F**, take a bow.

---

kicker: Presenting

## Presenting, sorted

- **→** and **←** move, **F** goes full screen, and **Home** and **End** jump.
- `#7` in the address opens [slide 7](#7), so a link can go straight to the good part.
- Speaker notes open in a second tab, so on a call you share the deck and keep your notes.
- Select text to copy it. The slide stays put.

---

kicker: Your look

## Make it yours

- `midnight` is the default, because it's 4pm and everyone's tired.
- `--theme paper` rebuilds it light, for rooms with the blinds open.
- Your brand is ***one CSS file*** of colors and fonts, and every deck can wear it.

---

layout: split
kicker: The name
image: icon.svg
image-alt: The akceo logo: a teal chevron and an amber bar, like a slide moving forward
image-frame: no

## Why "akceo"?

### actio
Latin for the act of doing

### -ceo
for the executives who give so many decks

*Executive action, in one word.*

---

layout: steps
kicker: Get started

## Two minutes from now

Free and open source. Agents can start with [the guide](https://akceo.ai/llms-full.txt).

1. Install it: `uv tool install akceo`, or `pipx install akceo`.
2. In your project, run `akceo init`, or add the
  [Claude Code plugin](https://github.com/LunarCommand/akceo#the-claude-code-plugin).
3. Ask your agent for a deck.
4. Open the HTML file it builds. That's it.

---

layout: title
kicker: Plot twist
meta: This site is one akceo file, built from [this Markdown](https://github.com/LunarCommand/akceo/blob/main/examples/demo/deck.md) · [GitHub](https://github.com/LunarCommand/akceo) · MIT license

# You were watching a deck
