# Document style guide (Dylan Yeo)

How Dylan wants reports and formal documentation formatted and written. The layout values were measured from his final year project report.

- **If a university or client template is given, the template wins.** Use this guide for everything the template leaves open.
- **In Markdown files**, such as a README, fonts, spacing and page breaks don't apply. Follow the rules on headings, captions, tables, citations and writing.

## Quick reference

| Element | Font size | Line spacing | Alignment | Other |
| --- | --- | --- | --- | --- |
| Body text | 12 | 1.5 | Justified | One blank line between paragraphs |
| Heading 1 (chapter) | 18 bold | 1.5 | Left | Starts a new page |
| Heading 2 (1.1) | 16 bold | 1.5 | Left | |
| Heading 3 (1.1.1) | 14 bold | 1.5 | Left | |
| Heading 4 (1.1.1.1) | 12 bold | 1.5 | Left | |
| Table and figure captions | 11 | 1.15 | Left | Above the table or figure, label in bold |
| Table text | 11 | 1.15 | See Tables | Header row shaded `#F2F2F2`, not bold |
| Note under a table or figure | 12 | 1.5 | Justified | Starts with "Note." in italics |
| Reference list | 12 | 1.5 | Left | 1.27 cm hanging indent |
| Header and footer | 8, grey `#888888` | Single | Left, page number right | Thin black rule |

Everything is in **Times New Roman**, in black, apart from the grey header and footer and blue underlined links. Code, such as file names and commands, can use Consolas 11.

## Page setup

- A4 portrait with 2.54 cm (1 inch) margins on all sides.
- A wide table goes on a landscape page in its own section, then the document returns to portrait.
- Front matter (contents, abstract) uses Roman page numbers. The body restarts at page 1.
- **Header:** `Institution | School or department | Document or course`, with a thin rule below it.
- **Footer:** `Document | Author / ID | Programme | Year` on the left and `Page N` on the right, with a thin rule above it.
- One space on each side of every `|`, never two.

## Spacing

- Paragraph spacing is **0 pt before and 0 pt after**. Do not add custom spacing to individual paragraphs.
- Separate paragraphs with **one blank line**, meaning one empty body paragraph. Never use two.
- No first-line indent.
- No blank line between a heading and the text under it, or between a caption and its table or figure.
- One blank line before a new heading, before a caption, and after a table, figure or note.
- The only built-in exceptions are small amounts in the styles: 12 pt before Heading 1, 2 pt before Headings 2 to 4, and 4 pt after each numbered list item.

## Headings

- Use Word's built-in Heading 1 to 4 styles so that the table of contents updates by itself. Never fake a heading with bold text.
- Chapters are written as `Chapter 3: Methodology`. Sections are numbered `3.4`, `3.4.1`, `3.4.1.1`, with no full stop after the number. Do not go deeper than four levels.
- Appendices are written as `Appendix A: Title`, with sections `A.1` and `B.1.1`.
- Use title case: `3.4.3 Risk Signal Cross-Check and Response Routing`.
- Front matter headings and `References` have no number. `References` is centred.
- A section that has sub-sections opens with a short paragraph saying what it covers, where that helps the reader.

## Page breaks

- Every chapter, the reference list and every appendix starts on a new page.
- **A heading must not sit near the bottom of a page.** If it would land in roughly the last fifth of the page, or with only a line or two of text under it, insert a page break so that it starts the next page. White space at the bottom of the previous page is fine.
- The same applies to a table or figure. If it would split awkwardly, move it to the next page together with its caption.
- Turn on "Keep with next" for headings and captions, so a caption is never separated from its table or figure.
- Use a real page break, never a run of blank lines.
- Add manual page breaks last, once the text is final, because later edits move them.

## Tables

- **The caption goes above the table**, left aligned, with the label and colon in bold and the title in plain text:
  **Table 3.1:** Mapping of System Components to Design Basis and Research Questions
- Number by chapter (`Table 3.1`) or by appendix (`Table A.1`). There is no full stop at the end of the title.
- **Header row:** background `#F2F2F2` (in Word: White, Background 1, Darker 5%), plain text rather than bold, centred both ways. Turn on "Repeat as header row".
- In a two-column table with no header row, such as a specification sheet, the label column on the left may take the same grey.
- **Borders:** thin single black lines (0.5 pt) around every cell. No coloured or striped rows.
- The table is centred and normally fills the width between the margins.
- **Every cell is centred vertically.** The horizontal alignment depends on the content:

| Cell content | Horizontal | Example |
| --- | --- | --- |
| ID, number, or one or two words | Centred | `RQ1`, `89.72%`, `High` |
| Short label of a few words, usually in the first column | Centred | `Safety escalation pathway` |
| Longer phrase, sentence or list | Left | A description, a reason, a finding |

