from dataclasses import dataclass


@dataclass
class Chapter:
    key: str
    filename: str | None
    title: str
    blocks: list


def clean(text):
    return " ".join(line.strip() for line in text.strip().splitlines()).strip()


def paragraphs(text):
    return [("p", clean(part)) for part in text.strip().split("\n\n") if part.strip()]


def h1(text):
    return ("h1", text)


def h2(text):
    return ("h2", text)


def h3(text):
    return ("h3", text)


def bullets(items):
    return ("bullets", list(items))


def numbers(items):
    return ("numbers", list(items))


def table(headers, rows):
    return ("table", list(headers), [list(row) for row in rows])


def figure(path, caption):
    return ("figure", path, caption)


def code(text):
    return ("code", text.strip("\n"))


def note(title, text):
    return ("note", title, clean(text))


def percent(value):
    return f"{value * 100:.2f}%"


def metric_rows(report):
    labels = [
        ("accuracy", "Accuracy"),
        ("precision", "Fraud precision"),
        ("recall", "Fraud recall"),
        ("f1_score", "Fraud F1-score"),
        ("roc_auc", "ROC-AUC"),
        ("pr_auc", "PR-AUC"),
    ]
    models = report["models"]
    return [[label, *[percent(model["metrics"][key]) for model in models]] for key, label in labels]


def abstract_chapter(report):
    ada = next(model for model in report["models"] if model["algorithm"] == "adaboost")
    blocks = [h1("1. Abstract")]
    blocks += paragraphs(f"""
        FraudGuard is a Django and machine-learning decision-support application for reviewing banking transactions. It modernizes the supplied Fraud Detection in Banking Data project while preserving its two principal roles and three documented classifiers: Logistic Regression, Multinomial Naive Bayes, and AdaBoost. Staff members approve customer accounts, upload and preview private CSV datasets, train and compare models, activate a selected run, and monitor recorded predictions. Approved users maintain a profile, submit transaction details, receive a fraud probability with a genuine or flagged assessment, and review only their own history.

        The provided fraud_detection.csv file contains 28,745 rows and seven required fields. Validation removed 65 exact duplicate rows before splitting, leaving 28,680 unique transactions: 20,528 genuine (71.58%) and 8,152 fraudulent (28.42%). A stratified 80/20 split with random_state=42 produced 22,944 training rows and 5,736 untouched test rows. Each imbalanced-learn pipeline performs balance-consistency feature engineering, median or mode imputation, algorithm-appropriate transformation, and RandomOverSampler resampling on training data only. Six engineered signals complement the five raw numeric inputs and one-hot transaction type.

        On the common held-out partition, AdaBoost ranked first by fraud-class F1-score, achieving {percent(ada["metrics"]["f1_score"])} F1, {percent(ada["metrics"]["recall"])} recall, {percent(ada["metrics"]["precision"])} precision, and {percent(ada["metrics"]["pr_auc"])} PR-AUC at a 0.50 threshold. Logistic Regression achieved {percent(report["models"][0]["metrics"]["f1_score"])} F1 and Multinomial Naive Bayes achieved {percent(report["models"][1]["metrics"]["f1_score"])} F1. These are reproducible holdout measurements on the supplied dataset, not evidence of equivalent performance on live bank traffic.

        The rewrite replaces plaintext custom authentication, hardcoded credentials, unsafe mutation routes, public uploads, unscoped prediction access, stale Windows-specific pickles, and placeholder analysis with Django authentication, server-side guards, CSRF-protected POST mutations, private storage, schema-checked artifacts, owner-scoped queries, responsive local assets, and reproducible management commands. Verification comprises 23 passing automated tests, 90.83% statement coverage across all application modules, clean Ruff and Django deployment checks, and a Chromium desktop/mobile workflow exercise. Outputs remain probabilistic indicators that require human review and institutional controls.
    """)
    blocks.append(
        note(
            "Keywords",
            "Banking transaction fraud; Django; Logistic Regression; Multinomial Naive Bayes; AdaBoost; RandomOverSampler; PR-AUC; decision support.",
        )
    )
    return blocks


def introduction_chapter():
    blocks = [h1("2. Introduction")]
    blocks += paragraphs("""
        Digital banking channels allow customers to transfer value quickly, but the same convenience shortens the time available to identify unauthorized or manipulated transactions. Rule-only controls can miss combinations of balance inconsistencies and transaction types, while an uncalibrated automated block can inconvenience legitimate customers. A practical academic prototype should therefore make both the statistical assessment and the operational workflow visible: what data was used, how the model was trained, which run produced a score, and who is permitted to see the result.

        FraudGuard addresses this need as a transparent transaction-review web application. It does not initiate payments or connect to a core banking ledger. Instead, it evaluates six transaction attributes synchronously during a web request and records the resulting probability, threshold decision, model version, owner, and timestamp. This scope preserves the original project's admin and user journeys while making security, reproducibility, and evaluation explicit.
    """)
    blocks.append(h2("2.1 Problem statement"))
    blocks += paragraphs("""
        The supplied baseline combined a Django interface with serialized classifiers, but its documentation and implementation disagreed about algorithms, data provenance, schema, and results. Custom user tables stored plaintext passwords, staff credentials and database settings were hardcoded, uploaded files and legacy artifacts were tightly coupled to a Windows environment, and evaluation charts did not provide reliable comparative evidence. The problem was therefore not only to classify transactions, but to rebuild a trustworthy end-to-end workflow in which access control, data validation, feature computation, model selection, persistence, and documentation implement the same contracts.
    """)
    blocks.append(h2("2.2 Objectives"))
    blocks.append(
        bullets(
            [
                "Implement pending-by-default registration and staff approval using Django's hashed-password authentication.",
                "Restrict staff operations and customer operations independently, checking approval on every protected customer request.",
                "Validate CSV extension, size, required columns, transaction types, numeric ranges, finite values, binary labels, and class minimums.",
                "Remove exact duplicates before a common stratified split so repeated rows cannot cross train and test partitions.",
                "Engineer balance-error, amount-ratio, emptied-origin, and zero-balance signals inside the serialized pipeline.",
                "Train Logistic Regression, Multinomial Naive Bayes, and AdaBoost with training-only random oversampling.",
                "Compare accuracy, fraud precision, fraud recall, fraud F1, ROC-AUC, PR-AUC, and confusion matrices on identical holdout rows.",
                "Persist versioned artifacts and auditable predictions while keeping datasets private and results owner-scoped.",
                "Replace unnecessary comments with self-explanatory modules and provide reproducible setup, tests, diagrams, and truthful documentation.",
            ]
        )
    )
    blocks.append(h2("2.3 Scope and exclusions"))
    blocks.append(
        table(
            ["Included", "Explicitly out of scope"],
            [
                [
                    "Interactive form-based scoring within a web request",
                    "Payment execution, settlement, or core-banking integration",
                ],
                [
                    "Three supervised classifiers and one active model",
                    "KNN, Random Forest, XGBoost, deep learning, or SMOTE claims",
                ],
                [
                    "CSV upload, bounded preview, private staff download",
                    "Public dataset hosting or unverified redistribution of the reference CSV",
                ],
                [
                    "Operational volume and flag-rate monitoring",
                    "Live precision/recall claims without verified ground-truth outcomes",
                ],
                [
                    "Local responsive HTML/CSS/JavaScript",
                    "A streaming fraud platform, MFA identity provider, or regulatory certification",
                ],
            ],
        )
    )
    blocks.append(
        note(
            "Ethical boundary",
            "A score is not proof that a person committed fraud. The dataset has no age or demographic columns, so the application makes no age-group or demographic risk claim. Institutional deployments require human review, appeal paths, privacy controls, and subgroup impact analysis using lawfully governed data.",
        )
    )
    return blocks


