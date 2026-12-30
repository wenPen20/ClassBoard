# Connecting the pages to the backend

For Wen Pin and any agent working on `app.py`. The pages in `templates/` and `static/` are finished screens that need these routes and values.

See them working with made-up data:

```
python docs/design/preview.py
```

Open http://127.0.0.1:8001/boards as the lecturer and http://127.0.0.1:8001/b/k7m2qx as a student. `preview.py` is a small example of every route below, but it has **no login or permission checks**. Do not copy those parts.

Use `docs/design/mockups/` only to see the intended look. Do not copy code from it: its data is fake, and the real files replace it.

The route names below are a proposal, except those already in `CLAUDE.md` (`/b/<board_id>` and `GET /api/boards/<board_id>/notes`). To change one, change it in the template or script too.

## Pages

| Route | Template | Values it needs |
| --- | --- | --- |
| `GET /login`, `GET /register` | Unchanged | Unchanged |
| `GET /boards` | `boards.html` | `boards`, newest first, each with `board_id`, `title`, `is_open`, `created_at` |
| `GET /boards/<board_id>`, owner only | `board.html` | `board`, `join_url`, `qr_svg` |
| `GET /b/<board_id>`, no name yet | `join.html` | `board` |
| `GET /b/<board_id>`, after joining | `student.html` | `board`, `participant_name` |
| Unknown board, status 404 | `not_found.html` | Nothing |

- Every page shows `instance_id` and `availability_zone`. Add them once with `@app.context_processor`.
- Make the QR code with `Markup(segno.make(join_url, micro=False).svg_inline(border=2, omitsize=True))`.

## Forms

| Route | Field | Then go to |
| --- | --- | --- |
| `POST /boards` | `title` | `/boards/<board_id>` |
| `POST /boards/<board_id>/rename` | `title` | `/boards` |
| `POST /boards/<board_id>/close`, `/reopen`, `/delete` | None | `/boards` |
| `POST /b/<board_id>/join` | `display_name` | `/b/<board_id>`, or `join.html` with `error` and `name` |

## Calls from `board.js`

| Call | Send | Reply |
| --- | --- | --- |
| `GET /api/boards/<board_id>/notes` | | `title`, `is_open`, `notes` (oldest first), `instance_id`, `availability_zone` |
| `POST /api/boards/<board_id>/notes` | `{"text": "..."}` | 201 and the saved note |
| `DELETE /api/boards/<board_id>/notes/<note_id>` | | 204 |
| `POST /api/boards/<board_id>/export`, owner only | | `{"url": "..."}`, the presigned link |

A note is `note_id`, `text`, `author_name` and `can_delete`. Never send `participant_id`. An unknown board returns 404, which stops the polling.

## Things to get right

- **The server decides.** The page hides buttons, but anyone can send a request. Check the owner, the note's author, whether the board is open, and every length again on the server.
- **Read notes with `ConsistentRead=True`.** Without it, DynamoDB can leave out a note saved a moment ago, and it would flicker off the screen.
- **Undo needs nothing from the backend.** The page waits 5 seconds before it sends the delete.
- **Save the CSV with `ContentDisposition="attachment"`**, so the link downloads the file instead of replacing the wall.

## For the group to decide

- Limit questions to 200 characters? The New board dialog already uses it (`data-max` in `boards.html`), but it is not agreed. If yes, the server must check it too.
- If a post times out after it was saved, Try again saves it twice. Preventing that means adding an ID to the note data.
