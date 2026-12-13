# FraudGuard — Banking Transaction Fraud Decision Support

FraudGuard is a clean Django 5.2 and scikit-learn rebuild of **“Fraud Detection in Banking Data by Machine Learning Techniques.”** It combines staff-managed datasets, leakage-aware model comparison, versioned model artifacts, approved-user transaction scoring, and an auditable prediction history in a responsive local-asset web interface.

> **Scope:** FraudGuard provides probabilistic decision support for human review. It does not prove fraud, block payments, or constitute a certified production-banking control. The reported metrics apply only to the supplied synthetic-style reference CSV and require external validation before any operational use.

<p align="center">
  <img src="docs/screenshots/home.png" alt="FraudGuard responsive public home page" width="900">
</p>

## What is implemented

- **Django authentication and approval workflow** — PBKDF2 password hashing, pending/approved/rejected profiles, separate user and staff sign-in, active-staff guards, and POST/CSRF-protected mutations.
- **Private dataset lifecycle** — extension/size/schema/value validation, randomized private storage paths, exact-row deduplication, bounded escaped previews, authorized download, and cleanup on deletion.
- **Three comparable classifiers** — Logistic Regression, Multinomial Naive Bayes, and AdaBoost trained against the same stratified holdout.
- **Shared training/serving contract** — six raw inputs, six engineered balance/ratio/account signals, imputation, algorithm-specific scaling, one-hot transaction type, and training-only `RandomOverSampler` resampling inside each `imblearn.Pipeline`.
- **Auditable model registry** — six metrics, confusion counts, row counts, threshold, artifact filename, active status, and transactional activation.
- **Owner-scoped predictions** — users can read only their own results; staff can filter the complete monitoring log; every record retains its exact model evaluation and fraud probability.
- **Reproducible evidence** — management commands, automated tests, all-module coverage, CI, Chromium workflow checks, editable UML/diagram sources, 16 current screenshots, and synchronized DOCX/PDF/HTML/Markdown documentation.

## Verified reference evaluation

Evaluation used the supplied `fraud_detection.csv`:

- SHA-256: `f6a1735df7e7d243b2b77f976cf3e6394cef333ed87c951c53420e028c820f72`
- 28,745 source rows; 65 exact duplicates removed before splitting; **28,680 unique rows**
- 20,528 genuine and 8,152 fraud transactions
- Stratified 80/20 split with `random_state=42`: **22,944 train / 5,736 untouched test rows**
- Positive-class threshold: **0.50**
- Selection order: fraud **F1 → PR-AUC → recall**

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | PR-AUC | TN / FP / FN / TP |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Logistic Regression | 99.6862% | 99.5086% | 99.3865% | 99.4475% | 99.7849% | 99.7399% | 4098 / 8 / 10 / 1620 |
| Multinomial Naive Bayes | 99.0760% | 97.4714% | 99.3252% | 98.3895% | 99.7811% | 99.6737% | 4064 / 42 / 11 / 1619 |
| **AdaBoost (selected)** | **99.8605%** | **99.9384%** | **99.5706%** | **99.7541%** | **99.9368%** | **99.9034%** | **4105 / 1 / 7 / 1623** |

The application uses `RandomOverSampler`, **not SMOTE**, and implements only the three algorithms above. Full machine-readable results are in [`docs/model_metrics.json`](docs/model_metrics.json).

## Technology stack

| Layer | Verified version / approach |
| --- | --- |
| Python | 3.13 verified; code targets Python 3.11+ |
| Web | Django 5.2.20, server-rendered templates, local CSS/JavaScript |
| ML | scikit-learn 1.10.0, imbalanced-learn 0.14.2, pandas 2.3.3, NumPy 2.5.5 |
| Persistence | SQLite by default; optional MySQL configuration |
| Files | Pillow 12.3.0, private dataset storage, versioned joblib artifacts |
| Quality | Ruff, Django test runner, Coverage.py, Playwright Chromium |
| Documentation | python-docx, editable SVG, self-contained HTML, Chromium PDF |

Runtime dependencies are pinned directly in `requirements.txt`; `requirements.lock` includes the complete verified transitive runtime closure.

## Quick start

### Linux or macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.lock
cp .env.example .env
python manage.py migrate
python manage.py seed_demo --train
python manage.py runserver 0.0.0.0:8000
```

### Windows PowerShell

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.lock
Copy-Item .env.example .env
python manage.py migrate
python manage.py seed_demo --train
python manage.py runserver 0.0.0.0:8000
```

`seed_demo --train` imports the bundled **synthetic** `data/sample_transactions.csv`, trains all three pipelines, activates the best result, and creates:

