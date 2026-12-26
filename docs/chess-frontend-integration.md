# Connecting a chess frontend to the HTTP API

Use this guide for the service on `dev`. The [frontend vision](frontend_vision.md) describes a
proposed client. The [HTTP handlers](../src/protocol/http/app.py) define today's behavior.

## Play one turn locally

With the project dependencies installed, start the server from the repository root.

```sh
python -m uvicorn src.protocol.http.app:create_app --factory --host 127.0.0.1 --port 8000
```

Open the API docs at <http://127.0.0.1:8000/docs>. For a browser app, use a same-origin proxy
or configure CORS at deployment time. The app does not enable cross-origin JSON requests by
default. A separate development port counts as a different origin. Expose `x-request-id` to
browser code if using CORS. Terminate HTTPS at the deployment boundary when hosting remotely.

This Python example uses only the standard library. Run it in another terminal. It creates a
fresh game, plays White's first move, asks for Black's reply and **applies** that reply.
Search alone leaves the board unchanged.

```python
import json
from urllib.request import Request, urlopen

def post(path, body=None):
    data = b"" if body is None else json.dumps(body).encode()
    request = Request("http://127.0.0.1:8000" + path, data=data,
                      headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=10) as response:
        return json.load(response)

game = post("/api/games")
base = "/api/games/" + game["game_id"]
state = post(base + "/move", {"move": "e2e4"})
result = post(base + "/search", {"depth": 2, "movetime_ms": 2000})
reply = result["best_move"]
if reply is not None and reply in state["legal_moves"]:
    state = post(base + "/move", {"move": reply})
print(state["move_history"])
```

Expect two UCI moves starting with `e2e4` if a reply is available. The choice can vary with
the search limits and opening book. For arbitrary positions, check for game end before search.
For an interactive client, discard replies if the user changed the position meanwhile.

## Sessions and board state

- `GET /healthz` returns `{"status":"ok"}`.
- `POST /api/games` needs no body. It returns `game_id` and the initial `fen`.
- Append the following paths to `/api/games/{game_id}`. Each successful request in this
  table returns the complete game state.

| Method | Path | Body | Effect |
| --- | --- | --- | --- |
| GET | `/state` | None | Read the current position. |
| POST | `/move` | `{"move":"e2e4"}` | Apply one legal UCI move. |
| POST | `/undo` | None | Revert one half-move. Disable when history is empty. |
| POST | `/position` | `{"fen":"7k/6Q1/6K1/8/8/8/8/8 b - - 0 1"}` | Replace the game. |

Read `game_id`, `fen`, `legal_moves`, `in_check`, `checkmate`, `stalemate`, `draw`,
`last_move` and `move_history`. Both move lists use UCI strings. The last move may be null.
Read the side to move from the second FEN field (`w` or `b`). Keep clocks in the client.
Derive a status label from the flags. Check mate and stalemate before generic draw because
[draw detection](../src/engine/game.py) includes stalemate.

**Loading FEN clears history.** The ID stays the same, but previous moves can no longer be
undone. To reconstruct repetition and undo history, save the initial FEN and ordered moves,
then load the initial position and replay each move. Save clocks separately.

The [session store](../src/protocol/http/session.py) lives in one process. It has no TTL
or HTTP delete route. A restart loses sessions, and a different worker may not know the ID.
Serialize writes per game. After a lost response, read the state before retrying a move or
undo. On an unknown ID, create a new game and offer recovery from saved data.

## Search and evaluation

`POST /api/games/{game_id}/search` requires a JSON object. Use `{}` for defaults.
A missing body produces 422. With no book hit, the default depth is one half-move,
even when only a time budget is supplied.

| Field | Meaning |
| --- | --- |
| `depth` | Maximum depth in half-moves, 1–64. |
| `movetime_ms` | Time budget in milliseconds, at least 1. Set depth as well. |
| `tt_max_entries` | Optional transposition table capacity, at least 1. |
| `enable_profiling` | Enable move-generation timing. Defaults to false. |
| `use_book` | Consult a configured opening book. Defaults to true. |
| `book_random` | Request weighted book selection. Defaults to false. |

- `best_move` is a suggestion. It can be null, for example after checkmate. `pv` is the
  principal variation in UCI notation. There is no HTTP `ponder` field.
- Handle a null `score`, `{"cp":8}` or `{"mate":2}`. Scores are relative to the side to
  move at the root. Positive mate values favor that side and negative values favor its
  opponent. [Mate distance](../src/search/service.py) counts moves by the mating side.
  Three half-moves to a winning mate yield 2. A checkmated root can return `{"mate":0}`.
  Test for field presence so zero remains visible.
- `depth`, `seldepth`, `nodes`, `qnodes` and `time_ms` summarize search effort.
  HTTP returns one JSON response. `iters` describes iterations retrospectively.
  Use an indeterminate indicator while waiting.
- A [book](../src/assets/book/__init__.py) hit with `BOOK_FILE` configured can return
  a legal move, zero depth and nodes, empty `iters` and `{"cp":0}`. Avoid presenting
  that placeholder as a calculated evaluation. Use `use_book: false` for analysis.
- Optional diagnostics include `tt_probes`, `tt_hits`, `tt_exact_hits`, `tt_lower_hits`,
  `tt_upper_hits`, `tt_stores`, `tt_replacements`, `tt_size` and `hashfull`.
  The last is per thousand and returns zero without an explicit table capacity.
  Inspect `fail_high`, `fail_low`, `re_searches`, `gen_time_main_us` and
  `gen_time_q_us` when profiling.

The [static OpenAPI file](openapi.yaml) lists only the first three search inputs. Check the
running service's `/openapi.json` for the request model and the handler for response keys.

## Errors and diagnostics

For handled application errors, use `error.message` and log `error.request_id`. The same
ID is available in the [response header](../src/protocol/http/logging_middleware.py)
`x-request-id`. For example, undo with an empty history returns HTTP 400.

```json
{
  "error": {
    "code": "bad_request",
    "type": "client_error",
    "message": "no moves to undo",
    "request_id": "74b9d180-69a7-42aa-93d6-4f90adf70f5f"
  }
}
```

The [error handlers](../src/protocol/http/error.py) also return 400 for illegal moves or
invalid FEN and 404 for an unknown game. For 422, inspect `error.field_errors` for
`field`, `code` and `message`. For example, depth 0 identifies `body.depth`.
Handle network failures and unexpected proxy responses separately.

For move-generation diagnostics, `POST /api/perft` accepts a FEN and an optional
nonnegative `depth` (default 1). Sending the initial FEN at depth 1 returns `{"nodes":20}`.
This route needs no game ID.
