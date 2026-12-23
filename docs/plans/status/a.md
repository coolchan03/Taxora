# Workstream A status

A0 done: named boxes and saved entries. For builders B and C: put `ENTRY_TABLES`, `ENTRY_CAPTIONS` and `ENTRY_CHOICES` in your
state module (see `taxora/entry_state_tables.py`); no change to `entry_states.py` is needed. One-line change outside the state
screen: `taxora/ui/workspace.py` passes itself to `open_states` so the screen can save.