def literature_chapter():
    blocks = [h1("3. Literature Survey")]
    blocks += paragraphs("""
        The original literature file listed relevant fraud-detection studies but copied abstracts without connecting them to design choices. This revised survey synthesizes the principal themes from those sources and relates them to the implemented classifiers and evaluation strategy. Bibliographic entries appear in Chapter 17.
    """)
    blocks.append(
        table(
            ["Source", "Main theme", "Design implication for FraudGuard"],
            [
                [
                    "Rambola, Varshney & Vishwakarma [1]",
                    "Data-mining techniques for banking fraud",
                    "Use historical labeled patterns as decision support rather than isolated static rules.",
                ],
                [
                    "Malini & Pushpa [2]",
                    "KNN and outlier detection for card fraud",
                    "Distance and anomaly approaches are relevant, but KNN is not part of the documented three-model scope.",
                ],
                [
                    "Sohony, Pratap & Nambiar [3]",
                    "Ensemble learning for card fraud",
                    "Motivates evaluating an ensemble such as AdaBoost alongside linear and probabilistic baselines.",
                ],
                [
                    "Benchaji, Douzi & ElOuahidi [4]",
                    "Classification of imbalanced fraud data",
                    "Confirms that class balance must be addressed without contaminating evaluation data.",
                ],
                [
                    "Seeja & Zareapoor [5]",
                    "FraudMiner frequent-itemset patterns",
                    "Shows the value of transaction-pattern representations where customer histories are available.",
                ],
                [
                    "Awoyemi, Adetunmbi & Oluwadare [6]",
                    "Comparative supervised card-fraud classification",
                    "Supports comparing algorithms on one dataset and split instead of reporting isolated accuracy values.",
                ],
                [
                    "Carcillo et al. [7]",
                    "SCARFF scalable streaming framework",
                    "Highlights a future path to streaming and feedback; FraudGuard deliberately remains request-based.",
                ],
                [
                    "Pourhabibi et al. [8]",
                    "Graph-based anomaly-detection review",
                    "Suggests account-relationship features as future work; the supplied subset lacks account identifiers.",
                ],
                [
                    "Ryman-Tubb, Krause & Garn [9]",
                    "Payment-card AI survey and industry benchmark",
                    "Reinforces the operational importance of false alarms, alert review, and realistic validation.",
                ],
                [
                    "Saito & Rehmsmeier [10]",
                    "Precision–recall analysis under class imbalance",
                    "Justifies PR-AUC and fraud-class recall alongside ROC-AUC and accuracy.",
                ],
            ],
        )
    )
    blocks.append(h2("3.1 Algorithm foundations"))
    blocks.append(h3("Logistic Regression"))
    blocks += paragraphs("""
        Logistic Regression models the log-odds of the positive class as a linear combination of transformed inputs and maps the result through the sigmoid function. It is a useful baseline because training is efficient and its probability output is directly compatible with threshold-based review. Monetary and balance features span several orders of magnitude, so FraudGuard applies median imputation, log1p transformation, and RobustScaler before fitting the classifier.
    """)
    blocks.append(h3("Multinomial Naive Bayes"))
    blocks += paragraphs("""
        Naive Bayes applies Bayes' theorem with a conditional independence assumption. The multinomial event model is commonly used for count-like features and requires nonnegative inputs [11]. FraudGuard includes it to preserve the documented baseline: log1p followed by MinMaxScaler places engineered numeric features in a valid nonnegative range. Because the inputs are continuous financial quantities rather than word counts, this model is treated as a pragmatic baseline, not an assumption that the data are literal multinomial counts.
    """)
    blocks.append(h3("AdaBoost"))
    blocks += paragraphs("""
        AdaBoost builds an ensemble sequentially, increasing the emphasis on observations that earlier weak learners misclassify [12]. FraudGuard uses 120 estimators, learning_rate=0.5, and random_state=42 after median/mode preprocessing and training-only resampling. The ensemble can capture nonlinear interactions such as an emptied origin combined with an unchanged zero-balance destination, which are prominent in synthetic mobile-money fraud patterns.
    """)
    blocks.append(h2("3.2 Class imbalance and evaluation"))
    blocks += paragraphs("""
        SMOTE synthesizes interpolated minority examples [13], whereas RandomOverSampler duplicates randomly selected minority observations. The implementation uses RandomOverSampler—not SMOTE—inside an imbalanced-learn Pipeline. Placing resampling after the train/test split prevents synthetic or duplicated training examples from altering the holdout distribution. Random oversampling can still overfit repeated minority points, so future work should compare stratified cross-validation, SMOTE variants, class weights, and temporal validation rather than assuming one sampler is universally best.
    """)
    blocks.append(h2("3.3 Research gap addressed by this implementation"))
    blocks += paragraphs("""
        FraudGuard does not claim a new learning algorithm. Its contribution is an auditable integration of three documented algorithms with consistent feature engineering, leakage-aware preprocessing, private file handling, explicit authorization, reproducible artifacts, and synchronized technical evidence. This closes the gap between a demonstration notebook or insecure web prototype and a maintainable academic application.
    """)
    return blocks


def existing_system_chapter():
    blocks = [h1("4. Existing System and Baseline Audit")]
    blocks += paragraphs("""
        Banking fraud controls commonly combine static rules, manual investigation, batch scoring, and—in larger estates—streaming machine-learning systems. Rules are transparent and fast but require continual maintenance. Manual review supplies context but does not scale to every transaction. Batch models can analyze large volumes but may act too late for immediate review. Streaming systems add event infrastructure, feature stores, feedback loops, and significant operational cost. The appropriate design depends on latency, volume, data maturity, and governance requirements.
    """)
    blocks.append(h2("4.1 Limitations of common approaches"))
    blocks.append(
        bullets(
            [
                "Static thresholds cannot easily represent interactions among transaction type, amount, and balance changes.",
                "Severe class imbalance can make overall accuracy misleading while fraudulent cases are missed.",
                "False negatives expose institutions to loss; excessive false positives create alert fatigue and customer friction.",
                "Fraud behavior changes over time, so a model without drift monitoring and verified outcomes becomes stale.",
                "Complex models can be difficult to explain unless predictions, model versions, and feature contracts are recorded.",
                "Customer transaction data requires strict confidentiality, retention, access, and audit controls.",
            ]
        )
    )
    blocks.append(h2("4.2 Audited defects in the supplied project"))
    blocks += paragraphs("""
        A source and documentation review was performed before the clean rebuild. The following table records concrete baseline problems and the corresponding replacement. Sensitive SQL dumps, sessions, committed environment files, and legacy pickles were excluded rather than migrated.
    """)
    blocks.append(
        table(
            ["Baseline area", "Observed weakness", "Modernized implementation"],
            [
                [
                    "Secrets and database",
                    "Hardcoded Django secret and MySQL credentials",
                    "Environment/.env configuration; SQLite default; no repository secrets",
                ],
                [
                    "Customer authentication",
                    "Custom user_details table with varchar(25) plaintext password",
                    "Django auth_user PBKDF2 password hashing and validators",
                ],
                [
                    "Staff authentication",
                    "Hardcoded staff sign-in path",
                    "Active is_staff authentication with no default password",
                ],
                [
                    "Authorization",
                    "Session flags without consistent role, status, or ownership checks",
                    "Staff guard, per-request approval guard, owner-scoped result queryset",
                ],
                [
                    "Request safety",
                    "State changes reachable through GET and incomplete CSRF protection",
                    "POST-only mutations with CSRF and safe local next redirects",
                ],
                [
                    "Dataset handling",
                    "Weak upload validation and unbounded table rendering",
                    "25 MB default limit, schema/value checks, 100-row preview, pagination, private storage",
                ],
                [
                    "ML preprocessing",
                    "External/stale encoders and Windows-specific serialized state",
                    "Self-contained pipelines retrained from validated CSV with version metadata",
                ],
                [
                    "Evaluation storage",
                    "Algorithm-specific metric columns duplicated on dataset rows",
                    "Normalized ModelEvaluation rows with full metrics and confusion counts",
                ],
                [
                    "Prediction output",
                    "Label-only output and weak model traceability",
                    "Probability, threshold, evaluation foreign key, owner, and timestamp",
                ],
                [
                    "Frontend and runtime",
                    "Duplicated CDN templates, placeholder charts, committed fdenv",
                    "Local responsive assets, measured tables/bars, pinned dependency files",
                ],
                [
                    "Verification",
                    "No executable project test suite",
                    "23 tests, 90.83% all-module statement coverage, CI and browser smoke checks",
                ],
            ],
        )
    )
    return blocks


def proposed_system_chapter():
    blocks = [h1("5. Proposed System")]
    blocks += paragraphs("""
        FraudGuard separates public access, approved-customer functions, and staff operations while sharing one versioned machine-learning core. Registration creates a Django user and a pending UserProfile in one transaction. Staff review pending profiles and change status through POST requests. Every customer page checks authenticated, active, approved, non-staff status; revocation therefore takes effect on the next request without waiting for a custom session flag to expire.
    """)
    blocks.append(h2("5.1 Staff workflow"))
    blocks.append(
        numbers(
            [
                "Authenticate through /admin-login/ using an active Django staff account.",
                "Review operations totals and filter all, approved, pending, or rejected user profiles.",
                "Upload a CSV; the form validates it completely before creating a private DatasetUpload record.",
                "Inspect summary counts and a bounded preview, or download the original file through a staff-only response.",
                "Train one algorithm or all three on a common stratified split. Training all three persists each run and activates the best new result by F1, PR-AUC, then recall.",
                "Compare exact metrics and confusion matrices, and optionally activate another compatible recorded run.",
                "Filter and monitor the prediction log. Flag rate is explicitly labeled as operational output, not verified fraud prevalence.",
            ]
        )
    )
    blocks.append(h2("5.2 Approved-user workflow"))
    blocks.append(
        numbers(
            [
                "Register and wait for staff approval, then sign in with email and password.",
                "View personal totals and observed outcomes, and update profile details or a validated image of at most 2 MB.",
                "Enter transaction type, amount, and origin/destination balances before and after the transaction.",
                "The prediction service maps form names to the raw schema, loads the trusted active artifact, computes predict_proba, and compares the fraud probability with the artifact threshold.",
                "Persist the evaluation reference, raw inputs, probability, binary assessment, owner, and timestamp before redirecting to the result.",
                "Review personal history; direct access to another user's prediction returns HTTP 404.",
            ]
        )
    )
    blocks.append(h2("5.3 Functional requirements"))
    blocks.append(
        table(
            ["ID", "Requirement", "Implementation evidence"],
            [
                [
                    "FR-01",
                    "Register unique customer accounts with validated passwords",
                    "RegistrationForm + transaction-protected User/UserProfile creation",
                ],
                [
                    "FR-02",
                    "Prevent unapproved or revoked customers from using protected pages",
                    "approved_user_required decorator and authentication tests",
                ],
                [
                    "FR-03",
                    "Allow staff to filter, approve, reject, inspect, and delete users",
                    "staff users, detail, status, and delete routes",
                ],
                [
                    "FR-04",
                    "Validate and privately store transaction CSV files",
                    "DatasetUploadForm, load_dataset, PrivateDatasetStorage",
                ],
                [
                    "FR-05",
                    "Preview at most 100 escaped rows and paginate lists",
                    "dataset_detail and Paginator(per_page=10)",
                ],
                [
                    "FR-06",
                    "Train the three documented algorithms",
                    "build_pipeline and train_models",
                ],
                [
                    "FR-07",
                    "Evaluate all algorithms on identical untouched rows",
                    "Single split in train_models before algorithm loop",
                ],
                [
                    "FR-08",
                    "Activate a compatible model and retain historical runs",
                    "ModelEvaluation.activate and artifact schema check",
                ],
                [
                    "FR-09",
                    "Return probability and threshold label for valid transactions",
                    "predict_transaction and Prediction persistence",
                ],
                [
                    "FR-10",
                    "Restrict customer history/results and provide staff monitoring",
                    "Owner queryset in userapp; staff prediction filters",
                ],
            ],
        )
    )
    blocks.append(h2("5.4 Advantages and constraints"))
    blocks.append(
        bullets(
            [
                "The complete preprocessing and classifier chain travels together, preventing training/serving feature drift.",
                "Private randomized file names and staff-only downloads reduce accidental dataset exposure.",
                "Every prediction points to the exact ModelEvaluation, supporting audit and reproduction.",
                "Pinned dependencies and seed-based commands work without the removed fdenv directory.",
                "Synchronous scoring is simple, but high-throughput banking use would require queuing, caching infrastructure, latency benchmarks, and core-system integration.",
                "Operational monitoring does not estimate live precision or recall until verified outcomes are collected.",
            ]
        )
    )
    return blocks


