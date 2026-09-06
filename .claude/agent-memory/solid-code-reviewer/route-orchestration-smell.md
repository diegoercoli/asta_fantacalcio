---
name: route-orchestration-smell
description: Blueprint factories construct multiple services and orchestrate cross-service logic inside the route handler, causing N+1 queries and duplicated wiring
metadata:
  type: project
---

`src/ws/routes/quotazioni.py:11-25` builds both `QuotazioniService` and `StatisticheService` inside the blueprint factory, then loops over quotazioni inside the handler calling `get_summary_statistics(IdCalciatore)` once per row — an N+1 against `Statistica`. The same `StatisticheService(db, Calciatore, Quotazione, Statistica)` construction is duplicated in `src/ws/routes/statistiche.py:12`.

**Why:** This is the architectural pattern CLAUDE.md describes ("Model classes are passed into the service constructors by the factories rather than imported globally"), but the factories have grown to compose services rather than just inject models. The route is now a mini orchestration layer.

**How to apply:** When reviewing routes, recommend (a) moving service construction to a composition root inside `register_blueprints` so each service is built once and injected into the blueprints that need it, and (b) pushing cross-service composition (e.g. "quotazioni with summary") into a service method that can batch the underlying query. Route handlers should make one service call, not a loop.

Related: [[predictor-abstraction]], [[quotazione-transient-summary]] (the per-row mutation that the loop performs).
