---
version: alpha
name: ClassBoard Lecture wall
description: Flat sticky notes on a plain cool-grey wall, in light and dark. Only the notes carry colour.
colors:
  primary: "oklch(24% .014 250)"
  light:
    page: "oklch(94.5% .004 240)"
    panel: "oklch(99% .002 240)"
    pop: "oklch(100% 0 0)"
    ink: "oklch(21% .012 250)"
    soft: "oklch(43% .012 250)"
    line: "oklch(21% .012 250/.16)"
    act: "oklch(24% .014 250)"
    act-ink: "oklch(99% .002 240)"
    bad: "oklch(48% .18 27)"
    n1: "oklch(90% .125 95)"
    n2: "oklch(86% .09 55)"
    n3: "oklch(88% .06 230)"
    n4: "oklch(89% .085 145)"
    note-ink: "oklch(21% .012 250)"
    note-soft: "oklch(37% .02 250)"
  dark:
    page: "oklch(21% .008 250)"
    panel: "oklch(27% .01 250)"
    pop: "oklch(32% .011 250)"
    ink: "oklch(95% .004 240)"
    soft: "oklch(77% .01 245)"
    line: "oklch(95% .004 240/.2)"
    act: "oklch(95% .004 240)"
    act-ink: "oklch(21% .012 250)"
    bad: "oklch(78% .125 27)"
    n1: "oklch(85% .12 93)"
    n2: "oklch(80% .095 53)"
    n3: "oklch(82% .07 232)"
    n4: "oklch(83% .09 146)"
    note-ink: "oklch(19% .012 250)"
    note-soft: "oklch(33% .02 250)"
typography:
  heading:
    fontFamily: Bricolage Grotesque
    fontSize: 40px
    fontWeight: 700
    lineHeight: 1.08
    letterSpacing: -0.022em
  note:
    fontFamily: Instrument Sans
    fontSize: 19px
    fontWeight: 500
    lineHeight: 1.36
  body:
    fontFamily: Instrument Sans
    fontSize: 16px
    fontWeight: 400
    lineHeight: 1.4
  button:
    fontFamily: Instrument Sans
    fontSize: 17px
    fontWeight: 650
rounded:
  note: 3px
  control: 8px
  pop: 14px
  sheet: 16px
spacing:
  note-gap-phone: 14px
  note-gap-laptop: 18px
  page-phone: 16px
  page-laptop: 40px
  touch: 44px
motion:
  duration:
    press: 140ms
    note-in: 260ms
    note-out: 150ms
    dialog-in: 230ms
    dialog-out: 180ms
    sheet-in: 290ms
    sheet-out: 200ms
  timingFunction:
    out: cubic-bezier(.23,1,.32,1)
    drawer: cubic-bezier(.32,.72,0,1)
components:
  button-primary:
    backgroundColor: "{colors.light.act}"
    textColor: "{colors.light.act-ink}"
    typography: "{typography.button}"
    rounded: "{rounded.control}"
    height: 50px
    padding: 0 24px
  note:
    backgroundColor: "{colors.light.n1}"
    textColor: "{colors.light.note-ink}"
    typography: "{typography.note}"
    rounded: "{rounded.note}"
    padding: 18px 20px 8px
  dialog:
    backgroundColor: "{colors.light.pop}"
    textColor: "{colors.light.ink}"
    rounded: "{rounded.pop}"
    padding: 24px
---

# ClassBoard design

This file decides how ClassBoard looks and moves. It does not change any feature, route, key or limit in `CLAUDE.md`.

- The real pages: `templates/` and `static/style.css`. Reuse what is there before adding anything.
- See them with made-up data: run `python docs/design/preview.py`
- Routes and values the pages need: `@HANDOFF.md`
- The original mockup, kept as a record: `@mockups/lecture-wall.html`
- Why we chose this: `@research.md`

If this file and the pages disagree, this file wins. Fix the page.

## Overview

A lecturer puts a question on the wall and the class answers with sticky notes. The question is the largest thing on the screen, the notes are the only colour, and everything else stays quiet.

There are two real settings: a projector read from the back of a room, and a phone or laptop in front of one student.

## Colors

Use the CSS variables, never a raw colour in a template. The names match the front matter: `--page`, `--ink`, `--n1` and so on.

- **Notes:** `n1` yellow, `n2` orange, `n3` blue, `n4` green. Colour has no meaning and is never the only way to tell something. A note is never the colour of the note directly above it.
- **Buttons:** near-black in light, off-white in dark. No coloured buttons, including for Delete.
- **`bad`:** error text only, always with words that say what went wrong.
- **Dark theme:** the notes stay coloured paper with dark text, slightly dimmed. Surfaces in front are lighter than those behind: page, then panel, then pop. Set it with `data-theme="dark"` on `<html>`.
- **QR code:** always dark on white, in both themes, or phones may not read it.
- **Contrast:** 4.5:1 is the minimum. The lowest in the mockup is 6.6:1 in light and 6.1:1 in dark.

## Typography

Bricolage Grotesque for headings, Instrument Sans for everything else. The app serves both from `static/`; the mockup's Google Fonts link must not be copied.

