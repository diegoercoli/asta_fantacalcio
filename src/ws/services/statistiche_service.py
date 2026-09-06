# ws/services/statistiche_service.py
import statistics
from dataclasses import dataclass
from sklearn.linear_model import LinearRegression
import numpy as np
from sqlalchemy import asc
from sqlalchemy.orm import joinedload

from src.model.Calciatore import Calciatore
from src.model.Quotazione import Quotazione
from src.model.Statistica import Statistica
from src.model.StatisticheSummary import StatisticheSummary

# Ordered list of the criteria selectable in the frontend comparison chart.
# `key` matches the field name inside each element of `serie`; `decimali` drives
# the client-side formatting. Order is part of the agreed API contract.
METRICHE_CONFRONTO = [
    {"key": "Mv", "label": "Media voto", "decimali": 2},
    {"key": "Fm", "label": "Fantamedia", "decimali": 2},
    {"key": "Gf", "label": "Gol fatti", "decimali": 0},
    {"key": "Ass", "label": "Assist", "decimali": 0},
    {"key": "Pv", "label": "Partite giocate", "decimali": 0},
    {"key": "Gs", "label": "Gol subiti", "decimali": 0},
    {"key": "Rp", "label": "Rigori parati", "decimali": 0},
    {"key": "Rc", "label": "Rigori calciati", "decimali": 0},
    {"key": "R+", "label": "Rigori segnati", "decimali": 0},
    {"key": "R-", "label": "Rigori sbagliati", "decimali": 0},
    {"key": "Amm", "label": "Ammonizioni", "decimali": 0},
    {"key": "Esp", "label": "Espulsioni", "decimali": 0},
    {"key": "Au", "label": "Autogol", "decimali": 0},
]

# Max number of players that can be compared in a single request.
MAX_CALCIATORI_CONFRONTO = 5

# Parametri del modello predittivo del summary, scelti via backtest sulle
# stagioni 2019-20 → 2025-26 (predizione della Fm di ogni stagione usando solo
# le precedenti): exponential smoothing con alpha=0.45 + shrinkage verso la
# media di ruolo con peso k=1.5 batte la vecchia regola (alpha=0.65 / media
# aritmetica) su MAE (0.320 vs 0.347), Spearman (0.694 vs 0.670) e in tutte e
# 7 le stagioni di test. Vale anche per Mv e Gf.
SMOOTHING_ALPHA = 0.45
SHRINK_K = 1.5

# Prior per ruolo: medie storiche 2015-16 → 2025-26 delle stagioni valide
# (Mv > 0, Pv > 10). Molto stabili di anno in anno.
ROLE_PRIOR = {
    "P": {"Mv": 6.18, "Fm": 4.89, "Gf": 0.0},
    "D": {"Mv": 5.88, "Fm": 5.92, "Gf": 0.97},
    "C": {"Mv": 5.97, "Fm": 6.20, "Gf": 2.30},
    "A": {"Mv": 5.99, "Fm": 6.68, "Gf": 6.22},
}


