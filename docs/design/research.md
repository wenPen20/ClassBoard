# ClassBoard design research

30 December 2026, Dylan, with Claude Code. This is input for the style guide, not the style guide itself. We chose the note wall in the Lecture wall look, with a dark theme. Where this file differs from [DESIGN.md](DESIGN.md), DESIGN.md wins. Nothing here changes a feature, route, key or limit in `CLAUDE.md`.

How to read the evidence: **Seen** means we looked at the live page in a browser. **Read** means the page text was read, not its visuals. **Our call** means a judgement, not a sourced fact.

## What Padlet does (seen, public gallery boards)

| Observation | What ClassBoard should do (our call) |
| --- | --- |
| Wall layout: about seven 253px columns on a 1920px screen | Fewer, wider columns when projected |
| Note text is 14px, author or title 17px | Much larger text on a projector: start at 28px |
| Share panel lists about 17 actions, and the QR code is one of them | Make joining the main action: a large QR code and a short link |
| QR code opens in a dialog and can be pinned to the header | Full-screen join view that shrinks to a corner |
| Plain light boards read more easily than photo backgrounds | No photo backgrounds |

| Phone (390px wide): two 183px columns, long notes become tall and narrow, actions in a bottom bar | One full-width column, with Add note in the bottom bar |
| A board with 17 notes loaded at least 250 files, 223 of them scripts | One stylesheet and one small script, so the first load is quick |

The last two rows were measured with REA and a separate Chrome profile that was not logged in. The file count stops at 250, so the real number may be higher.

We have not seen Padlet's note composer. We take ideas about how boards work, not Padlet's code, artwork or visual identity.

## Decisions the research supports