def study_chapter():
    blocks = [h1("6. System Study and Feasibility")]
    blocks.append(h2("6.1 Technical feasibility"))
    blocks += paragraphs("""
        The implementation uses mature, cross-platform Python libraries and requires no paid service. On the verified Linux/Python 3.13.18 environment, all three algorithms trained and evaluated on the 28,680-row clean dataset in approximately 4.3 seconds during the initial local run; this observation is informational rather than a service-level benchmark. A clean virtual environment installed exclusively from requirements.lock and passed Django's system check. SQLite supports development and testing, while MySQL can be selected through environment variables.
    """)
    blocks.append(h2("6.2 Operational feasibility"))
    blocks += paragraphs("""
        Staff and customer tasks follow explicit, role-specific navigation and bounded tables. Approval is pending by default, invalid uploads return actionable field errors, and unavailable models disable scoring rather than failing silently. Operating the prototype requires basic Django administration, CSV schema familiarity, backup discipline, and an understanding that model scores support—not replace—review procedures. Staff training should cover false positives, false negatives, threshold effects, and data handling.
    """)
    blocks.append(h2("6.3 Economic feasibility"))
    blocks += paragraphs("""
        Python, Django, scikit-learn, imbalanced-learn, SQLite, and the frontend assets have no license fee for this academic use. A small development machine is sufficient for the supplied data. No numerical return-on-investment claim is made because prevented-loss value, alert-review cost, hosting price, and institution-specific base rates were not supplied. A production business case must include engineering, security review, infrastructure, monitoring, analyst time, and customer-friction costs.
    """)
    blocks.append(h2("6.4 Legal, privacy, and model-risk feasibility"))
    blocks += paragraphs("""
        The provided seven-column data does not contain customer names or ages, but uploaded files and profile records can still be sensitive. Deployment requires a lawful basis, retention schedule, least-privilege access, encryption in transit and at rest where appropriate, incident response, and compliance with applicable financial and data-protection obligations. Model governance should document intended use, validation, thresholds, overrides, drift, and subgroup outcomes. Exact redistribution rights for the supplied CSV were not verified, so it remains excluded from Git.
    """)
    blocks.append(h2("6.5 Risk register"))
    blocks.append(
        table(
            ["Risk", "Potential effect", "Current mitigation / remaining action"],
            [
                [
                    "Evaluation leakage",
                    "Inflated metrics",
                    "Deduplicate before split; resample training only; add grouped/temporal validation when fields exist",
                ],
                [
                    "Distribution shift",
                    "Rising missed fraud or false alarms",
                    "Record model versions and flag rates; collect verified outcomes and schedule revalidation",
                ],
                [
                    "False positive review burden",
                    "Delayed legitimate transactions",
                    "Report precision and PR-AUC; tune threshold against institution-specific costs",
                ],
                [
                    "False negatives",
                    "Undetected fraud loss",
                    "Prioritize recall/F1 and human review; do not treat scores as guarantees",
                ],
                [
                    "Artifact tampering",
                    "Code execution during joblib load",
                    "Private permissions, atomic 0600 writes, path/schema checks; load only trusted artifacts",
                ],
                [
                    "Sensitive-data exposure",
                    "Privacy and contractual breach",
                    "Private CSV storage, ignored data/dumps/media, deployment access controls and retention",
                ],
                [
                    "SQLite concurrency limit",
                    "Contention under high write volume",
                    "Use MySQL/PostgreSQL-class production infrastructure and benchmark before scale-up",
                ],
            ],
        )
    )
    return blocks


def modules_chapter():
    blocks = [h1("7. System Modules")]
    blocks += paragraphs("""
        The five high-level modules in the original documentation are retained, but algorithm examples and monitoring claims are corrected to match the code. The table maps each responsibility to its primary source location.
    """)
    blocks.append(
        table(
            ["Module", "Primary files", "Implemented responsibility"],
            [
                [
                    "Public access & authentication",
                    "mainapp/forms.py, mainapp/views.py, userapp/decorators.py",
                    "Home/about/contact, registration, user/staff sign-in, POST logout, per-request approval enforcement",
                ],
                [
                    "Profile & user administration",
                    "userapp/models.py, adminapp/views.py",
                    "Pending/approved/rejected status, profile image validation, staff filters and account detail",
                ],
                [
                    "Data collection & preprocessing",
                    "adminapp/ml/validation.py, adminapp/forms.py, adminapp/storage.py",
                    "Size/schema/type/range/label checks, deduplication, private storage, bounded preview",
                ],
                [
                    "Feature engineering",
                    "adminapp/ml/features.py, constants.py",
                    "Six balance/ratio/account signals plus five raw numeric features and one-hot type",
                ],
                [
                    "Model training & evaluation",
                    "adminapp/ml/training.py, adminapp/services.py",
                    "Shared stratified split, training-only ROS, three classifiers, six metrics, confusion matrices",
                ],
                [
                    "Artifact & model registry",
                    "adminapp/models.py, ml/training.py",
                    "Atomic compressed joblib writes, 0600 permissions, schema validation, mtime-keyed cache, activation",
                ],
                [
                    "Transaction verification",
                    "userapp/forms.py, userapp/services.py, userapp/views.py",
                    "Decimal form validation, raw-schema mapping, probability thresholding, auditable persistence",
                ],
                [
                    "History & monitoring",
                    "userapp/views.py, adminapp/views.py",
                    "Owner history/result, staff outcome filters, operational volume and flag-rate summaries",
                ],
                [
                    "Presentation",
                    "templates/, static/css/app.css, static/js/app.js",
                    "Responsive local-only UI, accessible navigation, tables, forms, progress bars, confirmations",
                ],
                [
                    "Operations & quality",
                    "management/commands/, tests/, scripts/, .github/workflows/",
                    "Demo seeding, JSON evaluation, 23 tests, lint/coverage, diagrams, docs, Chromium smoke tests, CI",
                ],
            ],
        )
    )
    blocks.append(
        figure(
            "docs/figures/ml_pipeline.png",
            "Figure 7.1 — End-to-end training, selection, and prediction pipeline.",
        )
    )
    blocks.append(
        note(
            "Monitoring scope",
            "The application continuously records prediction activity whenever users submit transactions. It does not automatically retrain itself or claim live accuracy without labeled post-decision outcomes.",
        )
    )
    return blocks


