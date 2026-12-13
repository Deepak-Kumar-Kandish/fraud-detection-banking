# Revised modular documentation

These files mirror the supplied DOCUMENTATION folder and add a dedicated machine-learning evaluation chapter. The consolidated report is available one level above in DOCX, PDF, HTML, and Markdown formats.

| File | Status |
| --- | --- |
| `ABSTRACT.docx` | Rewritten and aligned to verified code/results |
| `INTRODUCTION.docx` | Rewritten and aligned to verified code/results |
| `LITERATURE SURVEY.docx` | Rewritten and aligned to verified code/results |
| `EXISTING SYSTEM.docx` | Rewritten and aligned to verified code/results |
| `PROPOSED SYSTEM.docx` | Rewritten and aligned to verified code/results |
| `SYSTEM STUDY.docx` | Rewritten and aligned to verified code/results |
| `MODULES.docx` | Rewritten and aligned to verified code/results |
| `SYSTEM REQUIREMENTS.docx` | Rewritten and aligned to verified code/results |
| `SOFTWARE ENVIRONMENT.docx` | Rewritten and aligned to verified code/results |
| `SYSTEM ARCHITECTURE.docx` | Rewritten and aligned to verified code/results |
| `MACHINE LEARNING EVALUATION.docx` | New implementation evidence chapter |
| `SYSTEM DESIGN.docx` | Rewritten and aligned to verified code/results |
| `DATA DICTIONARY.docx` | Rewritten and aligned to verified code/results |
| `SYSTEM TESTING.docx` | Rewritten and aligned to verified code/results |
| `CB1354-FRAUD DETECTION IN BANKING DATA USING.docx` | Rewritten and aligned to verified code/results |
| `CONCLUSION.docx` | Rewritten and aligned to verified code/results |
| `REFERENCE.docx` | Rewritten and aligned to verified code/results |
| `REFERENCES.docx` | Rewritten and aligned to verified code/results |
| `BIBLIOGRAPHY.docx` | Rewritten and aligned to verified code/results |
| `ORGANIZATION PROFILE.docx` | Retained unchanged from supplied material; not independently verified |

## Rebuild

```bash
pip install -r requirements-dev.txt
playwright install chromium
python scripts/build_diagrams.py
python scripts/build_documentation.py
```

The diagram/documentation commands require Playwright's Chromium for PNG/PDF rendering. `ORGANIZATION PROFILE.docx` is preserved when already present; set `ORIGINAL_ORGANIZATION_PROFILE` to copy it from another local source path.