class StatisticheService:
    """Service class for statistiche-related operations"""

    def __init__(self, db, Calciatore, Quotazione, Statistica):
        self.db = db
        self.Calciatore = Calciatore
        self.Quotazione = Quotazione
        self.Statistica = Statistica

    def get_statistiche_by_role(self, role):
        """Get statistics for players by role"""
        # Find calciatori with the given name and role in quotazioni
        calciatori_ids = (
            self.db.session.query(self.Quotazione.IdCalciatore)
            .join(self.Calciatore, self.Quotazione.IdCalciatore == self.Calciatore.Id)
            .filter(self.Quotazione.Ruolo.ilike(f"%{role}%"))
            .distinct()
            .all()
        )

        if not calciatori_ids:
            return []

        # Extract IDs from the result tuples
        ids = [id_tuple[0] for id_tuple in calciatori_ids]

        # Get statistics for these players
        statistiche = (
            self.db.session.query(self.Statistica)
            .filter(self.Statistica.IdCalciatore.in_(ids))
            .all()
        )

        return [stat for stat in statistiche]

    def get_statistiche_by_role_and_name(self, role, nome):
        """Get statistics for players by role and name"""
        # Find calciatori with the given name and role in quotazioni
        calciatori_ids = (
            self.db.session.query(self.Quotazione.IdCalciatore)
            .join(self.Calciatore, self.Quotazione.IdCalciatore == self.Calciatore.Id)
            .filter(self.Calciatore.Nome.ilike(f"%{nome}%"))
            .filter(self.Quotazione.Ruolo.ilike(f"%{role}%"))
            .distinct()
            .all()
        )

        if not calciatori_ids:
            return []

        # Extract IDs from the result tuples
        ids = [id_tuple[0] for id_tuple in calciatori_ids]

        # Get statistics for these players
        statistiche = (
            self.db.session.query(self.Statistica)
            .filter(self.Statistica.IdCalciatore.in_(ids))
            .all()
        )

        return [stat for stat in statistiche]

    def get_statistiche_by_id(self, id_calciatore):
        # Get statistics for these players
        statistiche = (
            self.db.session.query(self.Statistica)
            .filter(self.Statistica.IdCalciatore == id_calciatore)
            .join(self.Calciatore, self.Statistica.IdCalciatore == self.Calciatore.Id)
            .order_by(asc(self.Statistica.IdStagione))
            .all()
        )
        return [stat for stat in statistiche]

    def get_metriche_confronto(self):
        """Ordered criteria the frontend can plot (part of the API contract)."""
        return METRICHE_CONFRONTO

    def get_confronto(self, ids):
        """Build the per-season comparison for the given calciatore ids.

        Runs exactly three queries (calciatori, quotazioni + squadra, statistiche)
        regardless of how many ids are requested, so the single-id hover popover
        stays cheap and there is no N+1.

        Returns a dict with:
          - `data`: one entry per found player, in the requested order, each with
            his `serie` (only seasons actually played, i.e. Pv > 0, ascending)
          - `stagioni`: ascending union of the seasons present in the series
          - `non_trovati`: requested ids with no matching calciatore
        """
        calciatori_by_id = {
            calciatore.Id: calciatore
            for calciatore in (
                self.db.session.query(self.Calciatore)
                .filter(self.Calciatore.Id.in_(ids))
                .all()
            )
        }

        quotazioni_by_id = {
            quotazione.IdCalciatore: quotazione
            for quotazione in (
                self.db.session.query(self.Quotazione)
                .options(joinedload(self.Quotazione.squadra))
                .filter(self.Quotazione.IdCalciatore.in_(ids))
                .all()
            )
        }

        statistiche = (
            self.db.session.query(self.Statistica)
            .filter(self.Statistica.IdCalciatore.in_(ids))
            .filter(self.Statistica.Pv > 0)
            .order_by(
                asc(self.Statistica.IdCalciatore), asc(self.Statistica.IdStagione)
            )
            .all()
        )

        serie_by_id = {}
        for statistica in statistiche:
            serie_by_id.setdefault(statistica.IdCalciatore, []).append(statistica)

        data = []
        non_trovati = []
        stagioni = set()

        for id_calciatore in ids:
            calciatore = calciatori_by_id.get(id_calciatore)
            if calciatore is None:
                non_trovati.append(id_calciatore)
                continue

            quotazione = quotazioni_by_id.get(id_calciatore)
            serie = serie_by_id.get(id_calciatore, [])
            stagioni.update(statistica.IdStagione for statistica in serie)

            data.append({
                "Id": calciatore.Id,
                "Nome": calciatore.Nome,
                "Ruolo": quotazione.Ruolo if quotazione else None,
                "Squadra": (
                    quotazione.squadra.Nome
                    if quotazione is not None and quotazione.squadra is not None
                    else None
                ),
                "serie": serie,
            })

        return {
            "data": data,
            "stagioni": sorted(stagioni),
            "non_trovati": non_trovati,
        }

    def get_summary_statistics(self, id_calciatore, alpha=SMOOTHING_ALPHA,
                               shrink=SHRINK_K):
        statistiche = self.get_statistiche_by_id(id_calciatore)
        # Filtra stagioni inutili
        statistiche = [stat for stat in statistiche if stat.Mv > 0 and stat.Pv > 10]

        n = len(statistiche)

        if n == 0:
            return StatisticheSummary(
                id_calciatore=id_calciatore,
                media_voto=0.0,
                fanta_media_voto=0.0,
                n_seasons=0,
                gol=0
            )

        # Ruolo dalla stagione più recente; prior medio tra i ruoli se assente.
        role = (statistiche[-1].R or "").strip()[:1]
        prior = ROLE_PRIOR.get(role) or {
            key: statistics.mean(p[key] for p in ROLE_PRIOR.values())
            for key in ("Mv", "Fm", "Gf")
        }

        def predict(values, prior_value):
            # Media esponenziale inizializzata al primo valore (pesi che
            # sommano a 1), poi contrazione verso il prior di ruolo: con poche
            # stagioni pesa il prior, con tante pesa lo storico del giocatore.
            result = values[0]
            for v in values[1:]:
                result = alpha * v + (1 - alpha) * result
            return (n * result + shrink * prior_value) / (n + shrink)

        media_voto = float(f"{predict([s.Mv for s in statistiche], prior['Mv']):.2f}")
        fanta_media_voto = float(f"{predict([s.Fm for s in statistiche], prior['Fm']):.2f}")
        gol = max(0, int(round(predict([s.Gf for s in statistiche], prior['Gf']))))

        return StatisticheSummary(
            id_calciatore=id_calciatore,
            media_voto=media_voto,
            fanta_media_voto=fanta_media_voto,
            n_seasons=n,
            gol=gol
        )

    """" 
    def get_summary_statistics(self, id_calciatore):
        statistiche = self.get_statistiche_by_id(id_calciatore)
        statistiche = [statistica for statistica in statistiche if statistica.Mv > 0 and statistica.Pv > 10]


        n = len(statistiche)

        if n == 0:
            # Handle empty case
            return StatisticheSummary(
                id_calciatore=id_calciatore,
                media_voto=0.0,
                fanta_media_voto=0.0,
                n_seasons=0,
                gol=0
            )

        if n <= 3:
            # Use simple mean for small datasets
            media_voto = statistics.mean([statistica.Mv for statistica in statistiche])
            fanta_media_voto = statistics.mean([statistica.Fm for statistica in statistiche])
            gol = int(statistics.mean([statistica.Gf for statistica in statistiche]))
        else:
            # Use linear regression for prediction with more data points
            # Assuming we want to predict based on chronological order or match number
            X = np.array(range(len(statistiche))).reshape(-1, 1)  # Match indices as features

            # Prepare target variables
            mv_values = np.array([statistica.Mv for statistica in statistiche])
            fm_values = np.array([statistica.Fm for statistica in statistiche])
            gf_values = np.array([statistica.Gf for statistica in statistiche])

            # Create and fit linear regression models
            mv_model = LinearRegression()
            fm_model = LinearRegression()
            gf_model = LinearRegression()

            mv_model.fit(X, mv_values)
            fm_model.fit(X, fm_values)
            gf_model.fit(X, gf_values)

            # Predict next value (or use current trend)
            next_match_idx = np.array([[len(statistiche)]])

            media_voto = float(f"{mv_model.predict(next_match_idx)[0]:.2f}")
            fanta_media_voto = float(f"{fm_model.predict(next_match_idx)[0]:.2f}")
            gol = int(gf_model.predict(next_match_idx)[0])

            # Ensure gol is non-negative (goals can't be negative)
            gol = max(0.0, gol)

        # Return custom object with required fields
        return StatisticheSummary(
            id_calciatore=id_calciatore,
            media_voto=media_voto,
            fanta_media_voto=fanta_media_voto,
            n_seasons=n,
            gol=gol
        )
    """