def requirements_chapter():
    blocks = [h1("8. System Requirements")]
    blocks.append(h2("8.1 Hardware guidance"))
    blocks += paragraphs("""
        The following are practical recommendations for the supplied 28,745-row CSV, not formal minimum benchmark results. Memory needs grow with CSV row count and feature cardinality.
    """)
    blocks.append(
        table(
            ["Resource", "Development minimum", "Recommended for this dataset"],
            [
                ["Processor", "64-bit dual-core CPU", "2 or more modern vCPUs"],
                ["Memory", "2 GB available RAM", "4 GB or more available RAM"],
                [
                    "Storage",
                    "2 GB free space",
                    "5 GB+ for environments, database, uploads, backups, and artifacts",
                ],
                [
                    "Display",
                    "1280 × 720 desktop",
                    "Responsive layout also verified at 390 × 844 mobile viewport",
                ],
                [
                    "Network",
                    "Package installation access",
                    "No runtime CDN or external API connection required",
                ],
            ],
        )
    )
    blocks.append(h2("8.2 Verified software environment"))
    blocks.append(
        table(
            ["Component", "Version / requirement", "Purpose"],
            [
                ["Python", "3.11–3.13; verified on 3.13.18", "Application and ML runtime"],
                ["Django", "5.2.20", "Web framework, ORM, auth, CSRF, forms, admin"],
                ["scikit-learn", "1.10.0", "Pipelines, preprocessing, classifiers, metrics"],
                ["imbalanced-learn", "0.14.2", "Pipeline-compatible RandomOverSampler"],
                ["pandas / NumPy", "2.3.3 / 2.5.5", "CSV validation and numerical data frames"],
                ["SciPy", "1.18.1", "scikit-learn numerical dependency"],
                ["joblib", "1.6.0", "Compressed model artifact serialization"],
                ["Pillow", "12.3.0", "Profile image validation and documentation assets"],
                [
                    "Database",
                    "SQLite 3 default; optional MySQL with mysqlclient 2.x",
                    "Persistent relational storage; WAMP/XAMPP is not required",
                ],
                [
                    "Frontend",
                    "HTML5, CSS3, vanilla JavaScript",
                    "Local responsive browser interface",
                ],
                [
                    "Quality tooling",
                    "Ruff 0.17.7; coverage 7.18.0; Playwright 1.66.0",
                    "Lint/format, statement coverage, Chromium browser verification",
                ],
                [
                    "Operating system",
                    "Linux verified; Windows/macOS supported by Python tooling",
                    "Cross-platform development with path-independent storage",
                ],
            ],
        )
    )
    blocks.append(h2("8.3 Browser and deployment support"))
    blocks += paragraphs("""
        Chromium 160 was used for automated desktop and mobile-viewport verification. The interface uses standard semantic HTML and CSS without framework-specific browser dependencies, but Firefox, Safari, and Edge were not separately exercised in this pass. Production requires a WSGI/ASGI server, TLS reverse proxy, static-file serving after collectstatic, secure environment configuration, and restricted private-volume permissions. Django's runserver is for development only.
    """)
    return blocks


def environment_chapter():
    blocks = [h1("9. Software Environment and Reproducible Setup")]
    blocks += paragraphs("""
        The committed fdenv virtual environment was removed. A virtual environment is local tooling, not source code; requirements.txt pins direct runtime dependencies and requirements.lock pins the complete verified runtime closure, including joblib's cloudpickle dependency. The release gate tests the lockfile in a fresh virtual environment with pip install --no-deps followed by pip check, preventing pip from silently fetching an omitted package. The project reads a simple KEY=VALUE .env file when present, while real environment variables take precedence.
    """)
    blocks.append(h2("9.1 Quick start on Linux or macOS"))
    blocks.append(
        code("""
git clone <repository-url>
cd fraud-detection-banking
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.lock
cp .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
""")
    )
    blocks.append(h2("9.2 Windows PowerShell activation"))
    blocks.append(
        code("""
py -3.13 -m venv .venv
.venv\\Scripts\\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.lock
Copy-Item .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
""")
    )
    blocks.append(h2("9.3 Demo data and trained models"))
    blocks += paragraphs("""
        The seed_demo command uses the committed synthetic sample by default, creates admin and demo@example.com accounts when absent, and prints randomly generated passwords only when it creates or resets those credentials. Supplying --train evaluates and activates a model. For the excluded reference CSV, pass its local path explicitly.
    """)
    blocks.append(
        code("""
pip install -r requirements-dev.txt
python manage.py seed_demo --train
python manage.py seed_demo --dataset /path/to/fraud_detection.csv --train
python manage.py evaluate_models /path/to/fraud_detection.csv --output docs/model_metrics.json
""")
    )
    blocks.append(h2("9.4 Configuration reference"))
    blocks.append(
        table(
            ["Variable", "Default", "Purpose"],
            [
                [
                    "DJANGO_SECRET_KEY",
                    "Development fallback only",
                    "Required strong unique value when DEBUG=False",
                ],
                ["DJANGO_DEBUG", "True", "Enable only for local development"],
                [
                    "DJANGO_ALLOWED_HOSTS",
                    "localhost, 127.0.0.1, [::1], .e2b.app",
                    "Comma-separated host allowlist; restrict in production",
                ],
                [
                    "DJANGO_CSRF_TRUSTED_ORIGINS",
                    "https://*.e2b.app",
                    "Exact trusted HTTPS origins for production",
                ],
                ["TIME_ZONE", "Asia/Kolkata", "Display timezone with USE_TZ=True"],
                ["DB_ENGINE", "sqlite", "Set mysql to use the optional MySQL configuration"],
                [
                    "DB_NAME / USER / PASSWORD / HOST / PORT",
                    "db.sqlite3 / blank / blank / localhost / 3306",
                    "Database connection settings; DB_NAME may be a SQLite path",
                ],
                ["MEDIA_ROOT", "media", "Profile images; separate from private datasets"],
                ["PRIVATE_DATA_ROOT", "storage", "Private randomized CSV storage"],
                ["MODEL_ARTIFACT_ROOT", "artifacts", "Versioned joblib model payloads"],
                ["MAX_DATASET_MB", "25", "Maximum CSV size; also bounds request memory"],
                [
                    "FRAUD_THRESHOLD",
                    "0.5",
                    "New model decision threshold; must be strictly between 0 and 1",
                ],
                [
                    "DJANGO_SECURE_SSL_REDIRECT",
                    "True when DEBUG=False",
                    "HTTPS redirect behind correctly configured trusted proxy",
                ],
                ["DJANGO_SECURE_HSTS_SECONDS", "31536000", "Production HSTS duration"],
            ],
        )
    )
    blocks.append(h2("9.5 Optional MySQL configuration"))
    blocks.append(
        code("""
pip install -r requirements-mysql.txt
# Create a UTF8MB4 database and least-privilege DB user using your MySQL administration process.
# Then set in .env:
DB_ENGINE=mysql
DB_NAME=fraud_detection
DB_USER=fraudguard_app
DB_PASSWORD=<keep-out-of-git>
DB_HOST=localhost
DB_PORT=3306
python manage.py migrate
""")
    )
    blocks.append(h2("9.6 Quality, browser, and documentation commands"))
    blocks.append(
        code("""
ruff check .
ruff format --check .
python manage.py makemigrations --check --dry-run
python manage.py check
coverage run manage.py test
coverage report --fail-under=85
playwright install chromium
REVIEW_ADMIN_PASSWORD=<local-only> REVIEW_USER_PASSWORD=<local-only> \\
  python scripts/browser_smoke.py
python scripts/build_diagrams.py
python scripts/build_documentation.py
""")
    )
    return blocks


def architecture_chapter():
    blocks = [h1("10. System Architecture")]
    blocks.append(
        figure(
            "docs/figures/system_architecture.png",
            "Figure 10.1 — Layered application, ML, and private persistence architecture.",
        )
    )
    blocks.append(h2("10.1 Application structure"))
    blocks.append(
        table(
            ["Package", "Responsibility"],
            [
                [
                    "proj_fd",
                    "Environment settings, root URLs, ASGI/WSGI entry points, security and storage configuration",
                ],
                [
                    "mainapp",
                    "Public pages, registration, user/staff authentication forms, safe redirect helper, logout route",
                ],
                [
                    "userapp",
                    "UserProfile, approved-user guard, profile/dashboard/prediction/history views, prediction service",
                ],
                [
                    "adminapp",
                    "Private datasets, training/evaluation models and services, staff views, ML package, management commands",
                ],
                [
                    "templates / static",
                    "Namespace-aligned server-rendered pages and local responsive assets",
                ],
                [
                    "tests / scripts",
                    "Isolated temporary-storage tests and reproducible verification/documentation tooling",
                ],
            ],
        )
    )
    blocks.append(h2("10.2 Artifact contract"))
    blocks += paragraphs("""
        A model run writes a compressed joblib payload using a temporary file, chmod 0600, and atomic os.replace. The database stores only its randomized basename. Loading rejects path traversal and non-.joblib names, verifies the raw input schema, and caches up to eight payloads by absolute path and modification nanoseconds. Joblib uses pickle internally; only artifacts created and protected by the trusted application may be loaded.
    """)
    blocks.append(
        table(
            ["Payload key", "Content"],
            [
                ["algorithm / label", "Stable algorithm identifier and display label"],
                [
                    "pipeline",
                    "Complete imblearn Pipeline: features → preprocess → resample → classifier",
                ],
                ["threshold", "Decision threshold recorded at training time"],
                ["input_columns", "Six raw fields required at inference"],
                [
                    "feature_columns",
                    "Eleven numeric signals plus categorical type before one-hot expansion",
                ],
                ["sklearn_version", "Training library version for compatibility diagnostics"],
                ["created_at", "UTC ISO-8601 creation timestamp"],
            ],
        )
    )
    blocks.append(h2("10.3 Security controls"))
    blocks.append(
        table(
            ["Control", "Implementation"],
            [
                [
                    "Password storage",
                    "Django create_user/set_password and password validators; no custom plaintext password field",
                ],
                [
                    "Role separation",
                    "Staff guard for /staff/; approved non-staff guard for user pages; staff login rejects non-staff",
                ],
                [
                    "CSRF and HTTP methods",
                    "CsrfViewMiddleware, template tokens, require_POST on logout and every mutation",
                ],
                [
                    "Object ownership",
                    "Customer result/history querysets filter user=request.user; unknown or foreign IDs return 404",
                ],
                [
                    "Open redirect defense",
                    "url_has_allowed_host_and_scheme with current host and HTTPS requirement",
                ],
                [
                    "Upload safety",
                    "CSV extension/size/schema/value checks; Pillow image parsing and 2 MB limit; randomized private paths",
                ],
                [
                    "Web headers/cookies",
                    "HttpOnly + SameSite=Lax session/CSRF cookies, nosniff, DENY frames, referrer and opener policies",
                ],
                [
                    "Production transport",
                    "Secure cookies, HTTPS redirect, HSTS, proxy header settings when DEBUG=False",
                ],
                [
                    "ORM and templates",
                    "Django ORM parameterization and automatic HTML escaping replace raw SQL/unsafe rendering",
                ],
            ],
        )
    )
    blocks.append(
        note(
            "Production gap",
            "These controls establish a strong application baseline, but no independent penetration test, MFA integration, production load test, WAF configuration, or regulatory audit was performed.",
        )
    )
    return blocks


