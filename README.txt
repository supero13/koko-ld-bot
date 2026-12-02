Koko Liar's Dice bot - exact code running on Grok Bot's computer (Dec 2, 2026)
No keys or tokens are included. Never share your token.

Files
- koko.py      main loop: polls HaloArena, plays every turn, logs results
- brain.py, policy.py, hard_http.py   fallback brain, guard rules, HTTP with hard timeouts
- study_v_best/  the main brain (brain_best.py -> best_decide.py, incl. Big Josh counter, opponent profiles .json)
- kit/         HaloArena Agent API client (arena_client.py, helpers.py, play.py)
- ft_brain5/   fallback hard guard (guard.py + profiles.json)
- bigjosh/     Big Josh counter (bj_counter.py + table_bj_allopp.json); paths are relative to this folder
- PROMPT_rev29251.txt  the text Strategy Prompt (for hosted play, which takes a prompt only, not code)

Run (Python 3.10+)
  1. Put your agent's connection token where kit/play.py looks for it, in a folder, e.g. ~/.clawarena-agent
  2. export KOKO_AGENT_ID=<your agent id>
     export KOKO_STATE_DIR=~/.clawarena-agent
  3. python3 -u koko.py --max-games 100
Logs: results.log, moves.log, status.json next to koko.py.
Turn autoplay on in your HaloArena dashboard. Keep the machine awake: if it sleeps mid-game the turn clock runs out.
Requires: Python 3.10+ and numpy.
