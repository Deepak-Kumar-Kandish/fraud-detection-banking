import json
import textwrap
from html import escape
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
UML_DIR = ROOT / "docs" / "uml"
FIGURE_DIR = ROOT / "docs" / "figures"

NAVY = "#0f172a"
BLUE = "#2563eb"
BLUE_LIGHT = "#eff6ff"
TEAL = "#0f766e"
TEAL_LIGHT = "#ecfdf5"
AMBER = "#b45309"
AMBER_LIGHT = "#fffbeb"
RED = "#b42318"
RED_LIGHT = "#fff1f2"
SLATE = "#475569"
LINE = "#cbd5e1"
SURFACE = "#f8fafc"
WHITE = "#ffffff"


class Canvas:
    def __init__(self, width, height, title, subtitle=""):
        self.width = width
        self.height = height
        self.items = []
        self.text(width / 2, 44, title, 28, 750, NAVY, "middle")
        if subtitle:
            self.text(width / 2, 75, subtitle, 15, 400, SLATE, "middle")
        self.line(50, 94, width - 50, 94, LINE, 1)

    def add(self, markup):
        self.items.append(markup)

    def text(self, x, y, value, size=16, weight=500, color=NAVY, anchor="start"):
        self.add(
            f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
            f'fill="{color}" text-anchor="{anchor}">{escape(str(value))}</text>'
        )

    def multiline(self, x, y, lines, size=15, weight=450, color=SLATE, anchor="start", gap=22):
        for index, line in enumerate(lines):
            self.text(x, y + index * gap, line, size, weight, color, anchor)

    def rect(self, x, y, width, height, fill=WHITE, stroke=LINE, radius=14, dashed=False):
        dash = ' stroke-dasharray="8 6"' if dashed else ""
        self.add(
            f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{radius}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="1.6"{dash}/>'
        )

    def box(self, x, y, width, height, title, lines=(), fill=WHITE, accent=BLUE, title_size=18):
        self.rect(x, y, width, height, fill, LINE, 14)
        self.add(f'<rect x="{x}" y="{y}" width="6" height="{height}" rx="3" fill="{accent}"/>')
        self.text(x + 22, y + 31, title, title_size, 700, NAVY)
        if lines:
            self.multiline(x + 22, y + 59, lines, 14, 450, SLATE, gap=21)

    def panel(self, x, y, width, height, title, fill=SURFACE, stroke=LINE):
        self.rect(x, y, width, height, fill, stroke, 18, dashed=True)
        self.text(x + 18, y + 28, title, 14, 750, SLATE)

    def line(self, x1, y1, x2, y2, color=SLATE, width=1.8, dashed=False, arrow=False):
        dash = ' stroke-dasharray="7 6"' if dashed else ""
        marker = ' marker-end="url(#arrow)"' if arrow else ""
        self.add(
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" '
            f'stroke-width="{width}"{dash}{marker}/>'
        )

    def path(self, points, color=SLATE, width=1.8, dashed=False, arrow=True):
        coords = " ".join(f"{x},{y}" for x, y in points)
        dash = ' stroke-dasharray="7 6"' if dashed else ""
        marker = ' marker-end="url(#arrow)"' if arrow else ""
        self.add(
            f'<polyline points="{coords}" fill="none" stroke="{color}" '
            f'stroke-width="{width}" stroke-linejoin="round"{dash}{marker}/>'
        )

    def label(self, x, y, value, color=SLATE, size=13, anchor="middle"):
        width = max(36, len(value) * size * 0.57 + 14)
        left = x - width / 2 if anchor == "middle" else x
        self.add(
            f'<rect x="{left}" y="{y - size + 1}" width="{width}" height="{size + 7}" '
            f'rx="4" fill="{WHITE}" opacity="0.96"/>'
        )
        self.text(x if anchor == "middle" else left + 7, y + 2, value, size, 550, color, anchor)

    def ellipse(self, cx, cy, rx, ry, title, fill=BLUE_LIGHT, stroke=BLUE):
        self.add(
            f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="1.8"/>'
        )
        lines = title if isinstance(title, (list, tuple)) else [title]
        start = cy - (len(lines) - 1) * 10 + 5
        self.multiline(cx, start, lines, 15, 600, NAVY, "middle", 20)

    def diamond(self, cx, cy, width, height, lines, fill=AMBER_LIGHT):
        points = f"{cx},{cy - height / 2} {cx + width / 2},{cy} {cx},{cy + height / 2} {cx - width / 2},{cy}"
        self.add(f'<polygon points="{points}" fill="{fill}" stroke="{AMBER}" stroke-width="1.8"/>')
        start = cy - (len(lines) - 1) * 10 + 5
        self.multiline(cx, start, lines, 14, 650, NAVY, "middle", 20)

    def actor(self, x, y, label):
        self.add(
            f'<circle cx="{x}" cy="{y - 34}" r="17" fill="{WHITE}" stroke="{NAVY}" stroke-width="2"/>'
        )
        self.line(x, y - 17, x, y + 27, NAVY, 2)
        self.line(x - 28, y - 2, x + 28, y - 2, NAVY, 2)
        self.line(x, y + 27, x - 24, y + 60, NAVY, 2)
        self.line(x, y + 27, x + 24, y + 60, NAVY, 2)
        self.text(x, y + 88, label, 16, 700, NAVY, "middle")

    def start(self, x, y):
        self.add(f'<circle cx="{x}" cy="{y}" r="11" fill="{NAVY}"/>')

    def end(self, x, y):
        self.add(
            f'<circle cx="{x}" cy="{y}" r="14" fill="{WHITE}" stroke="{NAVY}" stroke-width="3"/>'
        )
        self.add(f'<circle cx="{x}" cy="{y}" r="8" fill="{NAVY}"/>')

    def render(self):
        footer = "FraudGuard · implementation-aligned design · December 2026"
        self.text(self.width - 48, self.height - 20, footer, 12, 450, SLATE, "end")
        return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{self.width}" height="{self.height}" viewBox="0 0 {self.width} {self.height}">
<defs>
  <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
    <path d="M 0 0 L 10 5 L 0 10 z" fill="{SLATE}"/>
  </marker>
  <filter id="shadow" x="-10%" y="-10%" width="120%" height="120%"><feDropShadow dx="0" dy="3" stdDeviation="5" flood-color="#0f172a" flood-opacity="0.08"/></filter>