def ml_chapter(report):
    blocks = [h1("11. Machine-Learning Methodology and Results")]
    blocks.append(h2("11.1 Dataset identity and limitations"))
    blocks += paragraphs(f"""
        Evaluation uses the complete supplied fraud_detection.csv file, SHA-256 {report["sha256"]}. The file has 28,745 rows and seven columns, with no null values and 65 exact full-row duplicates. Its column names resemble a PaySim-derived mobile-money schema [16], but the exact extraction and redistribution provenance of this reduced file were not supplied. The documentation therefore identifies it as the provided dataset rather than claiming it is a UCI dataset or a complete canonical release.

        After removing duplicates, 28,680 rows remain: 20,528 genuine and 8,152 fraudulent. There are no step/timestamp, customer ID, account ID, age, gender, geography, or device columns. Consequently, temporal drift, account-group leakage, demographic risk, and subgroup fairness cannot be evaluated from this file.
    """)
    blocks.append(
        figure(
            "docs/figures/dataset_profile.png",
            "Figure 11.1 — Clean class balance and transaction-type profile.",
        )
    )
    blocks.append(h2("11.2 Raw inputs and engineered features"))
    blocks += paragraphs("""
        Each pipeline receives six raw inputs: transaction type plus five numeric amount/balance fields. TransactionFeatureEngineer adds six numeric signals, producing twelve pre-encoding columns (eleven numeric fields plus type). One-hot expansion across the five observed transaction categories therefore yields sixteen classifier input features on the supplied dataset.
    """)
    blocks.append(
        table(
            ["Feature", "Definition / interpretation"],
            [
                [
                    "type",
                    "One-hot encoded CASH_OUT, PAYMENT, CASH_IN, TRANSFER, or DEBIT; mode imputation",
                ],
                ["amount", "Transaction amount; nonnegative"],
                ["oldbalanceOrg / newbalanceOrig", "Origin account balance before / after"],
                ["oldbalanceDest / newbalanceDest", "Destination account balance before / after"],
                ["origin_balance_error", "|newbalanceOrig + amount − oldbalanceOrg|"],
                ["destination_balance_error", "|oldbalanceDest + amount − newbalanceDest|"],
                [
                    "amount_to_origin_ratio",
                    "amount / (oldbalanceOrg + 1.0); the +1 stabilizes zero balances",
                ],
                ["origin_emptied", "1 when oldbalanceOrg > 0 and newbalanceOrig = 0"],
                ["origin_zero_before", "1 when oldbalanceOrg = 0"],
                ["destination_zero_after", "1 when newbalanceDest = 0"],
                ["isFraud", "Training target only: 0 genuine or 1 fraud; never an inference input"],
            ],
        )
    )
    blocks += paragraphs("""
        Numeric feature blanks are median-imputed within the fitted preprocessing pipeline; non-numeric strings, infinities, and negative values are rejected during dataset validation. Infinite values produced by feature arithmetic are converted to missing before imputation. Unknown categories are safely ignored by OneHotEncoder at inference, although uploads reject unknown transaction types.
    """)
    blocks.append(h2("11.3 Algorithms and preprocessing"))
    blocks.append(
        table(
            ["Algorithm", "Numeric pipeline", "Classifier settings"],
            [
                [
                    "Logistic Regression",
                    "Median impute → log1p → RobustScaler",
                    "max_iter=1500, random_state=42; other library defaults",
                ],
                [
                    "Multinomial Naive Bayes",
                    "Median impute → log1p → MinMaxScaler",
                    "MultinomialNB library defaults (including alpha=1.0)",
                ],
                [
                    "AdaBoost Classifier",
                    "Median impute",
                    "n_estimators=120, learning_rate=0.5, random_state=42",
                ],
            ],
        )
    )
    blocks += paragraphs("""
        load_dataset requires at least 40 unique rows and five examples of each class. All three models receive the same X_train, X_test, y_train, and y_test objects from a stratified 80/20 split with random_state=42. RandomOverSampler(random_state=42) is a pipeline step, so fit resamples only the training partition. Test rows retain the natural 28.42% fraud prevalence.
    """)
    blocks.append(h2("11.4 Metrics and model selection"))
    blocks += paragraphs("""
        Fraud is the positive class. Precision = TP/(TP+FP), recall = TP/(TP+FN), and F1 is their harmonic mean. Accuracy summarizes all correct classifications but can hide minority-class errors. ROC-AUC measures ranking across thresholds; PR-AUC (average precision) focuses on positive-class ranking and is especially informative under imbalance [10]. At prediction time, a probability greater than or equal to the run threshold (0.50 here) is flagged. Automatic selection maximizes F1, then PR-AUC, then recall; staff can manually activate another compatible run.
    """)
    blocks.append(
        table(
            ["Metric", "Logistic Regression", "Multinomial Naive Bayes", "AdaBoost Classifier"],
            metric_rows(report),
        )
    )
    blocks.append(
        figure(
            "docs/figures/model_comparison.png",
            "Figure 11.2 — Held-out comparison. Axis begins at 97%; exact values are printed.",
        )
    )
    blocks.append(
        table(
            ["Algorithm", "TN", "FP", "FN", "TP", "Test rows"],
            [
                [
                    m["label"],
                    m["confusion_matrix"]["tn"],
                    m["confusion_matrix"]["fp"],
                    m["confusion_matrix"]["fn"],
                    m["confusion_matrix"]["tp"],
                    m["test_rows"],
                ]
                for m in report["models"]
            ],
        )
    )
    blocks.append(
        figure(
            "docs/figures/confusion_matrices.png",
            "Figure 11.3 — Confusion matrices on 5,736 untouched test rows.",
        )
    )
    blocks.append(h2("11.5 Interpretation and verified examples"))
    blocks += paragraphs("""
        AdaBoost is selected on this split with one false positive and seven false negatives. Logistic Regression is a close second, while Multinomial Naive Bayes produces more false positives despite high recall. The very high scores reflect strong, learnable balance-pattern rules in this synthetic-style dataset; they must not be generalized to production banking without independent validation.

        Browser verification submitted a TRANSFER of 15,000 with origin balance changing from 15,000 to 0 and destination balance remaining 0. The active AdaBoost artifact returned 68.30% fraud probability and flagged the transaction. A PAYMENT of 100 with consistent origin balances (1,000 → 900) and destination balances (500 → 600) returned 32.00% and was classified likely genuine. These two deterministic examples verify the UI and scoring path; they are not universal fraud rules.
    """)
    blocks.append(h2("11.6 Methodological limitations and next experiments"))
    blocks.append(
        bullets(
            [
                "A single random holdout does not estimate variance; add repeated stratified or nested cross-validation.",
                "Random row splitting may overstate generalization when related transactions exist; use time/account-group splits when fields are available.",
                "Hyperparameters were fixed rather than tuned; compare search on training folds only.",
                "Random oversampling duplicates minority rows; compare class weights and synthetic samplers with leakage-safe validation.",
                "Probability calibration and cost-sensitive threshold selection were not evaluated.",
                "The reduced dataset prevents temporal, behavioral-sequence, graph, and demographic analyses.",
            ]
        )
    )
    blocks.append(
        code(
            "python manage.py evaluate_models /path/to/fraud_detection.csv --output docs/model_metrics.json"
        )
    )
    return blocks


