# Chess frontend vision

This is a proposal for a future client. The earlier `chess_web_gui` repository is archived.
The [HTTP integration guide](chess-frontend-integration.md) covers the running service.
Use it for payloads, limits and failure cases.

## First playable release

Start with a shared board for two local players and a human playing the HTTP engine.
Add a native engine adapter and engine matches once turn handling is reliable.
Accounts, remote matchmaking and training features can wait.

- Support click, touch, drag and keyboard moves. Announce the side to move, check and
  the result in text. Offer promotion choices from legal UCI moves.
- Keep a visible move list, last-move highlight and optional local clocks. Make it clear
  that undo removes one half-move. Offer a separate action to undo a pair of moves.
- Show score, principal variation and depth alongside the position they describe. Put
  timing, node counts and transposition table statistics in an expandable panel.
- Save the starting FEN, moves, clocks and connector settings locally. Treat a saved
  HTTP game ID as a shortcut. Verify the server position before resuming.

## One match controller

Keep a single authoritative move log. Derive a position revision from the current game,
including resets and undo. Tag each search with its revision and the active player.
Ignore stale results even if the returned move happens to be legal in the new position.

1. For a human turn, validate the choice against legal moves and submit it once.
2. On an engine turn, ask the active connector for a suggestion. Optional background
   analysis may display suggestions but must never commit a move.
3. Before applying a reply, check the revision, side to move, game outcome and legality.
   If no move is returned, refresh the position before declaring the game over.
4. Commit the move, update the board and clocks, then check for game end. Synchronize
   the next connector before asking it to search.

For a shared HTTP session, commit each move once via `/move`. With two independent HTTP
sessions, mirror each accepted move to both and compare positions before the next turn.
After a timeout, reconcile with `/state` before resending. If the sessions diverge, pause
play and rebuild the affected session from the starting position and move log.

For UCI, send the initial position and accepted moves before each search. If both engines
use UCI, the client needs a separate rules component to validate moves and detect results.
For engine matches, support pause, resume and a move limit. Pausing invalidates pending
replies. Show each engine's score from a consistent perspective.

## Connector boundaries

### Hosted HTTP service

Let the player configure the base URL. Use a same-origin proxy for development and HTTPS
for hosted deployments. Authentication and persistent sessions are outside the current API.
The client manages clocks, converts the selected time budget to search limits and reads
the final HTTP result. A canceled browser request does not guarantee server cancellation.

### Native UCI engine

A normal browser file picker cannot start a native executable. Use a desktop host or
a local bridge to own the process and its standard streams. A browser-only alternative
would need an engine compiled for WebAssembly and a worker adapter.

For this repository's [UCI implementation](../src/protocol/uci/loop.py), launch
`python -m src.cli.uci` from the repository root. The following is an example command
sequence. Wait for the indicated responses before advancing.

1. Send `uci`. Collect advertised options until `uciok`.
2. Apply selected options such as `setoption name MultiPV value 1`.
3. Send `ucinewgame`, then `isready` and wait for `readyok`.
4. Send `position startpos moves e2e4` or use `position fen <FEN>` with an optional
   `moves` suffix. Then send `go depth 2`.
5. Parse `info` lines when available. Accept `bestmove` without preceding analysis,
   including a book reply. Treat `bestmove (none)` as no move.
6. Send `stop` to request the best available move during search. Discard the result if
   the turn was canceled. Send `quit` when closing the connector.

Other supported limits include `go movetime 1000` and
`go wtime 60000 btime 60000 winc 1000 binc 1000`. Time values are milliseconds.
Unlike HTTP, UCI can emit intermediate analysis. Group `info` by depth and `multipv`,
and handle optional score, PV and timing fields. This engine ignores `ponderhit`.
Reserve pondering for adapters that explicitly support it.

## Acceptance checks for the proposed client

- [ ] Play a local game by keyboard and touch, including a promotion and an undo.
- [ ] With automatic analysis disabled, play a human move and verify the HTTP engine's
      reply appears exactly once in both the board history and server state.
- [ ] Import FEN, verify the empty history and restore a saved game after server restart.
- [ ] Handle an illegal move, a stale ID and an invalid depth without losing local moves.
- [ ] Reject late replies after undo, a new game or a switch of engine.
- [ ] Distinguish checkmate, stalemate and other draws. Render zero scores correctly.
- [ ] Test UCI readiness, normal completion, no legal moves, stop and shutdown.
- [ ] Pause a two-engine match and verify both positions agree before resuming.
- [ ] Record request IDs and elapsed times for diagnostics. Keep raw payload logging opt-in.
