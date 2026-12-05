"""Сравнение прогнозов на синтетических сезонах Нижней Тунгуски."""

import csv
import math
import random
from pathlib import Path

LIMIT_CM = 230  # Условные 200 см осадки и 30 см запаса.


def samples(seed, count, shifted=False):
    rng = random.Random(seed)
    for _ in range(count):
        depth = rng.gauss(270 if not shifted else 248, 33)
        recession = rng.uniform(2, 15)
        rain_index = rng.uniform(-1, 1)
        # 3 суток до расчётного входа. Признаки отражают только известное при прогнозе.
        actual = depth - 3 * recession + 15 * rain_index + rng.gauss(0, 14)
        current = depth + rng.gauss(0, 5)
        slope = recession + rng.gauss(0, 2)
        yield current, slope, rain_index, actual


def trend(row):
    return row[0] - 3 * row[1]


def corrections(row):
    return (1, (row[0] - 270) / 35, (row[1] - 8.5) / 5, row[2])


def fit(train):
    weights = [0.0] * 4
    for _ in range(250):
        errors = [0.0] * len(weights)
        for row in train:
            x = corrections(row)
            error = trend(row) + math.sumprod(weights, x) - row[3]
            for index, value in enumerate(x):
                errors[index] += error * value
        for index, error in enumerate(errors):
            penalty = 0.3 * weights[index] if index else 0
            weights[index] -= 0.12 * (error / len(train) + penalty)
    return weights


def evaluate(test, predict):
    missed = false_alarms = positive = 0
    error = 0
    for row in test:
        prediction = predict(row)
        risk = row[3] < LIMIT_CM
        alert = prediction < LIMIT_CM
        positive += risk
        missed += risk and not alert
        false_alarms += alert and not risk
        error += abs(row[3] - prediction)
    # Условная цена оперативного действия = 1, пропущенного риска = 5.
    cost = positive - missed + false_alarms + 5 * missed
    return error / len(test), 1 - missed / positive, false_alarms / (len(test) - positive), cost / len(test)


def experiment():
    cases = [
        ("10 сезонов", 10, False),
        ("60 сезонов", 60, False),
        ("10 сезонов, маловодный тест", 10, True),
    ]
    for name, count, shifted in cases:
        measurements = {"Последний замер": [], "Линейный тренд": [], "Тренд + ML": []}
        for repeat in range(30):
            train = list(samples(1000 + repeat, count))
            test = list(samples(4000 + repeat, 500, shifted))
            weights = fit(train)
            measurements["Последний замер"].append(evaluate(test, lambda row: row[0]))
            measurements["Линейный тренд"].append(evaluate(test, trend))
            measurements["Тренд + ML"].append(
                evaluate(test, lambda row: trend(row) + math.sumprod(weights, corrections(row)))
            )
        for method, runs in measurements.items():
            yield [name, method, *(round(sum(column) / len(runs), 3) for column in zip(*runs))]


if __name__ == "__main__":
    with Path(__file__).with_name("experiment-results.csv").open("w", encoding="utf-8", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(["case", "method", "mae_cm", "risk_recall", "false_alarm_rate", "scenario_cost_per_season"])
        writer.writerows(experiment())