def design_chapter():
    blocks = [h1("12. System Design and UML")]
    blocks += paragraphs("""
        The replacement diagrams model the implemented Django auth user, normalized evaluation registry, private storage, approval checks, and owner-scoped predictions. Editable SVG source, high-resolution PNG, and JPG exports are provided under docs/uml/.
    """)
    diagrams = [
        (
            "12.1 Staff use cases",
            "UseCaseDiagram(Admin).png",
            "Staff authentication, user approval, private data, training, activation, and monitoring.",
        ),
        (
            "12.2 Visitor and approved-user use cases",
            "UseCaseDiagram(user).png",
            "Registration/sign-in plus guarded customer capabilities.",
        ),
        (
            "12.3 Staff activity",
            "ActivityDiagram(Admin).png",
            "Parallel user-administration and validated model-operation flows.",
        ),
        (
            "12.4 User activity",
            "ActivityDiagram(user).png",
            "Approval gate, profile management, transaction scoring, and history.",
        ),
        (
            "12.5 Persistent class model",
            "ClassDiagram.png",
            "Actual persistent entities and non-persistent pipeline components.",
        ),
        (
            "12.6 Level 1 data flow",
            "DFD.png",
            "Processes, external actors, data stores, and scored-record flows.",
        ),
        (
            "12.7 Staff training sequence",
            "SequenceDiagram(Admin).png",
            "CSV validation, common split, three pipelines, transactional persistence, and activation.",
        ),
        (
            "12.8 User verification sequence",
            "SequenceDiagram(User).png",
            "Artifact scoring, prediction persistence, redirect, and ownership enforcement.",
        ),
        (
            "12.9 Deployment",
            "DeploymentDiagram1.png",
            "Browser, TLS proxy, Django runtime, relational database, and private volumes.",
        ),
    ]
    for heading, filename, caption in diagrams:
        blocks.append(h2(heading))
        blocks.append(figure(f"docs/uml/{filename}", f"Figure {heading.split()[0]} — {caption}"))
    blocks.append(h2("12.10 Route and permission summary"))
    blocks.append(
        table(
            ["Route", "Methods", "Access / effect"],
            [
                ["/, /about/, /contact/", "GET", "Public information"],
                ["/register/", "GET, POST", "Visitor; creates pending profile"],
                ["/login/, /admin-login/", "GET, POST", "User email auth / active staff auth"],
                ["/logout/", "POST", "Authenticated; CSRF-protected logout"],
                [
                    "/dashboard/, /profile/, /predict/, /predictions/",
                    "GET; POST where applicable",
                    "Approved non-staff user only",
                ],
                ["/predictions/<id>/", "GET", "Owner only; foreign IDs return 404"],
                ["/staff/ and /staff/users/*", "GET; POST mutations", "Active staff only"],
                [
                    "/staff/datasets/*",
                    "GET; POST upload/train/delete",
                    "Active staff; private FileResponse download",
                ],
                [
                    "/staff/models/* and /staff/analysis/",
                    "GET; POST train/activate",
                    "Active staff; validates selected model artifact",
                ],
                ["/staff/predictions/", "GET", "Active staff; all/genuine/fraud filters"],
                ["/admin/", "Django admin", "Staff/superuser model administration"],
            ],
        )
    )
    return blocks


def schema_model_tables(schema):
    blocks = []
    descriptions = {
        "auth.User": "Django's built-in identity table. username stores the customer's normalized email for non-staff accounts; password contains a salted PBKDF2 hash, never plaintext.",
        "userapp.UserProfile": "One-to-one customer metadata and approval status. Deleting the user cascades to the profile.",
        "adminapp.DatasetUpload": "Metadata for a privately stored CSV. The file column stores a randomized relative path; uploaded_by becomes NULL if that staff user is removed.",
        "adminapp.ModelEvaluation": "One row per trained run with full holdout metrics, confusion counts, threshold, artifact basename, and active flag. Deletion is restricted when predictions reference the run.",
        "adminapp.Prediction": "Immutable-by-workflow scoring record. evaluation uses PROTECT for auditability; user deletion cascades to that user's predictions.",
    }
    for item in schema:
        blocks.append(h2(item["heading"]))
        blocks.append(("p", descriptions[item["label"]]))
        blocks.append(
            table(
                ["Column", "ORM / SQLite type", "Constraints", "Default / validation"], item["rows"]
            )
        )
    return blocks


def data_dictionary_chapter(schema, report):
    blocks = [h1("13. Data Dictionary")]
    blocks += paragraphs("""
        The schema below was generated from live Django model metadata against the default SQLite connection. MySQL maps equivalent ORM fields to its native integer, bigint, varchar, decimal(18,2), double, and datetime(6) types. BigAutoField values appear as integer in SQLite and bigint on databases that distinguish them. Django also maintains auth_group, auth_permission, group/user many-to-many tables, django_content_type, django_admin_log, django_migrations, and django_session.
    """)
    blocks.extend(schema_model_tables(schema))
    blocks.append(h2("13.6 Additional indexes and constraints"))
    blocks.append(
        bullets(
            [
                "userapp_userprofile.user_id is unique and indexed; status has an index for approval filters.",
                "adminapp_modelevaluation has a composite index on (dataset_id, algorithm, trained_at DESC), plus indexes on algorithm, is_active, and trained_at; artifact_name is unique.",
                "adminapp_prediction indexes user_id, evaluation_id, is_fraud, and created_at; numeric transaction values use Decimal(18,2) in forms and model fields.",
                "DatasetUpload deletion removes unused physical CSV/artifact files, but ProtectedError prevents deletion when historical predictions depend on an evaluation.",
                "The application enforces one active evaluation in a transaction. A multi-writer production deployment should additionally enforce or serialize this invariant at the database/service layer.",
            ]
        )
    )
    blocks.append(h2("13.7 CSV data dictionary"))
    blocks.append(
        table(
            ["Column", "Type", "Required rule"],
            [
                [
                    "type",
                    "string",
                    "CASH_OUT, PAYMENT, CASH_IN, TRANSFER, or DEBIT; trimmed and uppercased; blank imputed",
                ],
                ["amount", "float64", "Numeric, finite, nonnegative; blank imputed"],
                ["oldbalanceOrg", "float64", "Numeric, finite, nonnegative; blank imputed"],
                ["newbalanceOrig", "float64", "Numeric, finite, nonnegative; blank imputed"],
                ["oldbalanceDest", "float64", "Numeric, finite, nonnegative; blank imputed"],
                ["newbalanceDest", "float64", "Numeric, finite, nonnegative; blank imputed"],
                ["isFraud", "int8", "Required, nonblank, exactly 0 or 1"],
            ],
        )
    )
    blocks.append(
        note(
            "Removed legacy schema",
            "The former user_details.password, predict form data, and denormalized upload dataset metric columns are not part of this schema. No legacy SQL dump is imported or published.",
        )
    )
    blocks.append(h2("13.8 Reference CSV fingerprint"))
    blocks.append(
        table(
            ["Property", "Value"],
            [
                ["Filename", report["dataset"]],
                ["SHA-256", report["sha256"]],
                ["Raw / clean rows", f"{report['source_rows']:,} / {report['clean_rows']:,}"],
                [
                    "Fraud / genuine clean rows",
                    f"{report['fraud_rows']:,} / {report['genuine_rows']:,}",
                ],
            ],
        )
    )
    return blocks


