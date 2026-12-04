"""
Синтетический эксперимент: нужен ли ML для раннего предупреждения о срыве речного завоза.

Сезон: день 0 = 1 мая, 153 дня (до 30 сентября).
Цель Y: упадёт ли уровень на лимитирующем перекате ниже критического
(осадка гружёного судна + запас) в окне [1 июля .. 15 сентября].
Решение принимается 1 июля (день 61) по данным, доступным на эту дату.

Методы:
  asis  - «как сейчас»: срыв фиксируется по факту, превентивных мер нет
  rule  - правило: тревога, если уровень на 1 июля ниже порога (порог подбирается на истории)
  phys  - рецессионная модель + Монте-Карло дождей (почти без обучения, только климатология)
  logit - логистическая регрессия на признаках
  gbm   - градиентный бустинг на признаках
Стоимости (допущение): превентивная мера = 1, пропуск срыва (экстренная авиация) = 5.
"""
import numpy as np, json, sys
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score, brier_score_loss

T, D0, DEND = 153, 61, 137
C_FA, C_MISS = 1.0, 5.0


def river_params(rng):
    base = rng.uniform(2.0, 2.4)
    return dict(base=base, amp=rng.uniform(3.0, 4.5), tp=rng.uniform(18, 30),
                k_mu=rng.uniform(0.016, 0.022), rain_rate=rng.uniform(0.06, 0.09),
                rain_mag=rng.uniform(0.3, 0.45), hc=base + rng.uniform(0.15, 0.35))


def simulate(n, rp, rng, snow_mu=0.0, k_shift=0.0, rain_scale=1.0):
    t = np.arange(T)
    S = rng.lognormal(snow_mu, 0.3, n)                  # снегозапас (известен к маю)
    k = np.clip(rng.normal(rp['k_mu'] + k_shift, 0.008, n), 0.015, None)
    H = np.empty((n, T)); R = np.empty(n)
    for i in range(n):
        h = rp['base'] + rp['amp'] * S[i] * np.where(
            t < rp['tp'], np.exp(-((t - rp['tp']) / 8.0) ** 2), np.exp(-k[i] * (t - rp['tp'])))
        ev = rng.random(T) < rp['rain_rate'] * rain_scale
        mags = rng.exponential(rp['rain_mag'], T) * ev
        rain = np.zeros(T); acc = 0.0
        for d in range(T):
            acc = acc * np.exp(-0.12) + mags[d]; rain[d] = acc
        R[i] = mags[D0:DEND].sum()
        noise = np.zeros(T); e = 0.0
        for d in range(T):
            e = 0.8 * e + rng.normal(0, 0.04); noise[d] = e
        H[i] = h + rain + noise
    Y = (H[:, D0 + 1:DEND].min(1) < rp['hc']).astype(int)
    # сезонный прогноз осадков Росгидромета: слабая предсказательная сила
    Rf = R + rng.normal(0, R.std() * 1.0 + 1e-6, n)
    return dict(H=H, S=S, R=R, Rf=Rf, Y=Y)


def observe(H, rng, miss=0.0):
    """Наблюдения гидропоста до дня D0 включительно, с пропусками (интерполяция назад)."""
    Ho = H[:, :D0 + 1].copy()
    if miss > 0:
        m = rng.random(Ho.shape) < miss
        m[:, 0] = False
        Ho[m] = np.nan
        for i in range(len(Ho)):            # последнее известное значение (LOCF)
            for d in range(1, Ho.shape[1]):
                if np.isnan(Ho[i, d]): Ho[i, d] = Ho[i, d - 1]
    return Ho


def features(sim, Ho, attrs=None):
    h0 = Ho[:, -1]
    slope = (Ho[:, -1] - Ho[:, -15]) / 14.0
    X = np.column_stack([sim['S'], h0, slope, Ho[:, -30:].mean(1), sim['Rf']])
    if attrs is not None: X = np.column_stack([X, attrs])
    return X


def phys_prob(Ho, base_est, hc, rain_clim, rng, nsim=200):
    """Экстраполяция экспоненциальной рецессии + бутстреп дождевых добавок из климатологии."""
    n = len(Ho); p = np.empty(n)
    tt = np.arange(DEND - D0)
    for i in range(n):
        y = Ho[i, -21:] - base_est
        y = np.clip(y, 0.05, None)
        kk = -np.polyfit(np.arange(21), np.log(y), 1)[0]
        kk = np.clip(kk, 0.005, 0.15)
        rec = base_est + (Ho[i, -1] - base_est) * np.exp(-kk * tt)
        idx = rng.integers(0, len(rain_clim), nsim)
        traj = rec[None, :] + rain_clim[idx]
        p[i] = (traj[:, 1:].min(1) < hc).mean()
    return p


