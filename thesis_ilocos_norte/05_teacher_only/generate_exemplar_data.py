"""
SIMULATED survey data for the proposal
"Factors Affecting the Performance of Licensed Real Estate Practitioners in Ilocos Norte".

*** THESE ARE NOT REAL RESPONSES. *** Teaching demonstration only.

Generating model is calibrated to published results (see GROUND_TRUTH below):
  - Bagares & Pilar (2024), Davao City, n=80: gender and income n.s. for performance
    (p=.633, .509); tenure significant (p=.002; <1 yr lowest 4.24, 1-3 yr 4.60, 3-5 yr 4.70);
    performance means near ceiling (~4.6); motivation-performance r ~ .89 (common-method inflated).
  - Rosman et al. (2025), Selangor, n=60: digital marketing perceived as highly effective
    (item means 3.30-4.72, grand mean 4.33), Cronbach alpha = .838 (9 items); cost item lowest.
  - Lee et al. (2023), Taiwan, n=293, SEM: relationship quality -> sales effectiveness
    beta = .831; service-domain expertise -> sales effectiveness direct beta = -.068 (n.s.),
    but expertise -> relationship quality beta = .483 (indirect path).
Questionnaire structure follows the student's instrument:
  Part I demographics; Part II items 1-35 (marketing 1-10, training 11-20, experience 21-28,
  communication 29-35); Part III items 1-10 (performance).
"""
import numpy as np
import pandas as pd

SEED = 20261107
N = 50
rng = np.random.default_rng(SEED)

# ---------------- Part I: demographics -------------------------------------------
age_levels = ["18-25", "26-40", "41-59", "60+"]
age = rng.choice(age_levels, size=N, p=[0.14, 0.50, 0.32, 0.04])
age_z = pd.Series(age).map({"18-25": -1.3, "26-40": -0.3, "41-59": 0.7, "60+": 1.4}).to_numpy()
gender = rng.choice(["Female", "Male"], size=N, p=[0.54, 0.46])
credential = rng.choice(["Broker (BS REM)", "Salesperson/Agent (PRC accredited)"],
                        size=N, p=[0.30, 0.70])
broker = (credential == "Broker (BS REM)").astype(float)
role = np.where(
    broker == 1, "Licensed Real Estate Broker",
    rng.choice(["Registered Real Estate Salesperson", "Accredited Real Estate Agent"],
               size=N, p=[0.55, 0.45]))

# ---------------- latent traits ----------------------------------------------------
# Experience grows with age (tenure proxy). Factors are moderately inter-correlated.
tenure = 0.55 * age_z + rng.normal(0, 0.84, N)                       # unobserved tenure
comm = 0.20 * tenure + rng.normal(0, 0.98, N)                        # communication
train = 0.15 * broker + 0.10 * tenure + 0.25 * comm + rng.normal(0, 0.95, N)
mkt = -0.20 * age_z + 0.25 * comm + 0.15 * train + rng.normal(0, 0.95, N)

# ---------------- GROUND-TRUTH structural model for performance -------------------
GROUND_TRUTH = dict(
    marketing=0.25, training=0.10, experience=0.22, communication=0.38,
    age=0.00, gender_male=0.00, broker=0.10, noise_sd=0.80,
)
perf = (GROUND_TRUTH["marketing"] * mkt + GROUND_TRUTH["training"] * train
        + GROUND_TRUTH["experience"] * tenure + GROUND_TRUTH["communication"] * comm
        + GROUND_TRUTH["broker"] * broker
        + rng.normal(0, GROUND_TRUTH["noise_sd"], N))
perf = (perf - perf.mean()) / perf.std()

# respondent-level response style (acquiescence / social desirability), shared across ALL items.
# This is the common-method variance that the self-report design cannot separate from the signal.
acq = rng.normal(0, 0.28, N)


def likert(latent, mu, lam, noise=0.65):
    x = mu + lam * latent + acq + rng.normal(0, noise, latent.shape)
    return np.clip(np.rint(x), 1, 5).astype(int)


items = {}
# Part II-A marketing (influence scale). Digital/relational items high; TV/radio low & weaker loading.
mk_mu = [4.4, 4.5, 3.3, 4.5, 2.4, 3.5, 3.1, 4.6, 2.2, 4.0]
mk_lam = [0.60, 0.55, 0.45, 0.55, 0.30, 0.50, 0.40, 0.50, 0.30, 0.50]
for i, (m, l) in enumerate(zip(mk_mu, mk_lam), 1):
    items[f"M{i:02d}"] = likert(mkt, m, l)
# Part II-B training (frequency scale)
tr_mu = [3.9, 3.8, 3.7, 3.6, 3.4, 3.3, 3.5, 3.0, 3.6, 3.7]
for i, m in enumerate(tr_mu, 1):
    items[f"T{i:02d}"] = likert(train, m, 0.60)
# Part II-C experience (agreement scale) -- items measure perceived benefit of experience
ex_mu = [4.3, 4.4, 4.5, 4.4, 4.3, 4.4, 4.5, 4.4]
for i, m in enumerate(ex_mu, 1):
    items[f"E{i:02d}"] = likert(tenure, m, 0.50, noise=0.60)
# Part II-D communication (agreement scale)
cm_mu = [4.5, 4.4, 4.6, 4.4, 4.5, 4.5, 4.6]
for i, m in enumerate(cm_mu, 1):
    items[f"C{i:02d}"] = likert(comm, m, 0.45, noise=0.55)
# Part III performance (self-rated; 5 = excellent)
pf_mu = [3.9, 3.8, 4.1, 4.0, 3.9, 4.0, 4.1, 3.8, 3.9, 3.8]
for i, m in enumerate(pf_mu, 1):
    items[f"P{i:02d}"] = likert(perf, m, 0.55, noise=0.55)

df = pd.DataFrame({
    "id": [f"EX{i:03d}" for i in range(1, N + 1)],
    "role": role, "age_group": age, "gender": gender, "credential": credential,
})
df = pd.concat([df, pd.DataFrame(items)], axis=1)
df.to_csv("exemplar_responses_illustrative.csv", index=False)
pd.Series(GROUND_TRUTH).to_csv("ground_truth_parameters.csv", header=["value"])
print(df.shape)
print(df.iloc[:, 5:].mean().round(2).to_string())