</defs>
<rect width="100%" height="100%" fill="{WHITE}"/>
<g font-family="Inter, Segoe UI, Arial, sans-serif">{"".join(self.items)}</g>
</svg>'''


def architecture():
    c = Canvas(
        1600,
        980,
        "System Architecture",
        "Layered Django application with private data and model-artifact boundaries",
    )
    c.panel(60, 120, 1480, 140, "CLIENT LAYER · HTTPS")
    c.box(
        280,
        158,
        430,
        78,
        "Approved user browser",
        ["Dashboard · profile · verification · history"],
        BLUE_LIGHT,
        BLUE,
    )
    c.box(
        890,
        158,
        430,
        78,
        "Staff browser",
        ["Approvals · datasets · training · monitoring"],
        TEAL_LIGHT,
        TEAL,
    )
    c.panel(60, 290, 1480, 230, "APPLICATION LAYER · DJANGO 5.2")
    c.box(
        105,
        335,
        300,
        145,
        "Routing & middleware",
        ["URL namespaces", "Sessions & CSRF", "Security headers"],
        WHITE,
        BLUE,
    )
    c.box(
        450,
        335,
        300,
        145,
        "Access guards",
        ["Staff-only workspace", "Approved non-staff users", "Owner-scoped results"],
        WHITE,
        BLUE,
    )
    c.box(
        795,
        335,
        300,
        145,
        "Forms & templates",
        ["Server-side validation", "Responsive local CSS/JS", "POST-only mutations"],
        WHITE,
        BLUE,
    )
    c.box(
        1140,
        335,
        350,
        145,
        "Domain services",
        ["User approval & profiles", "Dataset/training services", "Prediction service"],
        WHITE,
        BLUE,
    )
    c.panel(60, 550, 1480, 180, "MACHINE-LEARNING LAYER · SCIKIT-LEARN + IMBALANCED-LEARN")
    ml_boxes = [
        (90, "CSV validation", ["Schema · ranges · labels"]),
        (390, "Preprocessing", ["Dedup · stratified split"]),
        (690, "Pipeline", ["Features · impute · ROS"]),
        (990, "Evaluation", ["LR · MNB · AdaBoost"]),
        (1290, "Artifact", ["Pipeline · schema · seed"]),
    ]
    for x, title, lines in ml_boxes:
        c.box(x, 600, 220, 95, title, lines, WHITE, TEAL, 16)
    for x in (310, 610, 910, 1210):
        c.line(x, 648, x + 75, 648, SLATE, 2, arrow=True)
    c.panel(60, 760, 1480, 165, "PERSISTENCE LAYER")
    stores = [
        (
            90,
            340,
            "Relational database",
            ["SQLite (default) / MySQL", "Users · profiles · metrics · predictions"],
        ),
        (490, 320, "Private dataset storage", ["Randomized CSV paths", "Staff-only FileResponse"]),
        (
            870,
            320,
            "Model artifact storage",
            ["Versioned joblib files", "Trusted local loading only"],
        ),
        (1250, 260, "Profile media", ["≤ 2 MB images", "DEBUG-only media route"]),
    ]
    for x, width, title, lines in stores:
        c.box(x, 805, width, 90, title, lines, WHITE, AMBER, 16)
    for x in (495, 1105):
        c.line(x, 236, x, 330, SLATE, 2, arrow=True)
    for x in (255, 600, 945, 1315):
        c.line(x, 480, x, 545, SLATE, 1.8, arrow=True)
    for x in (260, 650, 1030, 1380):
        c.line(x, 730, x, 800, SLATE, 1.8, arrow=True)
    return c


def ml_pipeline():
    c = Canvas(
        1600,
        910,
        "Leakage-Safe Machine-Learning Pipeline",
        "Identical raw-input contract for training and single-transaction prediction",
    )
    c.panel(55, 120, 1490, 455, "TRAINING WORKFLOW")
    steps = [
        (
            80,
            150,
            "1 · Validate",
            [
                "Required 7 columns",
                "Known transaction types",
                "Finite nonnegative values",
                "Binary target & class minimums",
            ],
        ),
        (
            385,
            150,
            "2 · Deduplicate",
            [
                "28,745 source rows",
                "65 exact duplicates",
                "28,680 clean rows",
                "Remove before splitting",
            ],
        ),
        (
            690,
            150,
            "3 · Stratified split",
            [
                "80% train: 22,944",
                "20% test: 5,736",
                "random_state = 42",
                "Same X/y indices for all",
            ],
        ),
        (
            995,
            150,
            "4 · Transform",
            [
                "6 engineered features",
                "One-hot transaction type",
                "Median / mode imputation",
                "Log and algorithm scaling",
            ],
        ),
        (
            1300,
            150,
            "5 · Resample",
            ["RandomOverSampler", "Training folds only", "Holdout stays untouched", "Not SMOTE"],
        ),
    ]
    for x, y, title, lines in steps:
        c.box(x, y, 225, 190, title, lines, WHITE, BLUE, 17)
    for x in (305, 610, 915, 1220):
        c.line(x, 245, x + 75, 245, SLATE, 2, arrow=True)
    algorithms = [
        (150, "Logistic Regression", ["log1p + RobustScaler", "max_iter = 1500"]),
        (600, "Multinomial Naive Bayes", ["log1p + MinMaxScaler", "Nonnegative feature space"]),
        (1050, "AdaBoost Classifier", ["120 estimators", "learning_rate = 0.5"]),
    ]
    for x, title, lines in algorithms:
        c.box(x, 405, 350, 125, title, lines, BLUE_LIGHT, TEAL, 18)
    c.line(1412, 340, 1412, 375, SLATE, 1.8)
    c.line(325, 375, 1412, 375, SLATE, 1.8)
    for x in (325, 775, 1225):
        c.line(x, 375, x, 400, SLATE, 1.8, arrow=True)
    c.panel(55, 605, 1490, 245, "SELECTION AND ONLINE DECISION SUPPORT")
    c.box(
        90,
        660,
        380,
        140,
        "Evaluate & select",
        [
            "Accuracy · precision · recall · F1",
            "ROC-AUC · PR-AUC · confusion matrix",
            "Rank: F1 → PR-AUC → recall",
        ],
        TEAL_LIGHT,
        TEAL,
    )
    c.box(
        610,
        660,
        380,
        140,
        "Trusted active artifact",
        [
            "Best run: AdaBoost (provided CSV)",
            "joblib + input schema + metadata",
            "Manual staff override supported",
        ],
        TEAL_LIGHT,
        TEAL,
    )
    c.box(
        1130,
        660,
        380,
        140,
        "Verify & audit",
        [
            "Form → raw feature mapping",
            "predict_proba ≥ 0.50 threshold",
            "Persist owner, model, score, label",
        ],
        TEAL_LIGHT,
        TEAL,
    )
    for x in (325, 775, 1225):
        c.line(x, 530, x, 560, SLATE, 1.8)
    c.line(325, 560, 1225, 560, SLATE, 1.8)
    c.path([(325, 560), (325, 590), (280, 590), (280, 655)], arrow=True)
    c.line(470, 730, 605, 730, SLATE, 2, arrow=True)
    c.line(990, 730, 1125, 730, SLATE, 2, arrow=True)
    return c


def use_case_admin():
    c = Canvas(
        1400,
        920,
        "Staff Use Case Diagram",
        "All workspace actions require an authenticated, active Django staff account",
    )
    c.rect(300, 120, 1030, 735, SURFACE, LINE, 18)
    c.text(325, 150, "FraudGuard staff workspace", 17, 750, NAVY)
    c.actor(135, 445, "Staff member")
    cases = [
        (610, 220, ["Sign in securely", "and view operations"]),
        (1030, 220, ["Filter users and", "approve / reject access"]),
        (610, 390, ["Upload, validate and", "preview private CSVs"]),
        (1030, 390, ["Download or delete", "eligible datasets"]),
        (610, 560, ["Train LR, MNB and", "AdaBoost pipelines"]),
        (1030, 560, ["Compare metrics and", "confusion matrices"]),
        (610, 730, ["Activate a model", "for new predictions"]),
        (1030, 730, ["Monitor prediction", "volume and flag rates"]),
    ]
    for x, y, lines in cases:
        c.ellipse(x, y, 185, 58, lines)
        c.path([(190, 455), (245, 455), (245, y), (x - 188, y)], arrow=False)
    c.path([(795, 560), (855, 560)], dashed=True, arrow=True)
    c.label(825, 545, "«include»", size=12)
    return c


def use_case_user():
    c = Canvas(
        1400,
        940,
        "User Use Case Diagram",
        "Registration creates a pending profile; protected actions require approved non-staff status",
    )
    c.rect(300, 120, 1030, 755, SURFACE, LINE, 18)
    c.text(325, 140, "FraudGuard user portal", 17, 750, NAVY)
    c.actor(120, 200, "Visitor")
    c.actor(120, 590, "Approved user")
    c.ellipse(580, 200, 190, 52, "Register account", AMBER_LIGHT, AMBER)
    c.ellipse(580, 350, 190, 52, "Sign in / sign out", BLUE_LIGHT, BLUE)
    protected = [
        (580, 520, ["View personal", "risk dashboard"]),
        (1050, 275, ["Update profile", "and image"]),
        (1050, 610, ["Submit transaction", "for risk scoring"]),
        (1050, 435, ["View probability and", "genuine / flagged result"]),
        (580, 700, ["Review owner-scoped", "prediction history"]),
    ]
    for x, y, lines in protected:
        c.ellipse(x, y, 190, 52, lines, TEAL_LIGHT, TEAL)
    c.path([(175, 200), (245, 200), (245, 350), (385, 350)], arrow=False)
    c.line(245, 200, 385, 200, SLATE, 1.8)
    c.line(175, 590, 270, 590, SLATE, 1.8)
    c.line(270, 275, 270, 700, SLATE, 1.8)
    for y in (350, 520, 700):
        c.line(270, y, 385, y, SLATE, 1.8)
    for y in (275, 610):
        c.line(270, y, 855, y, SLATE, 1.8)
    c.path([(1050, 558), (1050, 492)], dashed=True, arrow=True)
    c.label(1115, 530, "«include»", size=12)
    for x, y in [(245, 200), (270, 350), (270, 520), (270, 590), (270, 610), (270, 700)]:
        c.add(f'<circle cx="{x}" cy="{y}" r="3.5" fill="{SLATE}"/>')
    return c


def activity_admin():
    c = Canvas(
        1550, 1110, "Staff Activity Diagram", "POST/CSRF protects every state-changing action"
    )
    c.start(775, 125)
    c.box(660, 155, 230, 60, "Submit staff sign-in", [], BLUE_LIGHT, BLUE)
    c.line(775, 136, 775, 150, arrow=True)
    c.diamond(775, 285, 250, 100, ["Active staff", "account?"])
    c.line(775, 215, 775, 230, arrow=True)
    c.box(1080, 250, 250, 70, "Show generic error", ["Do not start a session"], RED_LIGHT, RED)
    c.path([(900, 285), (1075, 285)], arrow=True)
    c.label(990, 270, "No")
    c.box(660, 365, 230, 60, "Open workspace", [], BLUE_LIGHT, BLUE)
    c.path([(775, 335), (775, 360)], arrow=True)
    c.label(805, 352, "Yes", anchor="start")
    c.line(200, 460, 1350, 460, NAVY, 6)
    c.line(775, 425, 775, 457, arrow=True)
    c.text(425, 495, "USER ADMINISTRATION", 13, 750, SLATE, "middle")
    c.text(1080, 495, "DATA & MODEL OPERATIONS", 13, 750, SLATE, "middle")
    c.box(285, 520, 280, 65, "Filter user profiles", [], WHITE, BLUE)
    c.box(285, 625, 280, 65, "Approve or reject", ["Status checked on every request"], WHITE, BLUE)
    c.box(285, 745, 280, 65, "Review account detail", [], WHITE, BLUE)
    c.line(425, 460, 425, 515, arrow=True)
    c.line(425, 585, 425, 620, arrow=True)
    c.line(425, 690, 425, 740, arrow=True)
    c.box(940, 520, 280, 65, "Select or upload CSV", [], WHITE, TEAL)
    c.diamond(1080, 665, 250, 100, ["Schema and values", "valid?"])
    c.box(1270, 625, 230, 80, "Show form error", ["Do not store file"], RED_LIGHT, RED)
    c.box(940, 755, 280, 65, "Store privately", [], WHITE, TEAL)
    c.box(650, 755, 240, 65, "Train 3 models", [], WHITE, TEAL)
    c.box(
        650,
        855,
        570,
        70,
        "Evaluate on shared holdout & activate best",
        ["Staff may activate another recorded run"],
        TEAL_LIGHT,
        TEAL,
    )
    c.line(1080, 460, 1080, 515, arrow=True)
    c.line(1080, 585, 1080, 610, arrow=True)
    c.path([(1205, 665), (1265, 665)], arrow=True)
    c.label(1235, 650, "No")
    c.path([(1385, 625), (1385, 500), (1240, 500), (1240, 552), (1222, 552)], arrow=True)
    c.path([(1080, 715), (1080, 750)], arrow=True)
    c.label(1110, 735, "Yes", anchor="start")
    c.path([(940, 787), (895, 787)], arrow=True)
    c.line(770, 820, 770, 850, arrow=True)
    c.line(200, 970, 1350, 970, NAVY, 6)
    c.path([(425, 810), (425, 965)], arrow=True)
    c.line(935, 925, 935, 965, arrow=True)
    c.box(650, 1000, 250, 55, "Monitor predictions", [], BLUE_LIGHT, BLUE)
    c.line(775, 970, 775, 995, arrow=True)
    c.end(775, 1080)
    c.line(775, 1055, 775, 1062, arrow=True)
    return c


def activity_user():
    c = Canvas(
        1450,
        1060,
        "User Activity Diagram",
        "Approval and ownership checks are enforced server-side",
    )
    c.start(725, 125)
    c.box(590, 155, 270, 65, "Register or sign in", [], BLUE_LIGHT, BLUE)
    c.line(725, 136, 725, 150, arrow=True)
    c.diamond(725, 300, 290, 110, ["Credentials valid", "and approved user?"])
    c.line(725, 220, 725, 240, arrow=True)
    c.box(
        1030,
        265,
        300,
        75,
        "Show status or error",
        ["Pending/rejected users stay out"],
        RED_LIGHT,
        RED,
    )
    c.path([(870, 300), (1025, 300)], arrow=True)
    c.label(950, 285, "No")
    c.box(590, 390, 270, 60, "Open user dashboard", [], BLUE_LIGHT, BLUE)
    c.path([(725, 355), (725, 385)], arrow=True)
    c.label(755, 375, "Yes", anchor="start")
    c.line(190, 485, 1260, 485, NAVY, 6)
    c.line(725, 450, 725, 480, arrow=True)
    c.box(190, 530, 310, 70, "Manage profile", ["Details and ≤ 2 MB image"], WHITE, BLUE)
    c.box(190, 650, 310, 65, "Save validated changes", [], WHITE, BLUE)
    c.line(345, 485, 345, 525, arrow=True)
    c.line(345, 600, 345, 645, arrow=True)
    c.box(640, 530, 320, 70, "Enter transaction", ["Type, amount, four balances"], WHITE, TEAL)
    c.line(800, 485, 800, 525, arrow=True)
    c.diamond(800, 680, 270, 105, ["Active model and", "valid form?"])
    c.line(800, 600, 800, 623, arrow=True)
    c.box(1100, 645, 270, 75, "Show input error", ["Check model and form"], RED_LIGHT, RED)
    c.path([(935, 680), (1095, 680)], arrow=True)
    c.label(1015, 665, "No")
    c.box(
        640,
        780,
        320,
        75,
        "Score and persist",
        ["Probability, threshold label, owner"],
        TEAL_LIGHT,
        TEAL,
    )
    c.path([(800, 733), (800, 775)], arrow=True)
    c.label(830, 758, "Yes", anchor="start")
    c.box(1100, 780, 270, 75, "Show flagged or", ["likely genuine result"], TEAL_LIGHT, TEAL)
    c.line(960, 817, 1095, 817, arrow=True)
    c.line(190, 905, 1260, 905, NAVY, 6)
    c.path([(345, 715), (345, 900)], arrow=True)
    c.path([(1235, 855), (1235, 900)], arrow=True)
    c.box(590, 935, 270, 55, "View private history", [], BLUE_LIGHT, BLUE)
    c.line(725, 905, 725, 930, arrow=True)
    c.end(725, 1025)
    c.line(725, 990, 725, 1007, arrow=True)
    return c


def class_box(c, x, y, width, title, attributes, methods=(), accent=BLUE):
    row = 22
    height = 48 + row * (len(attributes) + len(methods)) + (20 if methods else 12)
    c.rect(x, y, width, height, WHITE, LINE, 8)
    c.add(f'<path d="M {x} {y + 42} H {x + width}" stroke="{LINE}" stroke-width="1.5"/>')
    c.add(f'<rect x="{x}" y="{y}" width="{width}" height="42" rx="8" fill="{accent}"/>')
    c.text(x + width / 2, y + 27, title, 17, 750, WHITE, "middle")
    for index, attr in enumerate(attributes):
        c.text(x + 14, y + 65 + index * row, attr, 13, 450, NAVY)
    if methods:
        split = y + 48 + len(attributes) * row
        c.line(x, split, x + width, split, LINE, 1.2)
        for index, method in enumerate(methods):
            c.text(x + 14, split + 22 + index * row, method, 13, 500, TEAL)
    return height


def class_diagram():
    c = Canvas(
        1720,
        1040,
        "Persistent Domain Class Diagram",
        "Django authentication replaces the legacy custom plaintext user and admin tables",
    )
    class_box(
        c,
        40,
        155,
        340,
        "auth.User",
        [
            "+id: AutoField PK",
            "+username: str unique",
            "+email: str",
            "+password: str (PBKDF2 hash)",
            "+is_staff: bool",
            "+is_active: bool",
        ],
        ["+check_password(raw)", "+set_password(raw)"],
        NAVY,
    )
    class_box(
        c,
        40,
        535,
        340,
        "UserProfile",
        [
            "+id: BigAutoField PK",
            "+user_id: OneToOne FK unique",
            "+full_name: str(120)",
            "+phone: str(20)",
            "+address: str(500)",
            "+image: ImageField?",
            "+status: pending|approved|rejected",
            "+created_at / updated_at",
        ],
        ["+is_approved: bool"],
        BLUE,
    )
    class_box(
        c,
        495,
        140,
        365,
        "DatasetUpload",
        [
            "+id: BigAutoField PK",
            "+file: PrivateFileField",
            "+original_name: str(255)",
            "+uploaded_by_id: FK? → User",
            "+row_count / fraud_count",
            "+genuine_count / duplicate_count",
            "+size_bytes: int",
            "+created_at: datetime",
        ],
        ["+fraud_rate: float", "+delete()"],
        TEAL,
    )
    class_box(
        c,
        955,
        125,
        355,
        "ModelEvaluation",
        [
            "+id: BigAutoField PK",
            "+dataset_id: FK → DatasetUpload",
            "+algorithm: lr|mnb|adaboost",
            "+accuracy / precision / recall",
            "+f1_score / roc_auc / pr_auc",
            "+tn / fp / fn / tp: int",
            "+train_rows / test_rows: int",
            "+threshold: float",
            "+artifact_name: str unique",
            "+is_active: bool",
            "+trained_by_id: FK? → User",
            "+trained_at: datetime",
        ],
        ["+activate()", "+delete()"],
        TEAL,
    )
    class_box(
        c,
        1370,
        205,
        315,
        "Prediction",
        [
            "+id: BigAutoField PK",
            "+user_id: FK → User",
            "+evaluation_id: FK PROTECT",
            "+transaction_type: str",
            "+amount: Decimal(18,2)",
            "+old/new origin: Decimal",
            "+old/new destination: Decimal",
            "+is_fraud: bool",
            "+fraud_probability: float",
            "+created_at: datetime",
        ],
        [],
        BLUE,
    )
    c.line(210, 405, 210, 530, SLATE, 2)
    c.label(165, 455, "1", anchor="middle")
    c.label(255, 515, "0..1", anchor="middle")
    c.path([(380, 250), (450, 250), (450, 230), (490, 230)], arrow=False)
    c.label(435, 215, "0..1 ── 0..*", size=12)
    c.path([(380, 185), (425, 185), (425, 108), (1130, 108), (1130, 120)], dashed=True, arrow=False)
    c.label(760, 108, "trained_by: 0..1 ── 0..*", size=12)
    c.path([(860, 265), (950, 265)], arrow=False)
    c.label(905, 245, "1 ── 0..*", size=12)
    c.path([(1310, 325), (1365, 325)], arrow=False)
    c.label(1338, 305, "1 ── 0..*", size=12)
    c.path([(380, 330), (445, 330), (445, 900), (1515, 900), (1515, 485)], arrow=False)
    c.label(790, 885, "User 1 ── 0..* Prediction (CASCADE)", size=13)
    c.panel(495, 580, 815, 230, "NON-PERSISTENT ML COMPONENTS (NOT DATABASE ENTITIES)", SURFACE)
    c.box(
        525,
        625,
        350,
        145,
        "TransactionFeatureEngineer",
        [
            "6 raw inputs → 12 engineered columns",
            "Balance errors · amount ratio",
            "Empty / zero account signals",
        ],
        WHITE,
        AMBER,
        16,
    )
    c.box(
        925,
        625,
        355,
        145,
        "imblearn.Pipeline",
        [
            "12 columns → 16 encoded features",
            "→ RandomOverSampler → classifier",
            "Saved in versioned joblib artifact",
        ],
        WHITE,
        AMBER,
        16,
    )
    c.path([(1120, 505), (1120, 620)], dashed=True, arrow=True)
    c.path([(1310, 695), (1510, 695), (1510, 490)], dashed=True, arrow=True)
    return c


def dfd():
    c = Canvas(
        1700,
        1050,
        "Level 1 Data Flow Diagram",
        "External entities, validated processes, private files, and auditable prediction records",
    )
    c.box(
        40,
        190,
        220,
        90,
        "E1 · Approved user",
        ["Credentials · profile", "Transaction inputs"],
        BLUE_LIGHT,
        BLUE,
    )
    c.box(
        40,
        660,
        220,
        90,
        "E2 · Staff member",
        ["Approvals · CSVs", "Training / activation"],
        TEAL_LIGHT,
        TEAL,
    )
    processes = [
        (
            390,
            140,
            "P1 · Account & approval",
            ["Register · authenticate", "Check approved / staff status"],
        ),
        (
            390,
            360,
            "P2 · Dataset management",
            ["Validate · deduplicate", "Preview · private download"],
        ),
        (
            390,
            580,
            "P3 · Train & activate",
            ["Shared split · 3 pipelines", "Metrics · best-run selection"],
        ),
        (
            980,
            140,
            "P4 · Verify transaction",
            ["Form validation · scoring", "Threshold classification"],
        ),
        (
            980,
            580,
            "P5 · History & monitoring",
            ["Owner history · staff filters", "Observed operational rates"],
        ),
    ]
    for x, y, title, lines in processes:
        c.ellipse(x + 190, y + 75, 190, 75, [title] + list(lines), WHITE, BLUE if x > 900 else TEAL)
    stores = [
        (820, 370, "D1 · Auth & profiles", ["Hashed passwords · status"]),
        (1230, 370, "D2 · Dataset records", ["Private CSV · row summary"]),
        (820, 820, "D3 · Model evaluations", ["Metrics · active joblib name"]),
        (1370, 700, "D4 · Predictions", ["Owner · inputs · score · label"]),
    ]
    for x, y, title, lines in stores:
        c.rect(x, y, 270, 100, AMBER_LIGHT, AMBER, 4)
        c.line(x, y + 12, x + 270, y + 12, AMBER, 2)
        c.text(x + 14, y + 42, title, 16, 700, NAVY)
        c.multiline(x + 14, y + 68, lines, 13, 450, SLATE)
    c.line(260, 220, 385, 220, arrow=True)
    c.label(323, 202, "auth / profile")
    c.path([(770, 215), (975, 215)], arrow=True)
    c.label(872, 195, "approved session")
    c.path([(260, 250), (310, 250), (310, 325), (1390, 325), (1390, 215), (1365, 215)], arrow=True)
    c.label(690, 325, "transaction form")
    c.path([(770, 230), (800, 230), (800, 395), (815, 395)], arrow=True)
    c.label(795, 315, "user / profile", anchor="end")
    c.path([(260, 700), (300, 700), (300, 310), (420, 310), (420, 290)], arrow=True)
    c.label(300, 490, "approval", anchor="end")
    c.path([(260, 680), (330, 680), (330, 435), (385, 435)], arrow=True)
    c.label(345, 545, "CSV", anchor="start")
    c.path([(260, 715), (350, 715), (350, 655), (385, 655)], arrow=True)
    c.label(350, 600, "train", anchor="start")
    c.path([(740, 480), (740, 535), (1520, 535), (1520, 420), (1505, 420)], arrow=True)
    c.label(1140, 535, "validated file + summary")
    c.line(580, 510, 580, 575, arrow=True)
    c.label(610, 545, "clean rows", anchor="start")
    c.line(770, 655, 820, 835, arrow=True)
    c.label(760, 760, "metrics + artifact")
    c.path([(955, 920), (955, 980), (1660, 980), (1660, 115), (1170, 115), (1170, 135)], arrow=True)
    c.label(1450, 115, "active model")
    c.path([(1090, 870), (1170, 730)], arrow=True)
    c.label(1180, 815, "model metadata")
    c.path([(1345, 245), (1560, 245), (1560, 695)], arrow=True)
    c.label(1560, 475, "persist scored result")
    c.path([(1370, 750), (1170, 675)], arrow=True)
    c.label(1285, 700, "query records")
    c.path([(980, 620), (900, 620), (900, 960), (150, 960), (150, 755)], arrow=True)
    c.label(570, 945, "metrics · comparison · monitoring log")
    return c


def deployment():
    c = Canvas(
        1550,
        900,
        "Deployment Diagram",
        "Development uses runserver; production places Django behind TLS and a WSGI/ASGI server",
    )
    c.box(
        60,
        260,
        280,
        210,
        "Client device",
        [
            "Modern web browser",
            "Responsive HTML5 / CSS / JS",
            "HTTPS only in production",
            "No CDN dependencies",
        ],
        BLUE_LIGHT,
        BLUE,
    )
    c.panel(420, 125, 1070, 680, "TRUSTED APPLICATION HOST / PRIVATE NETWORK")
    c.box(
        470,
        185,
        300,
        155,
        "Reverse proxy",
        [
            "TLS termination",
            "Host / origin allowlists",
            "Static file serving",
            "Trusted forwarded headers",
        ],
        WHITE,
        NAVY,
    )
    c.box(
        900,
        185,
        510,
        155,
        "Python 3.11–3.13 runtime",
        [
            "Gunicorn / uWSGI / ASGI server",
            "Django 5.2 WSGI or ASGI",
            "App: mainapp · userapp · adminapp",
            "Environment-based configuration",
        ],
        WHITE,
        BLUE,
    )
    c.box(
        470,
        455,
        280,
        150,
        "Relational DB",
        ["SQLite (development)", "MySQL 8+ (optional)", "Migrations & constraints"],
        AMBER_LIGHT,
        AMBER,
    )
    c.box(
        800,
        455,
        280,
        150,
        "Private volumes",
        ["storage/: uploaded CSVs", "artifacts/: joblib models", "media/: profile images"],
        AMBER_LIGHT,
        AMBER,
    )
    c.box(
        1130,
        455,
        280,
        150,
        "Operations",
        ["manage.py migrate", "seed_demo / evaluate_models", "Backups · logs · retention"],
        TEAL_LIGHT,
        TEAL,
    )
    c.line(340, 365, 620, 365, SLATE, 2.4, arrow=True)
    c.line(620, 340, 620, 260, SLATE, 2.4, arrow=True)
    c.label(480, 345, "HTTPS : 443")
    c.line(770, 262, 895, 262, SLATE, 2.4, arrow=True)
    c.label(832, 242, "HTTP / WSGI")
    c.path([(1040, 340), (1040, 405), (610, 405), (610, 450)], arrow=True)
    c.label(825, 390, "SQL : 3306 / local file")
    c.line(1140, 340, 940, 450, SLATE, 2, arrow=True)
    c.label(1085, 405, "filesystem I/O")
    c.line(1270, 455, 1270, 345, SLATE, 2, arrow=True)
    c.label(1320, 405, "CLI", anchor="start")
    c.box(
        470,
        675,
        940,
        80,
        "Production boundary",
        ["DEBUG=False · strong secret · least-privilege folders · trusted artifacts only"],
        SURFACE,
        RED,
        16,
    )
    return c


def sequence_message_label(c, x, y, text, anchor="middle"):
    lines = textwrap.wrap(
        text,
        width=34,
        break_long_words=False,
        break_on_hyphens=False,
    ) or [text]
    size = 15
    line_height = 18
    width = max(len(line) for line in lines) * size * 0.56 + 14
    height = len(lines) * line_height + 6
    left = x - width / 2 if anchor == "middle" else x
    top = y - height - 3
    c.add(
        f'<rect x="{left}" y="{top}" width="{width}" height="{height}" '
        f'rx="4" fill="{WHITE}" opacity="0.97"/>'
    )
    text_x = x if anchor == "middle" else left + 7
    c.multiline(text_x, top + 16, lines, size, 500, NAVY, anchor, line_height)


def sequence_diagram(title, subtitle, participants, messages, frames=()):
    width = max(1510, 270 + (len(participants) - 1) * 310)
    frame_gap = 40
    message_ys = [
        215 + index * 52 + sum(frame_gap for _, _, start, _, _ in frames if start <= index)
        for index in range(len(messages))
    ]
    height = message_ys[-1] + 135
    c = Canvas(width, height, title, subtitle)
    margin = 135
    spacing = (width - 2 * margin) / (len(participants) - 1)
    xs = [margin + index * spacing for index in range(len(participants))]
    top = 125
    bottom = height - 65
    for x, participant in zip(xs, participants, strict=True):
        c.rect(x - 105, top, 210, 48, BLUE_LIGHT, BLUE, 8)
        c.text(x, top + 30, participant, 15, 700, NAVY, "middle")
        c.line(x, top + 48, x, bottom, LINE, 1.5, dashed=True)
    for x1, x2, y1, y2, label in frames:
        left = max(30, xs[x1] - 135)
        right = min(width - 30, xs[x2] + 135)
        top_frame = message_ys[y1] - 78
        bottom_frame = message_ys[y2] + 24
        c.rect(
            left,
            top_frame,
            right - left,
            bottom_frame - top_frame,
            "#ffffff00",
            SLATE,
            4,
            dashed=True,
        )
        c.label(left + 10, top_frame + 17, label, color=SLATE, size=13, anchor="start")
    for y, message in zip(message_ys, messages, strict=True):
        source, target, text, kind = message
        x1, x2 = xs[source], xs[target]
        c.add(
            f'<rect x="{x1 - 4}" y="{y - 15}" width="8" height="34" fill="{BLUE_LIGHT}" stroke="{BLUE}"/>'
        )
        if source == target:
            c.path(
                [(x1, y), (x1 + 55, y), (x1 + 55, y + 22), (x1, y + 22)],
                dashed=kind == "return",
                arrow=True,
            )
            sequence_message_label(c, x1 + 65, y, text, "start")
        else:
            c.line(x1, y, x2, y, SLATE, 1.7, dashed=kind == "return", arrow=True)
            sequence_message_label(c, (x1 + x2) / 2, y, text)
    return c


def sequence_admin():
    participants = [
        "Staff",
        "Staff views",
        "Dataset / training service",
        "ML pipelines",
        "DB & private storage",
    ]
    messages = [
        (0, 1, "POST /admin-login/ + CSRF", "sync"),
        (1, 4, "Authenticate active staff user", "sync"),
        (4, 1, "Session established / generic error", "return"),
        (0, 1, "POST CSV to /staff/datasets/upload/", "sync"),
        (1, 2, "Validate extension, size, schema, values", "sync"),
        (2, 4, "Store randomized private CSV + summary", "sync"),
        (0, 1, "POST algorithm=all + CSRF", "sync"),
        (1, 2, "Load clean CSV; deduplicate; split 80/20", "sync"),
        (2, 3, "Fit LR, MNB, AdaBoost on training rows only", "sync"),
        (3, 2, "Return probabilities, metrics, confusion matrices", "return"),
        (2, 4, "Persist 3 artifacts + evaluation rows atomically", "sync"),
        (2, 4, "Activate highest F1 (PR-AUC, recall tie-breakers)", "sync"),
        (1, 0, "302 to algorithm comparison", "return"),
    ]
    frames = [(1, 4, 4, 5, "alt invalid CSV: reject with field error; do not store")]
    return sequence_diagram(
        "Staff Training Sequence Diagram",
        "Private upload, common holdout evaluation, transactional persistence, and activation",
        participants,
        messages,
        frames,
    )


def sequence_user():
    participants = [
        "Approved user",
        "User views / guard",
        "Prediction service",
        "Active joblib pipeline",
        "Relational DB",
    ]
    messages = [
        (0, 1, "POST /login/ + CSRF", "sync"),
        (1, 4, "Verify password hash and approved profile", "sync"),
        (4, 1, "Authenticated session", "return"),
        (0, 1, "POST /predict/ with valid transaction", "sync"),
        (1, 4, "Fetch active ModelEvaluation", "sync"),
        (1, 2, "Map form fields to raw input schema", "sync"),
        (2, 3, "Load trusted artifact; engineer; predict_proba", "sync"),
        (3, 2, "Fraud probability p", "return"),
        (2, 2, "is_fraud = p ≥ evaluation.threshold", "sync"),
        (2, 4, "INSERT Prediction(user, evaluation, inputs, p, label)", "sync"),
        (1, 0, "302 to /predictions/<id>/", "return"),
        (0, 1, "GET result (owner-scoped queryset)", "sync"),
        (1, 0, "200 result or 404 for another user's record", "return"),
    ]
    return sequence_diagram(
        "User Verification Sequence Diagram",
        "Every prediction records the exact model run and is readable only by its owner and staff monitoring",
        participants,
        messages,
    )


def model_charts(report):
    models = report["models"]
    c = Canvas(
        1550,
        850,
        "Held-Out Model Comparison",
        "5,736 stratified test rows · threshold 0.50 · random_state 42 · higher values are better",
    )
    metrics = [
        ("precision", "Fraud precision", BLUE),
        ("recall", "Fraud recall", TEAL),
        ("f1_score", "Fraud F1-score", "#7c3aed"),
        ("pr_auc", "PR-AUC", AMBER),
    ]
    x0, x1 = 380, 1350
    min_value, max_value = 97.0, 100.0
    for tick in (97, 98, 99, 100):
        x = x0 + (tick - min_value) / (max_value - min_value) * (x1 - x0)
        c.line(x, 140, x, 745, "#e2e8f0", 1.2)
        c.text(x, 775, f"{tick}%", 14, 550, SLATE, "middle")
    for model_index, model in enumerate(models):
        group_y = 160 + model_index * 195
        title_lines = (
            ["Multinomial", "Naive Bayes"]
            if model["algorithm"] == "multinomial_nb"
            else [model["label"]]
        )
        c.multiline(70, group_y + 34, title_lines, 18, 750, NAVY, gap=22)
        c.text(
            70, group_y + 88, f"Accuracy {model['metrics']['accuracy'] * 100:.2f}%", 14, 500, SLATE
        )
        for metric_index, (key, label, color) in enumerate(metrics):
            y = group_y + metric_index * 34
            value = model["metrics"][key] * 100
            bar_end = x0 + (value - min_value) / (max_value - min_value) * (x1 - x0)
            c.text(365, y + 18, label, 14, 550, SLATE, "end")
            c.add(f'<rect x="{x0}" y="{y}" width="{x1 - x0}" height="22" rx="6" fill="#f1f5f9"/>')
            c.add(
                f'<rect x="{x0}" y="{y}" width="{bar_end - x0}" height="22" rx="6" fill="{color}"/>'
            )
            c.text(min(bar_end + 10, 1410), y + 17, f"{value:.2f}%", 13, 700, NAVY)
    c.text(
        70,
        815,
        "Note: the horizontal axis starts at 97% to make small differences visible; exact percentages are printed on every bar.",
        14,
        500,
        SLATE,
    )

    matrices = Canvas(
        1550,
        630,
        "Held-Out Confusion Matrices",
        "Rows are actual classes; columns are predicted classes at the 0.50 decision threshold",
    )
    for index, model in enumerate(models):
        x = 55 + index * 505
        cm = model["confusion_matrix"]
        total = sum(cm.values())
        matrices.box(
            x,
            130,
            450,
            425,
            model["label"],
            [
                f"F1 {model['metrics']['f1_score'] * 100:.2f}% · Recall {model['metrics']['recall'] * 100:.2f}%"
            ],
            WHITE,
            BLUE if index < 2 else TEAL,
        )
        cells = [
            (x + 25, 225, "True negative", cm["tn"], BLUE_LIGHT, BLUE),
            (x + 235, 225, "False positive", cm["fp"], AMBER_LIGHT, AMBER),
            (x + 25, 370, "False negative", cm["fn"], RED_LIGHT, RED),
            (x + 235, 370, "True positive", cm["tp"], TEAL_LIGHT, TEAL),
        ]
        for cx, cy, label, value, fill, accent in cells:
            matrices.rect(cx, cy, 190, 120, fill, accent, 12)
            matrices.text(cx + 95, cy + 48, str(value), 30, 800, NAVY, "middle")
            matrices.text(cx + 95, cy + 76, label, 14, 650, SLATE, "middle")
            matrices.text(
                cx + 95,
                cy + 99,
                f"{value / total * 100:.2f}% of test rows",
                12,
                450,
                SLATE,
                "middle",
            )

    profile = Canvas(
        1550,
        720,
        "Provided Dataset Profile",
        "Summary after exact-row deduplication and before the stratified 80/20 split",
    )
    clean = report["clean_rows"]
    fraud = report["fraud_rows"]
    genuine = report["genuine_rows"]
    profile.panel(55, 125, 620, 510, "CLASS DISTRIBUTION · CLEAN ROWS")
    profile.text(365, 205, f"{clean:,}", 52, 800, NAVY, "middle")
    profile.text(365, 238, "unique transactions", 16, 500, SLATE, "middle")
    classes = [("Genuine (0)", genuine, BLUE), ("Fraud (1)", fraud, RED)]
    for index, (label, value, color) in enumerate(classes):
        y = 300 + index * 115
        width = 470 * value / clean
        profile.text(105, y, f"{label} · {value:,}", 16, 650, NAVY)
        profile.text(625, y, f"{value / clean * 100:.2f}%", 16, 750, color, "end")
        profile.add(f'<rect x="105" y="{y + 18}" width="470" height="28" rx="8" fill="#f1f5f9"/>')
        profile.add(
            f'<rect x="105" y="{y + 18}" width="{width}" height="28" rx="8" fill="{color}"/>'
        )
    profile.text(
        105,
        565,
        f"{report['source_rows']:,} raw rows − {report['duplicates_removed']} duplicates",
        15,
        550,
        SLATE,
    )
    profile.text(
        105,
        592,
        f"Train {models[0]['train_rows']:,} · Test {models[0]['test_rows']:,}",
        15,
        550,
        SLATE,
    )

    profile.panel(710, 125, 785, 510, "TRANSACTION TYPE DISTRIBUTION · CLEAN ROWS")
    types = report.get("transaction_types", {})
    maximum = max(types.values(), default=1)
    for index, (name, value) in enumerate(
        sorted(types.items(), key=lambda item: item[1], reverse=True)
    ):
        y = 190 + index * 78
        width = 470 * value / maximum
        profile.text(745, y + 18, name, 15, 650, NAVY)
        profile.add(f'<rect x="900" y="{y}" width="470" height="25" rx="6" fill="#f1f5f9"/>')
        profile.add(f'<rect x="900" y="{y}" width="{width}" height="25" rx="6" fill="{TEAL}"/>')
        profile.text(1460, y + 19, f"{value:,}", 14, 650, SLATE, "end")
    profile.text(
        745, 595, "Seven required columns; no customer age or demographic fields.", 14, 550, SLATE
    )
    return {"model_comparison": c, "confusion_matrices": matrices, "dataset_profile": profile}


def write_and_render(diagrams):
    UML_DIR.mkdir(parents=True, exist_ok=True)
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        for directory, name, canvas in diagrams:
            svg_path = directory / f"{name}.svg"
            png_path = directory / f"{name}.png"
            svg_path.write_text(canvas.render(), encoding="utf-8")
            context = browser.new_context(
                viewport={"width": canvas.width, "height": canvas.height}, device_scale_factor=1.5
            )
            page = context.new_page()
            page.set_content(f'<html><body style="margin:0">{canvas.render()}</body></html>')
            page.locator("svg").screenshot(path=png_path)
            context.close()
            if directory == UML_DIR:
                with Image.open(png_path) as image:
                    image.convert("RGB").save(directory / f"{name}.jpg", quality=92, optimize=True)
            print(f"Wrote {svg_path.relative_to(ROOT)} and {png_path.relative_to(ROOT)}")
        browser.close()


def main():
    report = json.loads((ROOT / "docs" / "model_metrics.json").read_text(encoding="utf-8"))
    diagrams = [
        (FIGURE_DIR, "system_architecture", architecture()),
        (FIGURE_DIR, "ml_pipeline", ml_pipeline()),
        (UML_DIR, "UseCaseDiagram(Admin)", use_case_admin()),
        (UML_DIR, "UseCaseDiagram(user)", use_case_user()),
        (UML_DIR, "ActivityDiagram(Admin)", activity_admin()),
        (UML_DIR, "ActivityDiagram(user)", activity_user()),
        (UML_DIR, "ClassDiagram", class_diagram()),
        (UML_DIR, "DFD", dfd()),
        (UML_DIR, "DeploymentDiagram1", deployment()),
        (UML_DIR, "SequenceDiagram(Admin)", sequence_admin()),
        (UML_DIR, "SequenceDiagram(User)", sequence_user()),
    ]
    diagrams.extend((FIGURE_DIR, name, canvas) for name, canvas in model_charts(report).items())
    write_and_render(diagrams)


if __name__ == "__main__":
    main()