The question shrinks in steps as it gets longer. Put `data-len` on the `<h1>`; it can be worked out in Jinja from the title length.

| Screen | Short, up to 60 characters | Medium, 61 to 120 | Long, over 120 |
| --- | --- | --- | --- |
| Projector | 52u | 42u | 34u |
| Laptop | 44px | 36px | 28px |
| Phone | 33px | 27px | 22px |
| Join page, laptop | 52px | 42px | 32px |
| Join page, phone | 42px | 33px | 26px |

`u` is `--u`: 1px on a 1920px screen, scaled to the projector's width. Projected notes are 29u with 20u names.

**Proposed, not agreed:** a question can be up to 200 characters. Without a limit, no layout can promise to fit. Never cut a question off on the board itself; only the tiles on Your boards may shorten it, after four lines.

## Layout

| Screen | Layout |
| --- | --- |
| Projector | Question across the top. Below it, a 388u rail on the left (QR code, address, Copy link, Export CSV, Close board, server) and the notes in three columns, or two under 1100px |
| Projector, empty board | The QR code grows to fill the space |
| Student page | Question, then notes. One template for phone and laptop: 1 column under 700px, 2 under 1000px, 3 under 1500px, then 4 |
| Join page | Question, name, Join board. On a phone the form sits at the bottom, near the thumb |
| Your boards | One tile per question, in note colours. Closed boards are grey and say "Closed" |
| Log in, Register | One narrow form on the plain page, with no card around it |

- Add a new note to the shortest column, so notes already on screen do not move. Only a delete moves notes: those below it slide up.
- If new notes land out of view, show "3 new notes". Never scroll for the reader.
- Anything tapped on a phone is at least 44px high.
- The page never scrolls sideways.
- The server's instance ID and Availability Zone show on every page, small and in `soft`.

## Elevation & Depth

Notes have one short shadow below them, so they look stuck to the wall. Dialogs, menus and the composer have a larger one. Nothing else has a shadow. Do not put a panel inside a panel.

## Shapes

Notes are almost square (3px), because paper is. Controls are 8px, dialogs 14px, menus 12px, and the phone sheet has 16px top corners. No pill shapes, tilted notes, folded corners, tape or pins.

## Motion & Micro-interaction

Smooth means no dropped frames. It does not mean slow: everything stays under 300ms.

| Moment | Motion |
| --- | --- |
| Press any button | Scale to .97, 140ms |
| Note arrives | Fade in with a small move, 260ms |
| Note deleted | Fade out, 150ms. Notes below slide up, 260ms |
| Board menu | Grows from its button, 130ms |
| Dialog | Fade and scale from .97, 230ms in, 180ms out |
| Composer, phone | Slides up from the bottom, 290ms in, 200ms out, `drawer` curve |
| Composer, laptop | Grows from the Add note button, 220ms in, 150ms out |

- Animate only `transform` and `opacity`, with the `out` curve unless the table says otherwise.
- Closing is faster than opening.
- Notes already on the board do not animate on load or on each poll.
- With `prefers-reduced-motion`, remove movement and keep the fades.

## Voice & Content Strategy

- Sentence case. Short, plain words. No exclamation marks, no emoji.
- A button says what it does, and the same words follow it through: "Post note", "Close board", "Delete board".
- Do not explain what the layout already shows. No subtitles or helper text unless someone would get stuck without it.
- An error says what happened and what to do next: "Not sent" with "Try again".

## Components

**Note.** Text, name, and Delete only when `can_delete` is true. Show user text with `textContent` or Jinja escaping. On the projector, Delete appears on hover or keyboard focus, so the class does not see it.

**Posting.** The writer's note appears at once with "Sending…". If it fails, it stays with "Not sent" and "Try again", so no writing is lost.

**Deleting a note.** The note goes at once, and "Note deleted, Undo" shows for 5 seconds. Send the real delete when the 5 seconds end, or straight away if the person deletes another note or leaves the page. Until then, a poll must not bring the note back.

**Composer.** The text box is coloured like a note. The counter is hidden until about 70 characters are left. People can type past 280, see "5 over the limit" and trim; the button is off until it fits. The server still checks the limit.

**Copy link.** `navigator.clipboard` does not exist on our HTTP address. Use the fallback in `static/board.js`, and confirm with "Link copied" on the button.

**Board menu.** Rename, Close or Reopen, Delete. Deleting a board asks first, because it cannot be undone.

**Closed board.** Notes stay readable. Hide Add note, and say "This board is closed".

**Focus.** Keep the 3px outline on everything the keyboard can reach.

**Lost connection.** After two failed polls, say "Connection lost. Trying again." at the top and keep the notes on screen.

## Do's and Don'ts

| Do | Don't |
| --- | --- |
| Let the notes be the only colour | Add an accent colour, gradient or glow |
| Make the question the biggest thing | Add a course name, lecturer name or label above it |
| Update only the notes that changed | Redraw the board or show a spinner on each poll |
| Check both themes, a phone and a long question | Check only the short question in light mode |
| Reuse a component from `style.css` | Invent a second style of button, card or dialog |
