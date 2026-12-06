#!/usr/bin/env python3
# Stage 11: descriptive statistics and Welch's t-test without third-party packages.
# The p-value is the two-sided tail of Student's t distribution, computed from the regularised incomplete beta
# function (continued fraction, Numerical Recipes 6.4). Checked against scipy values in the report script's tests.
import math, statistics

def _betacf(a, b, x):
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
    h = d
    for m in range(1, 300):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d; d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
        c = 1.0 + aa / c
        if abs(c) < 1e-300: c = 1e-300
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d; d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
        c = 1.0 + aa / c
        if abs(c) < 1e-300: c = 1e-300
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 3e-14:
            break
    return h

def _betainc(a, b, x):
    if x <= 0.0: return 0.0
    if x >= 1.0: return 1.0
    front = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1.0 - x))
    if x < (a + 1.0) / (a + b + 2.0):
        return front * _betacf(a, b, x) / a
    return 1.0 - front * _betacf(b, a, 1.0 - x) / b

def t_two_sided_p(t, df):
    return _betainc(df / 2.0, 0.5, df / (df + t * t))

def welch(a, b):
    """Returns (t, df, p) for samples a and b (mean(a) - mean(b)). None if a sample has fewer than two values."""
    if len(a) < 2 or len(b) < 2:
        return None
    va, vb = statistics.variance(a), statistics.variance(b)
    se2 = va / len(a) + vb / len(b)
    if se2 == 0:
        return None
    t = (statistics.mean(a) - statistics.mean(b)) / math.sqrt(se2)
    df = se2 ** 2 / ((va / len(a)) ** 2 / (len(a) - 1) + (vb / len(b)) ** 2 / (len(b) - 1))
    return t, df, t_two_sided_p(t, df)

def describe(values):
    """median, mean, sample sd, min, max, n."""
    sd = statistics.stdev(values) if len(values) > 1 else 0.0
    return {"median": statistics.median(values), "mean": statistics.mean(values), "sd": sd,
            "min": min(values), "max": max(values), "n": len(values)}
