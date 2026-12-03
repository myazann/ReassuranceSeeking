"""Random-intercept logistic regression by maximum likelihood, for Steps 8 and 9.

    present_ij ~ Bernoulli(expit(x_ij' beta + b_i)),   b_i ~ Normal(0, sigma^2),   one b_i per prompt

This is the model of lme4's `glmer(present ~ ... + (1 | prompt), family = binomial, nAGQ = k)`.
R's lme4 could not be installed on the RTX 4090 server (no cmake for its nloptr dependency),
so the fit is done here:

    - Each prompt's likelihood integrates its random intercept by Gauss-Hermite quadrature
      with NODES points, centred on zero (non-adaptive).
    - BFGS maximises the log-likelihood with its exact gradient, over beta and log sigma.
    - Standard errors come from the inverse of the Hessian, taken by central differences of
      the exact gradient.

`python scripts/glmm.py` runs a self-test: it simulates data shaped like Step 8's model, checks
that the fit recovers the true values, and that 80 nodes give the same fit as NODES.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import optimize, sparse, special, stats

NODES = 40


@dataclass
class Fit:
    names: list[str]
    params: np.ndarray      # beta, then log sigma
    cov: np.ndarray
    loglik: float
    converged: bool
    nobs: int
    ngroups: int

    @property
    def beta(self) -> pd.Series:
        return pd.Series(self.params[:-1], index=self.names)

    @property
    def sigma(self) -> float:
        return float(np.exp(self.params[-1]))

    def contrast(self, weights: dict[str, float]) -> tuple[float, float, float, float]:
        """Wald test of sum(weight * beta): (estimate, standard error, z, two-sided p)."""
        c = np.zeros(len(self.params))
        for name, wt in weights.items():
            c[self.names.index(name)] = wt
        est = float(c @ self.params)
        se = float(np.sqrt(c @ self.cov @ c))
        z = est / se
        return est, se, z, float(2 * stats.norm.sf(abs(z)))


def fit(y, X: pd.DataFrame, groups, nodes: int = NODES, start: np.ndarray | None = None) -> Fit:
    y = np.asarray(y, dtype=float)
    names = list(X.columns)
    Xa = X.to_numpy(dtype=float)
    codes, uniques = pd.factorize(np.asarray(groups))
    n, p = Xa.shape
    G = len(uniques)
    S = sparse.csr_matrix((np.ones(n), (codes, np.arange(n))), shape=(G, n))
    x, w = np.polynomial.hermite.hermgauss(nodes)
    logw = np.log(w) - 0.5 * np.log(np.pi)

    def f(theta: np.ndarray) -> tuple[float, np.ndarray]:
        beta, log_sigma = theta[:p], theta[p]
        b = np.sqrt(2.0) * np.exp(log_sigma) * x            # random-intercept values at the nodes
        Z = (Xa @ beta)[:, None] + b[None, :]                # (n, nodes)
        ll = y[:, None] * Z - np.logaddexp(0.0, Z)           # Bernoulli log-likelihood per node
        A = S @ ll + logw[None, :]                           # (groups, nodes)
        L = special.logsumexp(A, axis=1)                     # log-likelihood per group
        post = np.exp(A - L[:, None])                        # posterior weight of each node
        R = (y[:, None] - special.expit(Z)) * post[codes]
        grad = np.r_[Xa.T @ R.sum(axis=1), (R * b[None, :]).sum()]
        return -float(L.sum()), -grad

    if start is None:
        start = np.r_[np.zeros(p), 0.0]
    res = optimize.minimize(f, start, jac=True, method="BFGS", options={"gtol": 1e-6, "maxiter": 5000})
    H = np.empty((p + 1, p + 1))
    eps = 1e-5
    for k in range(p + 1):
        e = np.zeros(p + 1)
        e[k] = eps
        H[:, k] = (f(res.x + e)[1] - f(res.x - e)[1]) / (2 * eps)
    H = (H + H.T) / 2
    grad_norm = float(np.max(np.abs(f(res.x)[1])))
    return Fit(names, res.x, np.linalg.inv(H), -float(res.fun), bool(res.success or grad_norm < 1e-3), n, G)


def lrt(full: Fit, reduced: Fit) -> tuple[float, int, float]:
    """Likelihood-ratio test: (statistic, degrees of freedom, p)."""
    stat = max(0.0, 2 * (full.loglik - reduced.loglik))
    df = len(full.params) - len(reduced.params)
    return stat, df, float(stats.chi2.sf(stat, df))


def dummies(values: pd.Series, reference: str, prefix: str) -> pd.DataFrame:
    """Treatment coding: one 0/1 column per level other than the reference."""
    levels = [v for v in sorted(values.unique()) if v != reference]
    return pd.DataFrame({f"{prefix}[{v}]": (values == v).astype(float).to_numpy() for v in levels}, index=values.index)


def interact(a: pd.DataFrame, b: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({f"{ca}:{cb}": a[ca].to_numpy() * b[cb].to_numpy() for ca in a for cb in b}, index=a.index)


def selftest(seed: int = 20261202) -> None:
    """Simulate 360 prompts x 4 judges x 4 models, as in Step 8, and refit."""
    rng = np.random.default_rng(seed)
    G, judges, models = 360, ["J0", "J1", "J2", "J3"], ["M0", "M1", "M2", "M3"]
    df = pd.DataFrame([(g, j, m) for g in range(G) for j in judges for m in models], columns=["prompt", "judge", "model"])
    Xj, Xm = dummies(df["judge"], "J0", "judge"), dummies(df["model"], "M0", "model")
    X = pd.concat([pd.Series(1.0, index=df.index, name="Intercept"), Xj, Xm, interact(Xj, Xm)], axis=1)
    true = rng.normal(0, 0.6, X.shape[1])
    true[0] = -0.4
    sigma = 1.3
    eta = X.to_numpy() @ true + np.repeat(rng.normal(0, sigma, G), len(judges) * len(models))
    y = rng.random(len(df)) < special.expit(eta)
    a = fit(y, X, df["prompt"])
    b = fit(y, X, df["prompt"], nodes=80, start=a.params)
    se = np.sqrt(np.diag(a.cov))
    zs = (a.params - np.r_[true, np.log(sigma)]) / se
    print(f"self-test: {X.shape[1]} fixed effects, sigma true {sigma}, fitted {a.sigma:.3f} (SE of log sigma {se[-1]:.3f})")
    print(f"  largest |estimate - true| / SE: {np.max(np.abs(zs)):.2f}; share within 2 SE: {np.mean(np.abs(zs) < 2):.2f}")
    print(f"  log-likelihood with {NODES} nodes {a.loglik:.6f}, with 80 nodes {b.loglik:.6f}; "
          f"largest parameter difference {np.max(np.abs(a.params - b.params)):.2e}")
    assert np.max(np.abs(zs)) < 4 and abs(a.loglik - b.loglik) < 1e-4


if __name__ == "__main__":
    selftest()