- Keep a column consistent. If most of its cells are sentences, left align the whole column.
- Several points in one cell go on separate lines, each starting with `- `.
- **No section is only a table.** Introduce every table in the text before it appears, and ideally say something about it afterwards.

## Figures

- **The caption goes above the figure**, in the same format as a table caption:
  **Figure 3.3:** Daily Check-In Overview
- The figure is centred and in line with the text. Diagrams and charts can have a thin black border.
- If a figure has several parts, name them in the caption: "Login (left), registration (centre) and the disclaimer (right)".
- Mention every figure in the text by number, ideally before it appears: "shown in Figure 3.3" or "(Figure 3.3)". Never write "the figure below".

## Notes and sources

- Notes go directly **below** the table or figure, starting with an italic *Note.*
- Use a note to explain abbreviations and symbols, or to give the source: "*Note.* Source: Zhang et al. (2022)".

## Lists and equations

- Prefer prose in the body. Use a numbered list only when the items are separate and may be referred to later, such as limitations.
- Each item opens with a short name and a full stop, followed by the explanation: "1. A small dataset. With only 25 entries per class, the intervals are wide."
- Numbered lists use `1.`, with the text indented 1.27 cm.
- Equations use Word's equation editor, on their own line, left aligned, with a blank line before and after.

## Citations and references

- APA 7, in both styles: "Isa et al. (2022) found that..." and "...(Dessauvagie et al., 2022)".
- The reference list is alphabetical, with a hanging indent, no blank lines between entries, and DOIs or URLs as live links.
- **Copy article titles exactly as published, capitals included.** Do not convert them to sentence case.
- Journal names and volume numbers are in italics.
- **Never invent a reference, statistic, DOI or page number.** If a claim needs a source and there isn't one, say so.
- The author's own results and observations need no citation.

## Abbreviations

- Write the full name once, at first use in the body, with the abbreviation in brackets: "Large Language Model (LLM)". After that, use only the abbreviation, in later chapters too.
- The abstract stands alone and does not count as the first use.
- Common ones, such as AI, API, UK and ID, need no full name.
- For a long document, keep a list of abbreviations and where each is defined.

## Writing style

**Language**
- British English.
- No em dashes. Use a comma or a full stop.
- Avoid semicolons and colons in the middle of prose sentences. Semicolons are fine between citations, in notes, and between the items of a complex list.
- Do not start a sentence with "Because".

**Voice**
- Accessible academic. Write for a smart first-year student who has not read the sources.
- Use plain words: "show" rather than "demonstrate", "worsening" rather than "deteriorating".
- Mix long and short sentences. Avoid three long ones in a row.
- Explain each technical term in plain words when it first appears.
- Introduce a named tool by what it is: "a fine-tuned text classifier, MentalHealthBERT", not only the name.
- Write "suggests" or "provides strong evidence" rather than "proved" or "confirmed" when interpreting findings.
- Avoid "genuinely", "honestly" and "straightforward".
- Examples listed in a sentence usually come in threes.

**Paragraphs**
- Point, evidence, explanation, then a link only where it carries an idea.
- Open with a claim in the author's own words, never with a citation.
- Use "Therefore" only when the sentence follows from the one before it. Many paragraphs can end on their last real point.
- A bridge to the next section must say why it follows. Leave out empty signposts such as "The next section explains the results."

**Content**
- Open each result with one sentence saying what the test or dataset is for.
- Organise a discussion around the questions the results raise.
- Describe the final method, not the options tried along the way. Anything that affects how a result should be read gets one sentence, usually under limitations.
- Be concise. Leave out minor caveats that add nothing. If there is a word limit, stay within it.

## Rules for agents

- **Never edit or combine Dylan's existing Word files.** Give the text in chat, ready to paste, and explain any Word steps. Create a new Word file only when asked.
- When revising Dylan's text, keep the original wording and points. Change only what is needed, and add new wording only where it is clearly better.
- Ask when a template or marking rubric conflicts with this guide in a way the template does not settle.

## Final check

- [ ] Times New Roman throughout, body 12, tables and captions 11
- [ ] No custom paragraph spacing and no double blank lines
- [ ] No heading near the bottom of a page, and no caption separated from its table or figure
- [ ] Captions above, numbered in order, and every table and figure mentioned in the text
- [ ] Header rows shaded `#F2F2F2` and repeating across pages, cells centred vertically
- [ ] Every citation is in the reference list, and every reference is cited
- [ ] Abbreviations defined once, British spelling, no em dashes
- [ ] Table of contents updated last