- staff username `admin`
- approved user email `demo@example.com`

It prints newly generated passwords when creating those accounts. Save them locally or supply your own local-only `--admin-password` and `--user-password` values. **No default password or seeded database is published.** Models trained on the small demonstration CSV are for workflow testing, not comparable to the reference holdout metrics above.

Open:

| Area | URL |
| --- | --- |
| Public site | `http://127.0.0.1:8000/` |
| Approved-user sign in | `http://127.0.0.1:8000/login/` |
| Staff sign in | `http://127.0.0.1:8000/admin-login/` |
| Staff workspace | `http://127.0.0.1:8000/staff/` |
| Django administration | `http://127.0.0.1:8000/admin/` |

## Reference-data reproduction

The full reference CSV is ignored by Git because its exact provenance and redistribution terms were not verified. If you are authorized to use it, place it locally at `data/fraud_detection.csv` or pass its path explicitly.

Evaluate without saving model artifacts:

```bash
python manage.py evaluate_models data/fraud_detection.csv --output docs/model_metrics.json
```

Import and train versioned artifacts through the same application service:

```bash
python manage.py seed_demo --dataset data/fraud_detection.csv --train
```

Alternatively, sign in as staff and use **Datasets → Upload CSV → Train and compare all three**. Uploaded files remain under `PRIVATE_DATA_ROOT`, not public media.

### Required CSV contract

Headers are case-sensitive and must contain these seven required fields; any additional columns are outside the model-input contract:

| Column | Meaning |
| --- | --- |
| `type` | `CASH_OUT`, `PAYMENT`, `CASH_IN`, `TRANSFER`, or `DEBIT` |
| `amount` | Nonnegative transaction amount |
| `oldbalanceOrg` | Origin balance before the transaction |
| `newbalanceOrig` | Origin balance after the transaction |
| `oldbalanceDest` | Destination balance before the transaction |
| `newbalanceDest` | Destination balance after the transaction |
| `isFraud` | Binary training target: `0` genuine or `1` fraud |

Numeric inputs must be finite and nonnegative. Exact duplicate rows are removed **before** the train/test split. The feature engineer produces twelve pre-encoding columns (eleven numeric signals plus `type`); five observed transaction categories produce sixteen encoded classifier features.

## Configuration

Settings load from process environment variables first and then from an optional `.env` file. See [`.env.example`](.env.example) for the complete template.

| Variable | Default / purpose |
| --- | --- |
| `DJANGO_DEBUG` | `True` locally; set `False` in deployment |
| `DJANGO_SECRET_KEY` | Required to be strong and unique when debug is off |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated hosts; narrow this for deployment |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Exact HTTPS origins when cross-origin POSTs require them |
| `TIME_ZONE` | `Asia/Kolkata` |
| `DB_ENGINE` | `sqlite` (default) or `mysql` |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | Database connection settings |
| `MEDIA_ROOT` | Profile images; default `media/` |
| `PRIVATE_DATA_ROOT` | Non-public uploaded CSVs; default `storage/` |
| `MODEL_ARTIFACT_ROOT` | Trusted generated pipelines; default `artifacts/` |
| `FRAUD_THRESHOLD` | `0.5`; must be strictly between 0 and 1 |
| `MAX_DATASET_MB` | Upload limit; default `25` |

For MySQL, install the platform client prerequisites and the optional driver, then set `DB_ENGINE=mysql` and the `DB_*` values:

```bash
pip install -r requirements-mysql.txt
```

## Quality verification

Install development dependencies once:

```bash
pip install -r requirements-dev.txt
```

Run the same core checks as CI:

```bash
ruff check .
ruff format --check .
python manage.py makemigrations --check --dry-run
python manage.py check
coverage run manage.py test
coverage report --fail-under=85
```

Production-settings deployment check on Linux/macOS:

```bash
DJANGO_DEBUG=False \
DJANGO_SECRET_KEY='replace-with-a-long-random-secret' \
DJANGO_ALLOWED_HOSTS='example.com' \
python manage.py check --deploy
```

Current verified baseline (11 December 2026):

- **23 / 23 Django tests passing**
- **991 / 1,091 application statements covered = 90.83%** (91% rounded)
- CI coverage gate: **≥85%**, measured across all application modules rather than only modules imported by tests
- Clean-venv `pip install --no-deps -r requirements.lock`, `pip check`, and `manage.py check` passed
- Ruff lint/format, migration drift, normal system check, and production deployment check passed

See [`.github/workflows/ci.yml`](.github/workflows/ci.yml) and [`.coveragerc`](.coveragerc).

### Real browser workflow and screenshots