**Board layout (our call).** A wall of 3 to 4 columns on a projector and one on a phone. Add each new note to the shortest column, so notes people are reading do not move. If someone has scrolled away, show a "3 new notes" button instead of jumping. Instagram tested a similar button because automatic refreshes felt unexpected ([read](https://about.instagram.com/blog/announcements/new-posts-button-to-improve-instagram-feed)).

**Joining.** Scan, type a name, tap Join. Nielsen Norman Group advises a label, a printed URL beside the code, dark on light, and a size of about one tenth of the scanning distance ([read](https://www.nngroup.com/articles/qr-code-guidelines/)). At 10 m that is about 1 m wide, so the QR code needs a full-screen view.

**Writing a note (our call).** Phone: a bar fixed to the bottom that opens a sheet. Desktop: a small panel that opens from the Add note button. Show the counter from about 210 of 280 characters. Let people type past the limit and trim, as GOV.UK does ([read](https://design-system.service.gov.uk/components/character-count)).

**Making a 5-second poll feel instant (our call).** The writer sees their note immediately, marked "Sending". If it fails, it stays with a Retry button. Update only what changed, never redraw the whole board, and show no spinner for polls.

**Speed and motion.** A response within 0.1 seconds feels instant ([read](https://www.nngroup.com/articles/response-times-3-important-limits/)). Most UI animation should stay under 300ms, use only `transform` and `opacity`, and respect reduced-motion settings ([read](https://emilkowal.ski/ui/great-animations)).

| Moment | Starting value (our call) |
| --- | --- |
| Button press | scale 0.97, 100ms |
| Note appears | fade and 8px rise, 220ms |
| Note removed | 160ms |
| Sheet opens / closes | 260ms / 200ms |

**Contrast.** WCAG AA needs 4.5:1 for normal text and 3:1 for large text ([read](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html)). Aim for 7:1, because projectors wash out contrast (our call). Test in a real classroom.

**States to design:** empty board, sending, failed, reconnecting, closed board, delete confirmation or undo, wrong join link.

## Points for Wen Pin

- `navigator.clipboard` works on localhost but not on our plain HTTP load balancer address ([read](https://developer.mozilla.org/en-US/docs/Web/API/Clipboard_API)). "Copy link" needs a fallback, such as a text box with the link selected.
- If a post is retried after a timeout, the same note could be saved twice. A client-generated ID would prevent it, but that changes the note data, so the group has to agree first.

## Visual references

- [Family, by Benji Taylor](https://benji.org/family-values) (seen): panels that grow out of the button that opened them.
- [Mentimeter](https://www.mentimeter.com/) (seen): a simple phone screen beside a large presenter screen, and heavy condensed headings.
- [Partiful](https://partiful.com/) (seen): one loud typeface carrying the personality.
- [mymind](https://mymind.com/) (seen): calm cards of mixed heights. Avoid its gradient glow and serif headings, which are now common AI defaults.
- [Kudoboard](https://www.kudoboard.com/) (seen): a warning. The pink and orange gradient could belong to any product.

Mobbin, Dribbble and Awwwards gave us nothing usable in text form, and we have not browsed them visually yet.

## Avoiding the "AI slop" look

Signs that practitioners name ([Canatselis](https://world.hey.com/kostac/spot-the-slop-a-ui-designer-s-guide-to-fixing-ai-defaults-4c448c9c), [Prelec](https://supercharge.design/blog/60-signs-of-ai-slop-in-ui-design), read):

- Purple-blue gradients, gradient text and glows. The newer version is a cream page, serif headings and a terracotta or sage accent, so a cream corkboard is the trap for us.
- Untouched Inter, small spaced-out capital labels above headings, too many text sizes.
- Cards inside cards, three identical cards, a coloured stripe on the left of a card.
- Emoji or sparkle icons, meaningless pills and status dots.
- Fade-in on everything, and missing empty, loading and error states.

### Tips from Dylan's saved reels

The full list is in [Claude Design Guide.md](<Claude Design Guide.md>). It is a menu, not a checklist.

| Use | Where |
| --- | --- |
| Inner radius = outer radius minus padding | Notes, dialogs, inputs inside panels |
| Alpha borders, shadows tinted to the background | Notes on a coloured board |
| OKLCH palette | Note colours of equal lightness, so none shouts |
| Icon stroke matches text weight | All icons |
| Keep the focus ring; never wrap button text; no sideways page scroll | Everywhere |
| State problems in words, not only red | Errors, closed board, not sent |
| `svh` for steady full-height layouts on phones | Join page, composer |
| Bigger hit areas, fewer choices (Fitts, Hick) | Phone controls, share panel |
| The more often something is used, the less it animates | Polling, typing and posting stay quiet |
| Error shake, icon swap, menu morph | One place each: wrong password, copy link, share panel |

| Leave out | Why |
| --- | --- |
| Confetti, 3D tilt, shimmer text, avatar and card stack hovers | Decoration that slows people down |
| Exaggerated feedback, strong squash and stretch | Fifty notes arriving would look chaotic |
| Carousels, product shots, gradients | ClassBoard has none |

**Smooth is not the same as slow.** Smooth means no dropped frames: aim for 60 per second. The reel's 24 is a minimum, not a target. Duration is separate: small responses take 100 to 160ms, and larger movements 220 to 300ms with a gentle ease-out so they do not feel rushed.

### Skills

| Use | For |
| --- | --- |
| `frontend-design` (each person installs it) | Choosing the first direction |
| Our own `DESIGN.md` | The rules every agent follows |
| Emil Kowalski's skills (in this repo) | Motion and interaction detail |
| [`unslop-ui`](https://github.com/una/unslop-ui) (in this repo) | Clean-up pass on each screen |
| [`web-design-guidelines`](https://github.com/vercel-labs/agent-skills) (in this repo; ignore its React, Tailwind and Title Case rules) | Final accessibility and usability check |

In daily.dev's [Slop Bench](https://github.com/dailydotdev/slop-bench) for Opus 5.6, a DESIGN.md file did best (4.8, lower is better) against 9.3 for no skill, 9.6 for `frontend-design` and 9.6 for Impeccable. It is one company's automated test and has no sticky-note board, so treat it as a hint. We skip Impeccable, Taste Skill, Hallmark and UI UX Pro Max: they are heavy, aimed at marketing pages, or built on preset styles.

We found no usable YouTube recommendations and could not open posts on X or Reddit.