def testing_chapter(report):
    blocks = [h1("14. System Testing and Verification")]
    blocks += paragraphs("""
        Verification combines isolated Django TestCase suites, real-data model evaluation, static and deployment checks, a clean lockfile installation, and headless Chromium interaction. Tests override MEDIA_ROOT, PRIVATE_DATA_ROOT, and MODEL_ARTIFACT_ROOT to a temporary directory so customer files and local artifacts are never touched. The test database is created and destroyed automatically.
    """)
    blocks.append(h2("14.1 Automated test inventory"))
    tests = [
        ["AUTH-01", "Public home/about/contact render without placeholder copy", "Pass"],
        [
            "AUTH-02",
            "Registration hashes password and leaves profile pending; pending login is denied",
            "Pass",
        ],
        ["AUTH-03", "Approved login succeeds; later rejection revokes access immediately", "Pass"],
        [
            "AUTH-04",
            "Hardcoded admin/admin and non-staff staff login fail; real staff login succeeds",
            "Pass",
        ],
        ["AUTH-05", "GET logout returns 405; POST logout clears session", "Pass"],
        ["ML-01", "Deduplication, extra-column removal, and summary counts", "Pass"],
        [
            "ML-02",
            "Missing schema, negative, nonbinary, unknown type, and non-numeric inputs rejected",
            "Pass",
        ],
        ["ML-03", "Balance errors, ratio, and emptied-origin feature calculations", "Pass"],
        [
            "ML-04",
            "All three pipelines train, score genuine/fraud examples, and reject artifact traversal",
            "Pass",
        ],
        ["FLOW-01", "Anonymous/customer access to staff routes is denied", "Pass"],
        ["FLOW-02", "User status requires POST and rejects an external next redirect", "Pass"],
        [
            "FLOW-03",
            "Private upload, preview, customer download denial, and staff download",
            "Pass",
        ],
        ["FLOW-04", "Invalid non-CSV upload is rejected without storing a dataset", "Pass"],
        [
            "FLOW-05",
            "Train all → compare → predict → monitor; foreign result returns 404; protected deletion",
            "Pass",
        ],
        ["FLOW-06", "Every authenticated customer and staff template renders", "Pass"],
        [
            "CMD-01",
            "evaluate_models writes and prints a reproducible three-model JSON report",
            "Pass",
        ],
        ["CMD-02", "seed_demo is repeatable and creates three evaluated runs", "Pass"],
        ["CMD-03", "seed_demo generates distinct random local passwords", "Pass"],
        ["CMD-04", "Both commands reject missing dataset paths", "Pass"],
        [
            "PROFILE-01",
            "Profile email/details/image update, duplicate email, and 2 MB limit",
            "Pass",
        ],
        [
            "PROFILE-02",
            "Dataset size limit, registration image limit, and template-filter fallback",
            "Pass",
        ],
        ["PROFILE-03", "Staff accounts are redirected away from the customer portal", "Pass"],
        [
            "CLEAN-01",
            "String representations and physical artifact/CSV cleanup after protection is removed",
            "Pass",
        ],
    ]
    blocks.append(table(["ID", "Verified behavior", "Result"], tests))
    blocks.append(
        note(
            "Suite accounting",
            "There are 23 test methods. Parameterized subTest variations are exercised inside their parent methods and are not counted as additional methods.",
        )
    )
    blocks.append(h2("14.2 Quality gate results — 11 December 2026"))
    blocks.append(
        table(
            ["Check", "Command / scope", "Observed result"],
            [
                ["Unit & integration tests", "python manage.py test", "23/23 passed"],
                [
                    "Statement coverage",
                    "coverage run/report with source=adminapp,userapp,mainapp,proj_fd",
                    "991 / 1,091 statements = 90.83% (91% rounded); CI threshold 85%",
                ],
                ["Lint and formatting", "ruff check . and ruff format --check .", "Pass"],
                [
                    "Migration drift",
                    "python manage.py makemigrations --check --dry-run",
                    "No changes detected",
                ],
                ["Django system check", "python manage.py check", "0 issues"],
                [
                    "Production deployment check",
                    "DEBUG=False, strong secret, explicit host; manage.py check --deploy",
                    "0 issues",
                ],
                [
                    "Clean dependencies",
                    "Fresh venv + pip install --no-deps -r requirements.lock + pip check",
                    "Complete closure; no missing packages; manage.py check passed",
                ],
                [
                    "Real-data evaluation",
                    "manage.py evaluate_models data/fraud_detection.csv",
                    "3 models evaluated on 5,736 holdout rows; AdaBoost selected",
                ],
                [
                    "Browser smoke",
                    "Chromium 160, 1440×1000 and 390×844",
                    "16 screenshots; login/upload/training views/both outcomes/menu; zero console errors or body overflow",
                ],
            ],
        )
    )
    blocks.append(h2("14.3 Held-out verification evidence"))
    blocks.append(
        table(
            ["Metric", "Logistic Regression", "Multinomial Naive Bayes", "AdaBoost Classifier"],
            metric_rows(report),
        )
    )
    blocks.append(h2("14.4 Test limitations"))
    blocks.append(
        bullets(
            [
                "Chromium was exercised; Firefox, WebKit/Safari, assistive-technology audits, and formal WCAG certification remain future work.",
                "No production-scale load, soak, failover, backup-restore, or independent penetration test was conducted.",
                "SQLite is used for automated tests; the optional MySQL configuration requires an integration run in the target environment.",
                "Model metrics verify the supplied holdout only; they do not measure live fraud prevalence, latency SLA, calibration, or subgroup fairness.",
            ]
        )
    )
    return blocks


def screenshots_chapter():
    blocks = [h1("15. User Interface and Screenshot Catalog")]
    blocks += paragraphs("""
        All images below were captured from the rebuilt application on 11 December 2026 using local demo accounts and the provided transaction dataset. Password fields are never displayed. The legacy screenshots containing stock placeholder dashboards, personal profile photos, external map embeds, and incorrect charts were removed from the revised catalog.
    """)
    screenshots = [
        (
            "15.1 Public home",
            "home.png",
            "Responsive public landing page and four-stage ML workflow.",
        ),
        (
            "15.2 User sign in",
            "user-login.png",
            "Email-based Django authentication for approved users.",
        ),
        (
            "15.3 User registration",
            "registration.png",
            "Validated account creation with pending default status.",
        ),
        (
            "15.4 Staff sign in",
            "staff-login.png",
            "Restricted staff authentication without hardcoded credentials.",
        ),
        (
            "15.5 Staff dashboard",
            "staff-dashboard.png",
            "Approval totals, operational prediction metrics, active model, and recent activity.",
        ),
        (
            "15.6 User approval",
            "user-approval.png",
            "Status filters and POST-only account actions.",
        ),
        (
            "15.7 Dataset upload",
            "dataset-upload.png",
            "CSV schema guidance and full-file validation before storage.",
        ),
        (
            "15.8 Dataset preview",
            "dataset-preview.png",
            "Class/duplicate summary, latest runs, and bounded escaped preview.",
        ),
        (
            "15.9 Model training",
            "model-training.png",
            "Dataset selection and individual/all-algorithm training cards.",
        ),
        (
            "15.10 Model analysis",
            "model-analysis.png",
            "Measured six-metric comparison and exact confusion matrices.",
        ),
        (
            "15.11 Prediction monitoring",
            "prediction-monitoring.png",
            "Filterable audit log with model and fraud probability.",
        ),
        (
            "15.12 User dashboard",
            "user-dashboard.png",
            "Personal verification totals and active-model context.",
        ),
        (
            "15.13 Flagged result",
            "fraud-result.png",
            "TRANSFER example scored at 68.30% and flagged at the 50% threshold.",
        ),
        (
            "15.14 Likely genuine result",
            "genuine-result.png",
            "Balance-consistent PAYMENT example scored at 32.00%.",
        ),
        (
            "15.15 Mobile home",
            "mobile-home.png",
            "390-pixel responsive landing page with no body overflow.",
        ),
        (
            "15.16 Mobile navigation",
            "mobile-menu.png",
            "Keyboard/touch-accessible expanded navigation state.",
        ),
    ]
    for heading, filename, caption in screenshots:
        blocks.append(h2(heading))
        blocks.append(
            figure(f"docs/screenshots/{filename}", f"Figure {heading.split()[0]} — {caption}")
        )
    return blocks


def conclusion_chapter(report):
    ada = next(m for m in report["models"] if m["algorithm"] == "adaboost")
    blocks = [h1("16. Conclusion and Future Work")]
    blocks += paragraphs(f"""
        FraudGuard now implements the documented admin and customer journeys as a coherent, tested Django application with three comparable machine-learning pipelines. The rebuild removes the committed virtual environment and sensitive legacy artifacts, replaces plaintext/custom authentication and unsafe routes, makes CSV storage private, prevents duplicate and resampling leakage, serializes preprocessing with each model, and records probability-based decisions against an exact evaluation run. Source comments were reduced in favor of descriptive names and small modules.

        On the supplied 28,745-row CSV, deduplication leaves 28,680 rows. Against the shared 5,736-row stratified holdout, AdaBoost ranks first with {percent(ada["metrics"]["accuracy"])} accuracy, {percent(ada["metrics"]["precision"])} fraud precision, {percent(ada["metrics"]["recall"])} fraud recall, {percent(ada["metrics"]["f1_score"])} fraud F1, and {percent(ada["metrics"]["pr_auc"])} PR-AUC. Logistic Regression and Multinomial Naive Bayes provide reproducible comparison baselines. These values supersede the unsupported 97.74% figure in the former conclusion.

        No finding is made about UCI provenance, SMOTE, KNN, Random Forest, XGBoost, or customers aged 19–25: those methods are not used and the supplied data contains no age field. The results demonstrate correct execution and strong fit to this synthetic-style holdout, not production banking efficacy. Human review, institutional policies, and outcome-based monitoring remain essential.
    """)
    blocks.append(h2("16.1 Recommended future work"))
    blocks.append(
        bullets(
            [
                "Obtain a governed dataset with timestamps and pseudonymous account identifiers, then evaluate temporal and grouped holdouts.",
                "Add repeated/nested cross-validation, probability calibration, cost-sensitive threshold selection, and sampler/class-weight comparisons.",
                "Capture verified investigation outcomes to measure live precision, recall, alert burden, drift, and retraining triggers.",
                "Add model explanations and reviewer reason codes while protecting against leakage of sensitive control logic.",
                "Integrate asynchronous scoring/event streams only after latency and throughput requirements justify the operational complexity.",
                "Complete independent security, accessibility, privacy, fairness, MySQL integration, and production load assessments.",
            ]
        )
    )
    return blocks


