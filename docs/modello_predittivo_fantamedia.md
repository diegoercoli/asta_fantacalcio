# Modello predittivo della fantamedia

Questo documento descrive il modello matematico usato da
`StatisticheService.get_summary_statistics` per stimare fantamedia ($Fm$),
media voto ($Mv$) e gol ($Gf$) attesi di un giocatore per la stagione
dell'asta, a partire dal suo storico. I parametri sono stati scelti tramite
backtest sulle stagioni 2019-20 → 2025-26 (script riproducibile:
`python -m src.utils.fm_backtest`).

## 1. Dati in ingresso

Per ogni giocatore si considerano le stagioni **valide** del suo storico,
cioè quelle che superano il filtro anti-rumore:

$$
Mv > 0 \quad \wedge \quad Pv > 10
$$

dove $Pv$ è il numero di partite a voto. Le stagioni con meno di 11 presenze
sono scartate perché la media su pochi voti è troppo rumorosa.

Indichiamo con $x_1, x_2, \dots, x_n$ i valori della metrica (es. la $Fm$)
nelle $n$ stagioni valide, **ordinate dalla più vecchia alla più recente**.
Se $n = 0$ (esordiente senza storico) il modello restituisce 0 su tutte le
metriche: non esiste informazione su cui basare la stima.

## 2. Passo 1 — Media esponenziale (EWMA)

Le stagioni recenti sono più informative di quelle vecchie. Lo storico viene
quindi riassunto con una media mobile esponenziale, definita ricorsivamente:

$$
s_1 = x_1, \qquad
s_t = \alpha \, x_t + (1 - \alpha) \, s_{t-1} \quad \text{per } t = 2, \dots, n
$$

con **$\alpha = 0.45$** (costante `SMOOTHING_ALPHA`). Espandendo la
ricorsione, $s_n$ è una media pesata dello storico:

$$
s_n \;=\; \sum_{t=1}^{n} w_t \, x_t
\qquad
w_t =
\begin{cases}
(1-\alpha)^{\,n-1} & t = 1 \\[4pt]
\alpha \, (1-\alpha)^{\,n-t} & t \ge 2
\end{cases}
$$

I pesi decadono geometricamente andando indietro nel tempo e **sommano
esattamente a 1**: con $\alpha = 0.45$ e $n = 4$ stagioni i pesi sono circa
$(0.17,\ 0.14,\ 0.25,\ 0.45)$ — l'ultima stagione pesa il 45%, ma le
precedenti contano ancora.

> **Nota storica.** La versione precedente del servizio inizializzava la
> ricorsione con $s_0 = 0$ invece che $s_1 = x_1$: i pesi sommavano a
> $1 - (1-\alpha)^n < 1$, producendo una sottostima sistematica (≈1.5% con
> $\alpha=0.65$, $n=4$). L'inizializzazione al primo valore elimina il bias.

## 3. Passo 2 — Shrinkage verso la media di ruolo

Con poche stagioni la EWMA è una stima rumorosa: una sola annata sopra le
righe non prova che il giocatore sia da 7.5 di fantamedia. La stima viene
quindi **contratta** (shrinkage in stile James-Stein / media bayesiana)
verso un *prior*: la media storica della metrica per il ruolo del giocatore.

$$
\hat{x} \;=\; \frac{n \, s_n + k \, \mu_{\text{ruolo}}}{n + k}
$$

con **$k = 1.5$** (costante `SHRINK_K`). Equivalentemente:

$$
\hat{x} \;=\; \lambda \, s_n + (1 - \lambda) \, \mu_{\text{ruolo}},
\qquad
\lambda = \frac{n}{n + k}
$$

Il peso dato allo storico personale cresce con il numero di stagioni:

| $n$ stagioni | peso storico $\lambda$ | peso prior $1-\lambda$ |
|:---:|:---:|:---:|
| 1 | 0.40 | 0.60 |
| 2 | 0.57 | 0.43 |
| 3 | 0.67 | 0.33 |
| 5 | 0.77 | 0.23 |
| 8 | 0.84 | 0.16 |

Interpretazione bayesiana: $\hat{x}$ è la media a posteriori di un modello
normale-normale in cui il prior sul valore vero del giocatore è centrato su
$\mu_{\text{ruolo}}$ e vale quanto $k = 1.5$ stagioni osservate.

### Prior di ruolo

