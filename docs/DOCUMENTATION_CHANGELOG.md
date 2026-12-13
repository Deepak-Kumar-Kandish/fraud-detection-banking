# Documentation update log

Updated: **11 December 2026** against the clean Django/scikit-learn rebuild.

## Substantive corrections

| Former statement / artifact | Verified replacement |
| --- | --- |
| UCI dataset | Provided 28,745-row CSV with recorded SHA-256; exact provenance/redistribution not assumed |
| SMOTE resampling | RandomOverSampler inside training-only imblearn pipelines |
| KNN, Random Forest, XGBoost implementation | Logistic Regression, Multinomial Naive Bayes, AdaBoost only |
| 97.74% performance | Exact six-metric holdout table; AdaBoost F1 99.75% on this dataset |
| Age 19–25 fraud finding | Removed: no age or demographic feature exists |
| Plaintext user_details and per-algorithm dataset columns | Django auth_user + UserProfile + normalized DatasetUpload/ModelEvaluation/Prediction |
| Python 3.8/WAMP-only environment | Python 3.13.18 verified, SQLite default, optional MySQL, pinned lockfile |
| Generic testing tutorial | 23 executed tests, all-module coverage, deployment/lint/browser/lockfile evidence |
| Generic architecture image and outdated UML | Implementation-specific layered architecture and nine editable UML replacements |
| 23 legacy screenshots and placeholder chart | 16 current Chromium screenshots and measured figures |
| Committed fdenv, SQL dump, media, legacy pickles | Excluded; reproducible setup and clean retraining |

## Verification baseline

- 23 Django test methods passing; 991 of 1,091 application statements covered (90.83%).
- Ruff lint/format, migration drift, Django system, and production deployment checks passing.
- Full lockfile installed in a clean virtual environment and passed `manage.py check`.
- Real CSV evaluated with SHA-256 `f6a1735df7e7d243b2b77f976cf3e6394cef333ed87c951c53420e028c820f72`.
- 16 Chromium screenshots captured at desktop/mobile viewports with zero console errors.
- Nine UML diagrams regenerated as editable SVG, PNG, and JPG; 38 embedded legacy DOCX media objects were extracted and reviewed.

## Preservation and exclusions

- `ORGANIZATION PROFILE.docx` is retained unchanged for provenance; organizational claims were not independently verified.
- Original files in Google Drive are not modified by the local build.
- `fdenv`, SQL dumps, raw uploads, user media, sessions, credentials, and legacy pickles are excluded from the repository and revised documentation.
