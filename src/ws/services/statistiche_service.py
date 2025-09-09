# ws/services/statistiche_service.py
import statistics
from dataclasses import dataclass
from sklearn.linear_model import LinearRegression
import numpy as np
from sqlalchemy import asc

from src.model.Calciatore import Calciatore
from src.model.Quotazione import Quotazione
from src.model.Statistica import Statistica
from src.model.StatisticheSummary import StatisticheSummary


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

    def get_summary_statistics(self, id_calciatore, alpha=0.65):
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

        # Funzione per media esponenziale
        def exponential_smoothing(values, alpha):
            result = 0
            for v in values:
                result = alpha * v + (1 - alpha) * result
            return result

        mv_values = [stat.Mv for stat in statistiche]
        fm_values = [stat.Fm for stat in statistiche]
        gf_values = [stat.Gf for stat in statistiche]

        if n >= 4:
            # Usa media esponenziale per 4 o più stagioni
            media_voto = float(f"{exponential_smoothing(mv_values, alpha):.2f}")
            fanta_media_voto = float(f"{exponential_smoothing(fm_values, alpha):.2f}")
            gol = int(round(exponential_smoothing(gf_values, alpha)))
        else:
            # Usa media aritmetica per poche stagioni
            media_voto = float(f"{statistics.mean(mv_values):.2f}")
            fanta_media_voto = float(f"{statistics.mean(fm_values):.2f}")
            gol = int(round(statistics.mean(gf_values)))

        gol = max(0, gol)  # garantisce valore non negativo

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