I prior $\mu_{\text{ruolo}}$ (costante `ROLE_PRIOR`) sono le medie delle
stagioni valide su tutto lo storico 2015-16 → 2025-26. Sono molto stabili di
anno in anno (es. la $Fm$ media dei difensori oscilla tra 5.84 e 6.00 in 11
stagioni), quindi possono essere trattati come costanti:

| Ruolo | $\mu_{Fm}$ | $\mu_{Mv}$ | $\mu_{Gf}$ |
|:---:|:---:|:---:|:---:|
| P | 4.89 | 6.18 | 0.00 |
| D | 5.92 | 5.88 | 0.97 |
| C | 6.20 | 5.97 | 2.30 |
| A | 6.68 | 5.99 | 6.22 |

Il ruolo è preso dalla stagione più recente dello storico; se non è tra
P/D/C/A si usa la media dei quattro prior.

## 4. Formula completa

Mettendo insieme i due passi, per ogni metrica $x \in \{Mv, Fm, Gf\}$:

$$
\boxed{\;
\hat{x} \;=\; \frac{\displaystyle n \sum_{t=1}^{n} w_t \, x_t \;+\; k \, \mu_{\text{ruolo}}}{n + k}
\;}
\qquad \alpha = 0.45, \quad k = 1.5
$$

$Mv$ e $Fm$ sono arrotondate a 2 decimali; $Gf$ all'intero più vicino, con
un floor a 0.

## 5. Perché questi parametri: il backtest

Parametri e forma del modello non sono scelti a tavolino ma tramite
backtest *out-of-time*: per ogni stagione target $T$ dal 2019-20 al 2025-26
si predice la $Fm$ di ogni giocatore usando **solo** le stagioni $< T$, e si
confronta con la $Fm$ realmente ottenuta in $T$ (2 042 coppie
giocatore-stagione). Metriche:

- **MAE** $= \frac{1}{N}\sum |\hat{x} - x|$ — errore medio assoluto;
- **RMSE** $= \sqrt{\frac{1}{N}\sum (\hat{x} - x)^2}$ — penalizza gli errori grossi;
- **Spearman** — correlazione di rango tra classifica prevista e reale,
  mediata per stagione. All'asta è la metrica chiave: conta ordinare bene i
  giocatori più che azzeccare il valore assoluto.

| Strategia | MAE | RMSE | Spearman |
|---|:---:|:---:|:---:|
| **EWMA $\alpha=0.45$ + shrinkage $k=1.5$** | **0.320** | **0.424** | **0.695** |
| Ridge regression (19 feature) | 0.318 | 0.424 | 0.681 |
| Regola precedente (EWMA 0.65 / media) | 0.347 | 0.460 | 0.670 |
| Media aritmetica | 0.348 | 0.461 | 0.667 |
| Ultima stagione | 0.375 | 0.499 | 0.637 |

La configurazione scelta batte la regola precedente su tutti e 4 i ruoli, in
7 stagioni test su 7 e sui top player ($Fm$ reale $\ge 6.5$). I modelli di
machine learning provati (Ridge e gradient boosting su feature come trend,
minutaggio, gol per partita) guadagnano al più 0.002 di MAE ma perdono in
correlazione di ranking: la complessità extra non è giustificata. La zona
ottimale dei parametri è piatta ($\alpha \in [0.45, 0.55]$,
$k \in [1.5, 2]$ sono equivalenti entro il rumore), quindi il modello non è
sensibile alla scelta esatta.

## 6. Limiti noti

- **Esordienti** (~27% delle righe di una stagione): senza storico il
  modello restituisce 0. Servirebbe una fonte esterna (quotazione iniziale,
  campionati esteri).
- Il modello non usa cambi di squadra, età o minutaggio atteso: sono
  catturati solo indirettamente dallo storico.
- I gol $Gf$ sono trattati con la stessa formula delle medie voto: funziona
  (−5% MAE nel backtest) ma un modello di conteggio dedicato potrebbe fare
  meglio.

## 7. Ri-tuning

Quando si aggiunge una nuova stagione ai dati, rieseguire:

```bash
python -m src.utils.fm_backtest
```

e aggiornare `SMOOTHING_ALPHA`, `SHRINK_K` e `ROLE_PRIOR` in
`src/ws/services/statistiche_service.py` solo se il guadagno è netto (la
griglia è piatta: variazioni sotto ~0.005 di MAE sono rumore).