def rain_climatology(sim_tr, rp, Ho_tr, base_est):
    """Остатки «факт минус рецессия» на окне — эмпирическая добавка от дождей."""
    out = []
    tt = np.arange(DEND - D0)
    for i in range(len(Ho_tr)):
        y = np.clip(Ho_tr[i, -21:] - base_est, 0.05, None)
        kk = np.clip(-np.polyfit(np.arange(21), np.log(y), 1)[0], 0.005, 0.15)
        rec = base_est + (Ho_tr[i, -1] - base_est) * np.exp(-kk * tt)
        out.append(sim_tr['H'][i, D0:DEND] - rec)
    return np.array(out)


def cost(y, alert):
    # тревога -> превентивная мера (стоимость 1), срыв предотвращён; пропуск -> авиация (8)
    return np.mean(alert * C_FA + (1 - alert) * y * C_MISS)


def decide_rule(h_tr, y_tr, h_te):
    cands = np.quantile(h_tr, np.linspace(0, 1, 41))
    best = min(cands, key=lambda c: cost(y_tr, (h_tr < c).astype(int)))
    return (h_te < best).astype(int), (h_te < best).astype(float)


def evaluate(y, p, alert):
    r = dict(cost=cost(y, alert))
    r['auc'] = roc_auc_score(y, p) if len(set(y)) > 1 and len(set(np.round(p, 6))) > 1 else np.nan
    r['recall'] = alert[y == 1].mean() if y.sum() else np.nan
    r['fa_rate'] = alert[y == 0].mean()
    r['brier'] = brier_score_loss(y, np.clip(p, 0, 1))
    return r