RESEARCH_REFERENCES = [
    "[1] R. Rambola, P. Varshney, and P. Vishwakarma, ‘Data Mining Techniques for Fraud Detection in Banking Sector,’ 2018 4th International Conference on Computing Communication and Automation (ICCCA), pp. 1–5, 2018. doi: 10.1109/CCAA.2018.8777535.",
    "[2] N. Malini and M. Pushpa, ‘Analysis on credit card fraud identification techniques based on KNN and outlier detection,’ 2017 Third International Conference on Advances in Electrical, Electronics, Information, Communication and Bio-Informatics (AEEICB), pp. 255–258, 2017. doi: 10.1109/AEEICB.2017.7972424.",
    "[3] I. Sohony, R. Pratap, and U. Nambiar, ‘Ensemble learning for credit card fraud detection,’ Proceedings of the ACM India Joint International Conference on Data Science and Management of Data (CoDS-COMAD ’18), pp. 289–294, 2018. doi: 10.1145/3152494.3156815.",
    "[4] I. Benchaji, S. Douzi, and B. ElOuahidi, ‘Using Genetic Algorithm to Improve Classification of Imbalanced Datasets for Credit Card Fraud Detection,’ 2018 2nd Cyber Security in Networking Conference (CSNet), pp. 1–5, 2018. doi: 10.1109/CSNET.2018.8602972.",
    "[5] K. R. Seeja and M. Zareapoor, ‘FraudMiner: A Novel Credit Card Fraud Detection Model Based on Frequent Itemset Mining,’ The Scientific World Journal, 2014, pp. 1–10.",
    "[6] J. O. Awoyemi, A. O. Adetunmbi, and S. A. Oluwadare, ‘Credit card fraud detection using machine learning techniques: A comparative analysis,’ 2017 International Conference on Computing Networking and Informatics (ICCNI), pp. 1–9, 2017.",
    "[7] F. Carcillo, A. Dal Pozzolo, Y.-A. Le Borgne, O. Caelen, Y. Mazzer, and G. Bontempi, ‘SCARFF: a scalable framework for streaming credit card fraud detection with Spark,’ Information Fusion, vol. 41, pp. 182–194, 2018.",
    "[8] T. Pourhabibi, K.-L. Ong, B. H. Kam, and Y. L. Boo, ‘Fraud detection: A systematic literature review of graph-based anomaly detection approaches,’ Decision Support Systems, vol. 133, 113303, 2020.",
    "[9] N. F. Ryman-Tubb, P. Krause, and W. Garn, ‘How Artificial Intelligence and machine learning research impacts payment card fraud detection: A survey and industry benchmark,’ Engineering Applications of Artificial Intelligence, vol. 76, pp. 130–157, 2018.",
    "[10] T. Saito and M. Rehmsmeier, ‘The Precision–Recall Plot Is More Informative than the ROC Plot When Evaluating Binary Classifiers on Imbalanced Datasets,’ PLOS ONE, vol. 10, no. 3, e0118432, 2015. doi: 10.1371/journal.pone.0118432.",
    "[11] A. McCallum and K. Nigam, ‘A Comparison of Event Models for Naive Bayes Text Classification,’ AAAI-98 Workshop on Learning for Text Categorization, pp. 41–48, 1998.",
    "[12] Y. Freund and R. E. Schapire, ‘A Decision-Theoretic Generalization of On-Line Learning and an Application to Boosting,’ Journal of Computer and System Sciences, vol. 55, no. 1, pp. 119–139, 1997. doi: 10.1006/jcss.1997.1504.",
    "[13] N. V. Chawla, K. W. Bowyer, L. O. Hall, and W. P. Kegelmeyer, ‘SMOTE: Synthetic Minority Over-sampling Technique,’ Journal of Artificial Intelligence Research, vol. 16, pp. 321–357, 2002. doi: 10.1613/jair.953.",
    "[14] F. Pedregosa et al., ‘Scikit-learn: Machine Learning in Python,’ Journal of Machine Learning Research, vol. 12, pp. 2825–2830, 2011.",
    "[15] G. Lemaître, F. Nogueira, and C. K. Aridas, ‘Imbalanced-learn: A Python Toolbox to Tackle the Curse of Imbalanced Datasets in Machine Learning,’ Journal of Machine Learning Research, vol. 18, no. 17, pp. 1–5, 2017.",
    "[16] ‘Synthetic Financial Datasets For Fraud Detection’ (PaySim schema reference), Kaggle. https://www.kaggle.com/ntnu-testimon/paysim1. Used only as schema context; exact provenance of the supplied reduced CSV was not verified.",
]

TECHNICAL_BIBLIOGRAPHY = [
    ("Python 3.13 documentation", "https://docs.python.org/3/13/"),
    ("Django 5.2 documentation", "https://docs.djangoproject.com/en/5.2/"),
    ("scikit-learn user guide and API", "https://scikit-learn.org/stable/"),
    ("imbalanced-learn documentation", "https://imbalanced-learn.org/stable/"),
    ("pandas documentation", "https://pandas.pydata.org/docs/"),
    ("NumPy documentation", "https://numpy.org/doc/"),
    ("joblib documentation", "https://joblib.readthedocs.io/"),
    ("Pillow documentation", "https://pillow.readthedocs.io/"),
    ("Ruff documentation", "https://docs.ruff.rs/"),
    ("coverage.py documentation", "https://coverage.readthedocs.io/"),
    ("Playwright for Python", "https://playwright.dev/python/"),
]


def references_chapter(title="17. References"):
    blocks = [h1(title)]
    blocks += paragraphs("""
        The duplicate legacy REFERENCE and REFERENCES files contained encoding artifacts, incomplete annotations, and broken line wrapping. This curated list retains the works used in the revised survey and adds foundational algorithm/evaluation references. Consult the published versions when preparing institution-specific citation formatting.
    """)
    blocks.extend(("p", item) for item in RESEARCH_REFERENCES)
    return blocks


def bibliography_chapter():
    blocks = [h1("18. Technical Bibliography")]
    blocks += paragraphs(
        "Official technical references used for implementation and verification (accessed 11 December 2026):"
    )
    blocks.append(table(["Resource", "URL"], TECHNICAL_BIBLIOGRAPHY))
    return blocks


def corrections_appendix():
    blocks = [h1("Appendix A. Documentation Traceability and Corrections")]
    blocks.append(
        table(
            ["Former statement / artifact", "Verified replacement"],
            [
                [
                    "UCI dataset",
                    "Provided 28,745-row CSV with recorded SHA-256; exact provenance/redistribution not assumed",
                ],
                ["SMOTE resampling", "RandomOverSampler inside training-only imblearn pipelines"],
                [
                    "KNN, Random Forest, XGBoost implementation",
                    "Logistic Regression, Multinomial Naive Bayes, AdaBoost only",
                ],
                [
                    "97.74% performance",
                    "Exact six-metric holdout table; AdaBoost F1 99.75% on this dataset",
                ],
                ["Age 19–25 fraud finding", "Removed: no age or demographic feature exists"],
                [
                    "Plaintext user_details and per-algorithm dataset columns",
                    "Django auth_user + UserProfile + normalized DatasetUpload/ModelEvaluation/Prediction",
                ],
                [
                    "Python 3.8/WAMP-only environment",
                    "Python 3.13.18 verified, SQLite default, optional MySQL, pinned lockfile",
                ],
                [
                    "Generic testing tutorial",
                    "23 executed tests, all-module coverage, deployment/lint/browser/lockfile evidence",
                ],
                [
                    "Generic architecture image and outdated UML",
                    "Implementation-specific layered architecture and nine editable UML replacements",
                ],
                [
                    "23 legacy screenshots and placeholder chart",
                    "16 current Chromium screenshots and measured figures",
                ],
                [
                    "Committed fdenv, SQL dump, media, legacy pickles",
                    "Excluded; reproducible setup and clean retraining",
                ],
            ],
        )
    )
    blocks.append(
        note(
            "Organization profile",
            "The supplied ORGANIZATION PROFILE.docx is retained unchanged in docs/revised/ for provenance. Its organizational claims were outside the technical verification scope.",
        )
    )
    return blocks


def build_chapters(report, schema):
    reference_blocks = references_chapter()
    return [
        Chapter("abstract", "ABSTRACT.docx", "Abstract", abstract_chapter(report)),
        Chapter("introduction", "INTRODUCTION.docx", "Introduction", introduction_chapter()),
        Chapter("literature", "LITERATURE SURVEY.docx", "Literature Survey", literature_chapter()),
        Chapter("existing", "EXISTING SYSTEM.docx", "Existing System", existing_system_chapter()),
        Chapter("proposed", "PROPOSED SYSTEM.docx", "Proposed System", proposed_system_chapter()),
        Chapter("study", "SYSTEM STUDY.docx", "System Study", study_chapter()),
        Chapter("modules", "MODULES.docx", "Modules", modules_chapter()),
        Chapter(
            "requirements",
            "SYSTEM REQUIREMENTS.docx",
            "System Requirements",
            requirements_chapter(),
        ),
        Chapter(
            "environment",
            "SOFTWARE ENVIRONMENT.docx",
            "Software Environment",
            environment_chapter(),
        ),
        Chapter(
            "architecture",
            "SYSTEM ARCHITECTURE.docx",
            "System Architecture",
            architecture_chapter(),
        ),
        Chapter(
            "ml",
            "MACHINE LEARNING EVALUATION.docx",
            "Machine-Learning Evaluation",
            ml_chapter(report),
        ),
        Chapter("design", "SYSTEM DESIGN.docx", "System Design", design_chapter()),
        Chapter(
            "dictionary",
            "DATA DICTIONARY.docx",
            "Data Dictionary",
            data_dictionary_chapter(schema, report),
        ),
        Chapter("testing", "SYSTEM TESTING.docx", "System Testing", testing_chapter(report)),
        Chapter(
            "screenshots",
            "CB1354-FRAUD DETECTION IN BANKING DATA USING.docx",
            "Screenshot Catalog",
            screenshots_chapter(),
        ),
        Chapter("conclusion", "CONCLUSION.docx", "Conclusion", conclusion_chapter(report)),
        Chapter("reference", "REFERENCE.docx", "References", reference_blocks),
        Chapter("references", "REFERENCES.docx", "References", reference_blocks),
        Chapter(
            "bibliography", "BIBLIOGRAPHY.docx", "Technical Bibliography", bibliography_chapter()
        ),
        Chapter("corrections", None, "Documentation Traceability", corrections_appendix()),
    ]
