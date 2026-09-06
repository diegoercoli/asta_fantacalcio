---
name: quotazione-transient-summary
description: Quotazione carries a non-persisted statistiche_summary; the current implementation has a hidden post-DB-load AttributeError bug and mixes concerns
metadata:
  type: project
---

`src/model/Quotazione.py:23-49` defines `statistiche_summary` as a property with a setter that accepts `StatisticheSummary | dict | None` and a backing `_statistiche_summary` initialized in `__init__`.

**Why:** CLAUDE.md states this attribute is "populated by the route handler after the DB query and serialized via a custom `fields.Method` in `QuotazioneSchema` — it is not a column." That intent is correct; the implementation is not.

**How to apply:** Two real problems to flag:
1. SQLAlchemy hydrates objects via `__new__`, bypassing `__init__`, so `_statistiche_summary` is unset on DB-loaded instances. `QuotazioneSchema.get_statistiche_summary` reads it without guarding — every caller that doesn't explicitly assign will AttributeError. Fix with `@sqlalchemy.orm.reconstructor` or a class-level default `statistiche_summary = None`.
2. The isinstance ladder (StatisticheSummary | dict | None) imports `StatisticheSummary` into the ORM layer for no real caller's benefit — only `quotazioni.py:25` assigns, and it assigns a `StatisticheSummary` directly. Drop the setter; drop the import.

The cleanest long-term shape is a presentation DTO (`QuotazioneWithSummary`) so the ORM entity never carries transient view state.

Related: [[predictor-abstraction]] (what produces the summary), [[route-orchestration-smell]] (where the assignment happens).