def run_case(rng, n_train, test_kw=None, miss=0.0, pooled=False, n_test=1500):
    test_kw = test_kw or {}
    thr = C_FA / C_MISS
    if pooled:
        # 12 рек по n_train сезонов; тест — на новой реке, которой не было в обучении
        rivers = [river_params(rng) for _ in range(12)]
        Xs, ys, Hos, sims = [], [], [], []
        for rp_ in rivers:
            s = simulate(n_train, rp_, rng); Ho = observe(s['H'], rng, miss)
            a = np.tile([rp_['base'], rp_['amp'], rp_['k_mu']], (n_train, 1))
            Xs.append(features(s, Ho, a)); ys.append(s['Y'])
        X_tr, y_tr = np.vstack(Xs), np.concatenate(ys)
        rp = river_params(rng)
        s_tr = simulate(n_train, rp, rng); Ho_tr = observe(s_tr['H'], rng, miss)  # своя короткая история
        s_te = simulate(n_test, rp, rng, **test_kw); Ho_te = observe(s_te['H'], rng, miss)
        a_te = np.tile([rp['base'], rp['amp'], rp['k_mu']], (n_test, 1))
        X_te = features(s_te, Ho_te, a_te)
    else:
        rp = river_params(rng)
        s_tr = simulate(n_train, rp, rng); Ho_tr = observe(s_tr['H'], rng, miss)
        s_te = simulate(n_test, rp, rng, **test_kw); Ho_te = observe(s_te['H'], rng, miss)
        X_tr, y_tr = features(s_tr, Ho_tr), s_tr['Y']
        X_te = features(s_te, Ho_te)
    y = s_te['Y']; res = {}
    res['asis'] = evaluate(y, np.zeros(len(y)), np.zeros(len(y), int))
    res['always'] = evaluate(y, np.zeros(len(y)), np.ones(len(y), int))
    res['oracle'] = evaluate(y, y.astype(float), y.astype(int))
    a, p = decide_rule(Ho_tr[:, -1], s_tr['Y'], Ho_te[:, -1]); res['rule'] = evaluate(y, -Ho_te[:, -1], a)
    base_est = np.quantile(s_tr['H'][:, D0:], 0.02)        # оценка меженного уровня по истории
    clim = rain_climatology(s_tr, rp, Ho_tr, base_est)
    pp = phys_prob(Ho_te, base_est, rp['hc'], clim, rng); res['phys'] = evaluate(y, pp, (pp > thr).astype(int))
    if len(set(y_tr)) > 1:
        # гибрид: вероятность физической модели как признак логистической регрессии
        pp_tr = phys_prob(Ho_tr, base_est, rp['hc'], clim, rng)
        lg = lambda q: np.log(np.clip(q, 0.01, 0.99) / (1 - np.clip(q, 0.01, 0.99)))
        if pooled:
            Xh_tr, yh_tr = np.column_stack([features(s_tr, Ho_tr)[:, :2], lg(pp_tr)]), s_tr['Y']
        else:
            Xh_tr, yh_tr = np.column_stack([X_tr[:, :2], lg(pp_tr)]), y_tr
        Xh_te = np.column_stack([X_te[:, :2], lg(pp)])
        if len(set(yh_tr)) > 1:
            hy = LogisticRegression(max_iter=2000, C=0.5).fit(Xh_tr, yh_tr)
            ph = hy.predict_proba(Xh_te)[:, 1]; res['hybrid'] = evaluate(y, ph, (ph > thr).astype(int))
        else:
            res['hybrid'] = res['phys']
        lr = LogisticRegression(max_iter=2000, C=1.0).fit(X_tr, y_tr)
        pl = lr.predict_proba(X_te)[:, 1]; res['logit'] = evaluate(y, pl, (pl > thr).astype(int))
        gb = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.05, max_depth=3,
                                            min_samples_leaf=max(3, len(y_tr) // 20)).fit(X_tr, y_tr)
        pg = gb.predict_proba(X_te)[:, 1]; res['gbm'] = evaluate(y, pg, (pg > thr).astype(int))
    else:
        for m in ('logit', 'gbm', 'hybrid'): res[m] = dict(cost=res['asis']['cost'], auc=np.nan, recall=0., fa_rate=0., brier=np.nan)
    res['event_rate'] = y.mean()
    res['lead_days'] = float(np.mean([np.argmax(s_te['H'][i, D0 + 1:DEND] < rp['hc']) + 1 for i in np.where(y)[0]])) if y.sum() else np.nan
    return res


CASES = {
    'T1 Длинная история (60 сезонов)': dict(n_train=60),
    'T2 Короткая история (10 сезонов)': dict(n_train=10),
    'T3 Сдвиг климата (обучение на норме, тест в маловодье)': dict(n_train=60, test_kw=dict(snow_mu=-0.25, k_shift=0.008, rain_scale=0.7)),
    'T4 Пропуски 40% наблюдений': dict(n_train=60, miss=0.4),
    'T5 Пул 12 рек по 10 сезонов, новая река': dict(n_train=10, pooled=True),
}

if __name__ == '__main__':
    reps = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    out = {}
    for name, kw in CASES.items():
        runs = [run_case(np.random.default_rng(1000 + r), **kw) for r in range(reps)]
        agg = {}
        for m in ('asis', 'always', 'oracle', 'rule', 'phys', 'logit', 'gbm', 'hybrid'):
            agg[m] = {k: (float(np.nanmean([x[m][k] for x in runs])), float(np.nanstd([x[m][k] for x in runs])))
                      for k in ('cost', 'auc', 'recall', 'fa_rate', 'brier')}
        for m in agg:
            if isinstance(agg[m], dict):
                ach = [(x['asis']['cost'] - x[m]['cost']) / max(x['asis']['cost'] - x['oracle']['cost'], 1e-9) for x in runs if x['asis']['cost'] > x['oracle']['cost']]
                agg[m]['achieved'] = (float(np.mean(ach)), float(np.std(ach)))
        agg['event_rate'] = float(np.mean([x['event_rate'] for x in runs]))
        agg['lead_days'] = float(np.nanmean([x['lead_days'] for x in runs]))
        out[name] = agg
        print(name, f"срывы {agg['event_rate']:.0%}, срыв в среднем через {agg['lead_days']:.0f} дн. после 1 июля")
        base = agg['asis']['cost'][0]
        for m in ('asis', 'always', 'oracle', 'rule', 'phys', 'logit', 'gbm', 'hybrid'):
            a = agg[m]
            print(f"  {m:6s} cost={a['cost'][0]:.3f}±{a['cost'][1]:.3f} save={1 - a['cost'][0] / base:6.1%} "
                  f"ach={a['achieved'][0]:5.1%} AUC={a['auc'][0]:.3f} recall={a['recall'][0]:.2f} FA={a['fa_rate'][0]:.2f} brier={a['brier'][0]:.3f}")
    json.dump(out, open('results.json', 'w'), ensure_ascii=False, indent=1)
