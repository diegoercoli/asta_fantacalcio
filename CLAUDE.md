# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project overview

Italian Fantacalcio (fantasy football) auction-support tool. The pipeline ingests the official Fantacalcio Excel exports — current-season player quotations plus many seasons of player statistics — normalizes them into a SQLite DB, and exposes a Flask REST API that returns per-role quotations enriched with a forward-looking statistics summary (used during the live auction).

## Commands

Dependencies are listed (unpinned) in `requirements.txt`. There is no test suite. The committed `.venv/` was created on Windows (see `.venv/pyvenv.cfg` — `C:\Users\...`) and is not portable to Linux; recreate it locally if needed.

All modules use absolute `src....` imports, so the repo root must be on `PYTHONPATH`. Run things from the repo root with `python -m`, not by `cd`-ing into `src/`.

```bash
# Set up
python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt

# (Re)build the SQLite DB at data/db/fantacalcio.db from the parquet files.
# Delete the existing .db first — the script does NOT drop_all() and will
# happily insert duplicate rows on top of existing data.
rm -f data/db/fantacalcio.db && python -m src.utils.db_creation

# Run the Flask API. The canonical entry point is src/ws/app.py:create_app.
# (src/ws/__init__..py — yes, double dot — does `from app import create_app`
# which only resolves when src/ws is the cwd; prefer the explicit form.)
python -c "from src.ws.app import create_app; create_app().run(host='0.0.0.0', port=5000, debug=True)"

# Regenerate the parquet files from raw Excel (paths are resolved from the
# repo root, so run both from there). Do this before rebuilding the DB.
python -m src.utils.stats_loading      # data/dataframe/stats.parquet
python -m src.utils.update_quotazioni  # data/dataframe/quotazioni.parquet
```

Env vars read by the app: `FLASK_ENV` (`development`/`production`/`testing`/`default`), `HOST`, `PORT`, `SECRET_KEY`, `DATABASE_URL` (overrides the default `sqlite:///<repo>/data/db/fantacalcio.db`).

## Architecture

### Data pipeline (one-way, offline)

1. **Raw Excel** under `data/raw/` — `Quotazioni_Fantacalcio_Stagione_YYYY_YY.xlsx` (current-season quotations, columns include `Qt.I` initial cost and `Qt.A` current cost) and `statistiche_italia/Statistiche_Fantacalcio_Stagione_YYYY_YY_Italia.xlsx` (per-season stats with sheets `Tutti`, `Portieri`, `Difensori`, `Centrocampisti`, `Attaccanti`).
2. **Parquet** under `data/dataframe/` (`quotazioni.parquet`, `stats.parquet`) — intermediate format produced by `src/utils/stats_loading.py`, `src/utils/update_quotazioni.py` and `notebook/stats_loading.ipynb`. Both Excel exports use `header=1` (first row is a banner). The stats loader globs `Statistiche_*.xlsx` (so other spreadsheets dropped in that folder are ignored) and validates that for each season `rows(Tutti) == sum(rows of position sheets)` and that all seasons have matching column counts. `update_quotazioni.py` picks the **latest** `Quotazioni_Fantacalcio_Stagione_*.xlsx` under `data/raw/` — adding a new season's file is enough, no code change needed.
3. **SQLite** at `data/db/fantacalcio.db` — built by `src/utils/db_creation.py`. It registers a `PRAGMA foreign_keys=ON` connect-event listener; this is required for SQLite to actually enforce the model `ForeignKey` constraints.

### ORM model — one shared declarative `Base`

`src/model/Base.py` defines a single `Base = declarative_base()` that every model imports. There must be exactly one `Base` instance across the project — `db_creation.py` calls `Base.metadata.create_all(engine)`, so any model accidentally bound to its own `declarative_base()` would silently be left out of the schema. Several files re-import `declarative_base` but only the import from `src.model.Base` is load-bearing; don't introduce a second `Base`.

Schema (Italian domain terms — kept as-is):

- `Calciatore` (player) — `Id`, `Nome`, `AnnoNascita`
- `Squadra` (team) — `Id`, `Nome`
- `Stagione` (season) — `IdStagione` (string PK like `"2023_24"`)
- `Quotazione` (current-season auction quotation) — FKs to `Calciatore` and `Squadra`; fields `Ruolo`, `CostoIniziale`, `CostoAttuale`. `Ruolo` is a comma-separated string like `"A"` or `"D,E"`, which is why services filter with `Ruolo.ilike(f"%{role}%")` rather than `==`.
- `Statistica` — one row per player per season. Two DB columns contain `+`/`-` characters and are mapped under different Python names: `R_plus = Column("R+", ...)` and `R_minus = Column("R-", ...)`.

`Quotazione` additionally carries a non-persisted `statistiche_summary` attribute (a `StatisticheSummary` dataclass instance). It is populated by the route handler after the DB query and serialized via a custom `fields.Method` in `QuotazioneSchema` — it is not a column.

### Web service layer (`src/ws/`)

- `app.py:create_app(config_name)` — Flask application factory. Initializes the single `db = SQLAlchemy()` from `extensions.py`, registers blueprints, registers error handlers, and calls `db.create_all()` on startup. Blueprint imports happen *inside* `create_app` to break a circular import with the models.
- `routes/` — five blueprint factories (`create_{quotazioni,squadre,statistiche,health,calciatori}_blueprint`), all mounted at `/api`.
- Endpoints backing the frontend's analytics page: `GET /api/calciatori?search=&limit=` (search within the current auction pool, `limit` 1–50 default 20) and `GET /api/statistiche/confronto?ids=a,b,c` (1–5 players, per-season `serie` with **all** metrics so the client switches criterion without refetching, plus the `stagioni` union used as chart X axis and the `metriche` catalogue in `statistiche_service.METRICHE_CONFRONTO`). Unknown ids come back in `non_trovati`, not as an error. The `serie` entries expose `R+`/`R-` under those exact JSON keys via `data_key` in `ConfrontoSchema`. Model classes are passed into the service constructors by the factories rather than imported globally inside the services.
- `services/StatisticheService.get_summary_statistics` is the core auction signal: drops junk seasons (`Mv > 0 and Pv > 10`), then for ≥4 seasons applies exponential smoothing with `alpha=0.65` over `Mv` (media voto), `Fm` (fantamedia) and `Gf` (goals); for <4 seasons falls back to arithmetic mean. The `alpha` is the recency weight (higher = more weight to the most recent season) and tuning it changes which players the API surfaces. A commented-out linear-regression variant is kept below for reference — don't delete it without checking with the user.
- `schemas/` — `marshmallow-sqlalchemy` auto-schemas. `QuotazioneSchema` nests `CalciatoreSchema` + `SquadraSchema` and adds the synthetic `statistiche_summary` field.

### Frontend companion repo

The Vue 3 UI lives **outside this repo** at `../frontend_fantacalcio/frontend_asta` and is **not under version control**. Vite proxies `/api` → `http://localhost:5000`, so the Flask app must be running for it to show data. Changing a response shape here breaks it silently — the analytics page and the row-hover popover both depend on the `confronto` contract above.

### Known quirks to be aware of

- `src/ws/routes/quotazioni.py` registers `/<role>/quotazioni` **after** a `return quotazioni_bp` inside the same factory, so that route is unreachable as written. Only `/<role>/quotazioni_stats` is actually wired up.
- `src/ws/__init__..py` (double dot) is not a real package init — it's a runnable entry point relying on cwd-based imports. Treat `src/ws/app.py:create_app` as canonical.
- `data/db/fantacalcio.db` is committed; the `db_creation.py` script appends without truncating, so delete the file before regenerating.
