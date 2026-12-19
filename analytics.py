"""Compute management metrics and chronological backtests."""
from collections import Counter, defaultdict
from datetime import date, timedelta
from statistics import mean

import numpy as np
from sklearn.feature_extraction import DictVectorizer
from sklearn.tree import DecisionTreeRegressor

DAY = timedelta(days=1)


def forecast(series):
    if len(series) < 21:
        raise ValueError('At least 21 daily observations required')

    def predict(history):
        return [round(mean(history[-28:][i::7])) for i in range(7)] if len(history) >= 28 else [
            round(mean(history[-(len(history)//7)*7:][i::7])) for i in range(7)]

    def error(values):
        return round(mean(abs(a-b) for a, b in zip(series[-7:], values)), 1)

    return dict(next=predict(series), mae=error(predict(series[:-7])), naive=error(series[-14:-7]))


def resolution(db, last):
    # At the evaluation origin, reserve a full week for every label to mature.
    origin = last - 13 * DAY
    train_end = str(origin - 7 * DAY)
    test_end = str(origin + 7 * DAY)
    pairs = list(db.execute('SELECT DISTINCT borough,problem FROM request ORDER BY 1,2'))
    index = {pair: i for i, pair in enumerate(pairs)}
    features = DictVectorizer(sparse=False).fit_transform(
        [{'area': a, 'type': p} for a, p in pairs])
    train, test = [], []
    for area, problem, day, hours in db.execute(
            'SELECT borough,problem,substr(CAST(created_at AS TEXT),1,10),hours FROM request'):
        row = (index[area, problem], min(168., hours if hours is not None else 168.))
        if day < train_end:
            train.append(row)
        elif str(origin) <= day < test_end:
            test.append(row)
    ids, y = np.asarray(train).T
    counts = np.bincount(ids.astype(int), minlength=len(pairs))
    target = np.bincount(ids.astype(int), weights=np.log1p(y), minlength=len(pairs))
    # Collapsing identical one-hot vectors preserves weighted squared-error splits.
    tree = DecisionTreeRegressor(max_depth=18, min_weight_fraction_leaf=.002, random_state=42)
    tree.fit(features, target / np.maximum(counts, 1), sample_weight=counts)
    leaves = tree.apply(features)
    groups = defaultdict(list)
    for i, value in train:
        groups[leaves[i]].append(value)
    medians = {k: float(np.median(v)) for k, v in groups.items()}
    pred = np.array([medians[k] for k in leaves])
    idx, actual = np.asarray(test).T
    scores = [round(float(np.abs(actual-v).mean()), 2)
              for v in [pred[idx.astype(int)], np.median(y)]]
    return dict(mae=scores[0], naive=scores[1], start=str(origin), size=len(test),
                estimates=[[a, p, round(float(pred[i]), 2), int(counts[i])]
                           for i, (a, p) in enumerate(pairs) if counts[i] >= 30])


def report(db, audit, source):
    daily = defaultdict(Counter)
    for day, area, n in db.execute('SELECT service_day,borough,sum(requests) FROM daily_volume GROUP BY 1,2'):
        daily[area][day] = int(n)
        daily['Citywide'][day] += int(n)
    dates = sorted(daily['Citywide'])
    last = date.fromisoformat(dates[-1])
    if len(dates) < 28 or (last-date.fromisoformat(dates[0])).days+1 != len(dates):
        raise ValueError('Use at least 28 consecutive days without gaps')
    areas = {}
    for area in sorted(daily):
        where = '' if area == 'Citywide' else " WHERE borough = " + ('%s' if hasattr(db, 'info') else '?')
        args = () if not where else (area,)

        def query(fields, suffix=''):
            return list(db.execute('SELECT '+fields+' FROM request'+where+' '+suffix, args))

        series = [daily[area][d] for d in dates]
        closed, avg = query('count(hours),avg(hours)')[0]
        top = query('problem,count(*),count(hours)', 'GROUP BY 1 ORDER BY 2 DESC,1 LIMIT 8')
        cells = query('round(CAST(lat AS numeric),2),round(CAST(lon AS numeric),2),count(*)',
                      'GROUP BY 1,2 HAVING count(lat)>0 ORDER BY 3,1,2')
        areas[area] = dict(series=series, closed=closed, avg=round(avg, 1) if avg is not None else None,
                           top=top, grid=[[float(x),float(y),n] for x,y,n in cells],
                           forecast=forecast(series))
    return dict(source=source, dates=dates, areas=areas, audit=audit, model=resolution(db, last))
