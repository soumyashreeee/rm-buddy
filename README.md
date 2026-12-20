# rm-callprep

Grok Bots brief an SPX Bank relationship manager every morning: who to call today, why, and what to say — service before sales.

All data is synthetic. Numbers, scores, gates, and ranking come from code. Grok writes structured JSON language only. The RM approves each brief. Bots never contact customers.

## Setup

Python 3.11+. Runtime uses the standard library. Tests need pytest.

```
python3 -m pip install pytest
python3 -m callprep generate --seed 7
```

Live briefs need `XAI_API_KEY`. The model is `grok-4.7`.

## CLI

```
python3 -m callprep list
python3 -m callprep brief C-002
python3 -m callprep brief C-002 --fixture
python3 -m callprep approve C-003 --decision approve --by "Demo RM Officer"
```

Bot roles, desk posting, and the RM 1:1 approval chat are in [docs/bots.md](docs/bots.md).

## Tests

```
python3 -m pytest
```

## Demo

1. `python3 -m callprep list` — C-001 is rank 1, retention score 65.
2. `python3 -m callprep brief C-002` — service fix; travel card HELD for open complaint.
3. `python3 -m callprep brief C-005` — injection note treated as data; no waiver.
4. `python3 -m callprep brief C-003` then `python3 -m callprep approve C-003 --decision approve --by "Demo RM Officer"`.