With the development server running and the local demo accounts trained/seeded:

```bash
playwright install chromium
REVIEW_ADMIN_PASSWORD='your-local-staff-password' \
REVIEW_USER_PASSWORD='your-local-user-password' \
python scripts/browser_smoke.py
```

PowerShell users can set `$env:REVIEW_ADMIN_PASSWORD` and `$env:REVIEW_USER_PASSWORD` before running the script. Optional arguments: `--base-url` and `--output`.

The script exercises public pages, both sign-in flows, staff user/dataset/model/monitoring pages, flagged and likely-genuine user predictions, and mobile navigation/overflow. It writes **16 current screenshots** to `docs/screenshots/`, fails on browser console errors, and creates two prediction records in the target local database. Its sample assertions expect an active model with behavior consistent with the verified reference workflow.

## Diagrams and documentation

| Deliverable | Location |
| --- | --- |
| Consolidated PDF report (65 pages, vector diagrams, landscape sequence sheets) | [`docs/FraudGuard_Project_Report.pdf`](docs/FraudGuard_Project_Report.pdf) |
| Consolidated editable Word report | [`docs/FraudGuard_Project_Report.docx`](docs/FraudGuard_Project_Report.docx) |
| Consolidated self-contained HTML report | [`docs/FraudGuard_Project_Report.html`](docs/FraudGuard_Project_Report.html) |
| Consolidated Markdown report | [`docs/FraudGuard_Project_Report.md`](docs/FraudGuard_Project_Report.md) |
| 19 generated modular DOCX files + retained `ORGANIZATION PROFILE.docx` | [`docs/revised/`](docs/revised/) |
| Documentation correction and traceability log | [`docs/DOCUMENTATION_CHANGELOG.md`](docs/DOCUMENTATION_CHANGELOG.md) |
| Nine UML diagrams as SVG, PNG, and JPG | [`docs/uml/`](docs/uml/) |
| Architecture, ML pipeline, evaluation charts, and dataset profile | [`docs/figures/`](docs/figures/) |
| 16 current desktop/mobile screenshots | [`docs/screenshots/`](docs/screenshots/) |

Regenerate all 14 SVG/PNG diagrams (plus JPG exports for UML), screenshots, and reports:

```bash
playwright install chromium
python scripts/build_diagrams.py
# Run browser_smoke.py against a running seeded server when refreshing screenshots.
python scripts/build_documentation.py
```

`build_documentation.py` introspects live Django model metadata, reads `docs/model_metrics.json`, embeds local diagrams/screenshots, and validates every generated DOCX package and embedded image. PDF/HTML diagrams use vector SVG sources. Both legacy `REFERENCE.docx` and `REFERENCES.docx` filenames are retained in the modular set, while the consolidated report includes the references chapter once. `ORGANIZATION PROFILE.docx` is preserved for provenance; its organizational claims were not independently verified. Set `ORIGINAL_ORGANIZATION_PROFILE` to copy it from another local source during a clean rebuild.

## Project layout

```text
adminapp/                 Staff guards, dataset/model/prediction registry, private storage
  ml/                     Constants, validation, feature engineering, training/evaluation
  management/commands/    seed_demo and evaluate_models
mainapp/                  Public pages, registration, role-aware authentication redirects
userapp/                  UserProfile approval, user guards, profile and prediction workflows
proj_fd/                  Settings, root URLs, WSGI/ASGI
static/                   Local responsive CSS and accessible mobile navigation
scripts/                  Browser smoke, diagram, and documentation generators
tests/                    ML, auth/security, workflow, command, profile, and cleanup tests
data/                     Synthetic sample CSV and data-handling notes; full CSV ignored
docs/                     Metrics, diagrams, screenshots, and consolidated/modular reports
```

## Security, privacy, and model-risk boundaries

- Never commit `.env`, databases, SQL dumps, uploaded CSVs, profile images, session data, credentials, or local model artifacts.
- Load only joblib artifacts produced by the trusted application; pickle-based deserialization can execute code.
- Set `DJANGO_DEBUG=False`, a strong secret, restricted hosts/origins, HTTPS, secure proxy headers, and least-privilege storage permissions in deployment. Run `collectstatic` and serve through a production WSGI/ASGI server behind TLS.
- Define retention/deletion policies and complete institutional security, privacy, accessibility, model-risk, drift, subgroup-impact, and regulatory reviews before using real customer data.
- Evaluate false positives and false negatives against operational costs. A single high-scoring holdout does not establish temporal robustness, external generalization, adversarial resilience, or fairness.

See [`SECURITY.md`](SECURITY.md) and [`data/README.md`](data/README.md) before deployment or data sharing.
