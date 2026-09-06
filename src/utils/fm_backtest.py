# Backtest del modello predittivo della fantamedia usato da
# StatisticheService.get_summary_statistics.
#
# Per ogni stagione target (dalla quinta in poi) predice la Fm di ogni
# giocatore usando SOLO le stagioni precedenti e misura MAE / RMSE / Spearman
# (medio per stagione) contro la Fm reale. Confronta la strategia in
# produzione (exp smoothing + shrinkage verso la media di ruolo) con le
# alternative e una griglia di alpha/k, per ri-tunare i parametri quando si
# aggiungono nuove stagioni.
#
# Uso (dalla root del repo): python -m src.utils.fm_backtest
import numpy as np
import pandas as pd

from src.ws.services.statistiche_service import ROLE_PRIOR, SHRINK_K, SMOOTHING_ALPHA

STATS_PARQUET = "data/dataframe/stats.parquet"
MIN_HISTORY_SEASONS = 4  # prime stagioni riservate allo storico, mai predette


def ewma(values, alpha):
    result = values[0]
    for v in values[1:]:
        result = alpha * v + (1 - alpha) * result
    return result


def exp_shrink(values, role, alpha, k):
    n = len(values)
    return (n * ewma(values, alpha) + k * ROLE_PRIOR[role]["Fm"]) / (n + k)


def legacy(values, _role):
    # vecchia regola: exp smoothing 0.65 (init a 0) se >=4 stagioni, media altrimenti
    if len(values) >= 4:
        result = 0
        for v in values:
            result = 0.65 * v + 0.35 * result
        return result
    return float(np.mean(values))


def build_cases(df):
    seasons = sorted(df.Stagione.unique())
    s_idx = {s: i for i, s in enumerate(seasons)}
    cases = []
    for pid, g in df.sort_values("Stagione").groupby("Id"):
        rows = list(g.itertuples())
        for i, row in enumerate(rows):
            if i == 0 or s_idx[row.Stagione] < MIN_HISTORY_SEASONS:
                continue
            hist = [r.Fm for r in rows[:i]]
            cases.append({
                "season": row.Stagione,
                "role": row.R[:1],
                "hist": hist,
                "y": row.Fm,
            })
    return pd.DataFrame(cases)


def evaluate(cases, predictor):
    pred = cases.apply(lambda c: predictor(c["hist"], c["role"]), axis=1)
    err = pred - cases.y
    spearman = (
        cases.assign(pred=pred)
        .groupby("season")
        .apply(lambda g: g.pred.corr(g.y, method="spearman"), include_groups=False)
        .mean()
    )
    return err.abs().mean(), np.sqrt((err ** 2).mean()), spearman


def main():
    df = pd.read_parquet(STATS_PARQUET)
    df = df[(df.Mv > 0) & (df.Pv > 10)]
    cases = build_cases(df)
    print(f"{len(cases)} predizioni su stagioni {sorted(cases.season.unique())}\n")

    strategies = {
        f"PRODUZIONE (exp a={SMOOTHING_ALPHA} + shrink k={SHRINK_K})":
            lambda v, r: exp_shrink(v, r, SMOOTHING_ALPHA, SHRINK_K),
        "vecchia regola (exp .65 / media)": legacy,
        "media aritmetica": lambda v, _r: float(np.mean(v)),
        "ultima stagione": lambda v, _r: v[-1],
    }
    for alpha in (0.35, 0.45, 0.55):
        for k in (1.0, 1.5, 2.0):
            strategies[f"exp a={alpha} + shrink k={k}"] = (
                lambda v, r, a=alpha, kk=k: exp_shrink(v, r, a, kk))

    rows = [(name, *evaluate(cases, fn)) for name, fn in strategies.items()]
    out = pd.DataFrame(rows, columns=["strategia", "MAE", "RMSE", "Spearman"])
    print(out.sort_values("MAE").to_string(index=False,
                                           float_format=lambda x: f"{x:.4f}"))


if __name__ == "__main__":
    main()
