# Validation Core — בדיקות דשבורדים בפורטל

מסגרת pytest + Playwright שמאמתת 13 דשבורדים בפורטל.  
הבדיקות מכסות טעינה ועדכניות, אינטראקציות בממשק, השוואה לרשומות זהב ב־YAML והשוואה למחסן SQL Server.

מיועד לצוותי **Validation / QA**, **BI**, ו**Data**.  
מסמך חפיפה מלא (מושגי אוטומציה + פירוט הפרויקט): [`docs/HANDOVER.md`](docs/HANDOVER.md).  
היכרות מדורגת קצרה יותר: [`docs/PROJECT_GUIDE.md`](docs/PROJECT_GUIDE.md).  
מקור האמת לכיסוי: [`docs/COVERAGE_CATALOG.md`](docs/COVERAGE_CATALOG.md).

---

## דשבורדים ומקורות אימות

| דשבורד | מזהה | מסד נתונים | רשומת זהב YAML | עמודים | נתונים | בדיקות |
| --- | --- | --- | --- | --- | --- | --- |
| שליטה בניוד | `fleet` | פעיל | פעיל | [pages](pages/fleet/) | [data](data/fleet/) | [ui](tests/ui/fleet/), [sanity](tests/sanity/fleet/), [e2e](tests/e2e/fleet/) |
| ניתוח התרעות | `alerts_analysis` | מושבת | פעיל | [pages](pages/alerts_analysis/) | [data](data/alerts_analysis/) | [ui](tests/ui/alerts_analysis/), [sanity](tests/sanity/alerts_analysis/), [e2e](tests/e2e/alerts_analysis/) |
| צריכת אשראי | `credit_consumption` | אין | פעיל | [pages](pages/credit_consumption/) | [data](data/credit_consumption/) | [ui](tests/ui/credit_consumption/), [sanity](tests/sanity/credit_consumption/) |
| תמונת מצב הפסקות חשמל | `power_outages` | אין | אין | [pages](pages/power_outages/) | — | [ui](tests/ui/power_outages/) |
| מרס"ל | `marsal` | אין | פעיל | [pages](pages/marsal/) | [data](data/marsal/) | [ui](tests/ui/marsal/), [sanity](tests/sanity/marsal/) |
| הערכת מצב רשויות | `authorities_status` | אין | פעיל | [pages](pages/authorities_status/) | [data](data/authorities_status/) | [ui](tests/ui/authorities_status/), [sanity](tests/sanity/authorities_status/) |
| תמ"צ חוסן | `hosen_status` | אין | פעיל | [pages](pages/hosen_status/) | [data](data/hosen_status/) | [ui](tests/ui/hosen_status/), [sanity](tests/sanity/hosen_status/) |
| כשירויות חילוץ במרחב האזרחי | `rescue_capabilities` | אין | פעיל | [pages](pages/rescue_capabilities/) | [data](data/rescue_capabilities/) | [ui](tests/ui/rescue_capabilities/), [sanity](tests/sanity/rescue_capabilities/) |
| ניתוח פניות הסברה | `public_inquiries` | אין | פעיל | [pages](pages/public_inquiries/) | [data](data/public_inquiries/) | [ui](tests/ui/public_inquiries/), [sanity](tests/sanity/public_inquiries/) |
| אירועים המוניים | `mass_events` | אין | פעיל | [pages](pages/mass_events/) | [data](data/mass_events/) | [ui](tests/ui/mass_events/), [sanity](tests/sanity/mass_events/) |
| תמ"צ שליטה - סטטוס הנחיות מצילות חיים | `life_saving_guidelines` | אין | אין | [pages](pages/life_saving_guidelines/) | — | [ui](tests/ui/life_saving_guidelines/) |
| מערכת המאי"ה | `maya_system` | אין | אין | [pages](pages/maya_system/) | — | [ui](tests/ui/maya_system/) |
| תמ"צ מחסים ציבוריים | `public_shelters` | אין | אין | [pages](pages/public_shelters/) | — | [ui](tests/ui/public_shelters/) |

- דשבורד שמסומן "אין" בשתי העמודות נבדק רק בבדיקות ממשק, smoke או עדכניות.
- בדיקת מסד הנתונים של ניתוח התרעות מושבתת כרגע ב־[`tests/e2e/alerts_analysis/test_db_parity.py`](tests/e2e/alerts_analysis/test_db_parity.py). הקובץ `data/alerts_analysis/alerts_contract.yaml` מכיל את שאילתות ה־SQL שלה.
- הפורטל המשותף: [pages/portal](pages/portal/), [data/portal](data/portal/), [tests/ui/portal](tests/ui/portal/).

---

## דרישות מקדימות

| רכיב | הערה |
|------|------|
| Python 3.11+ | מומלץ venv |
| Windows + ODBC Driver 17 for SQL Server | לבדיקות מול מסד נתונים. החיבור הוא `Trusted_Connection` (זהות Windows) |
| גישה ל-SQL Server / Express | לבדיקות `tests/e2e/`. בצי: `[DIM].[Vehicle]`, `[FACT].[SigningReturnVehicle]`, `[FACT].[VehicleFlow]` |
| גישה לפורטל הדשבורדים | SSO / MFA לפי הארגון |
| Chromium ל-Playwright | מותקן בשלב ההתקנה |

---

## התקנה מהירה

```powershell
cd Validation-Core-main
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
playwright install chromium

copy .env.example .env
# ערוך את .env: שרת DB, שמות DB/טבלה, כתובות פורטל
```

פרטי משתני סביבה: [`.env.example`](.env.example) ו-`config/settings.py`.

---

## התחברות (Auth)

1. ודא ש-`MANUAL_LOGIN=true` ב-`.env` בהרצה הראשונה.
2. הרץ טסט קצר (למשל `pytest tests/ui/fleet/test_dashboard_smoke.py`) — ייפתח דפדפן; התחבר לפורטל.
3. הסשן נשמר ל-`auth_state.json` (gitignored) ומשמש בהרצות הבאות.
4. להרצה לא-אינטראקטיבית (לאחר שיש קובץ סשן תקף): `MANUAL_LOGIN=false`.

> **CI / צוות:** נדרשת הסכמה על service account או חידוש מבוקר של `auth_state.json`.  
> כיום אין pipeline — ראו סעיף "הטמעה בצוות".

---

## הרצת טסטים

```powershell
# בדיקות offline
pytest tests/unit/

# בדיקות ממשק של דשבורד אחד
pytest tests/ui/fleet/

# רשומת זהב של דשבורד אחד
pytest tests/sanity/hosen_status/

# השוואה למסד נתונים
pytest tests/e2e/fleet/

# בחירה לפי marker
pytest -m sanity
pytest -m regression
pytest -m data

# סינון לפי תגית ברשומת הזהב
pytest tests/sanity/rescue_capabilities/ --sanity-tag screen_1

# הקלטת וידאו של הריצה
pytest --video tests/ui/fleet/

# איסוף כל הבדיקות בלי להריץ
pytest --collect-only -q tests

# הכל
pytest
```

מטרת כל תיקייה מפורטת ב־[`tests/README.md`](tests/README.md).  
Markers מוגדרים ב-`pytest.ini`: `sanity`, `data`, `regression`, `db_parity`.  
סקריפטי תחזוקה מתוארים ב־[`scripts/README.md`](scripts/README.md).  
פקודות שמורות עם נתיבים ישנים אפשר לעדכן לפי [מיפוי השמות](specs/087-improve-project-navigation/name-mapping.md).

---

## דוחות וארטיפקטים

אחרי כל הרצה נוצרת **תיקייה אחת** תחת `result/runs/<stamp>/` (gitignored).
התיקייה הזו = ריצה אחת = Launch עתידי אחד ב-ReportPortal. הקובץ `result/latest.txt`
מצביע על חותמת הזמן של הריצה האחרונה.

```
result/runs/20261130_090405/
├── manifest.json
├── report.html / junit.xml / run.csv
├── videos/
└── authorities_status/              ← דשבורד
    └── screen2/                     ← מסך
        └── test_authorities_screen2_matches_golden/
            ├── log.txt
            ├── steps.csv
            ├── screenshot.png       ← אם נכשל
            └── trace.zip            ← אם יש
```

| פלט | נתיב בתוך תיקיית הריצה | למי שימושי |
|-----|------|------------|
| Manifest | `manifest.json` | העלאה מאוחרת ל-ReportPortal |
| HTML / JUnit / CSV ריצה | `report.html`, `junit.xml`, `run.csv` | QA / CI |
| לוג + שלבים + צילום + trace | `<dashboard>/<screen>/<test>/` | rp_push / דיבוג |

ה-CSV הוא הדוח העסקי העיקרי לכל בדיקה: שם, סטטוס, תאריך התחלה, תאריך סיום, משך בשניות, פעולה, שאילתה, פלט, עבר/נכשל.  
ב-ReportPortal (עם `--reportportal`) מופיעים סיכום תזמון + אותו קובץ CSV כקובץ מצורף.

---

## מבנה הפרויקט

```
conftest.py                 # רישום תוספי pytest
config/settings.py          # הגדרות מ-.env
core/portal/                # Layer 0 — ReportShell (SSO, קטלוג, iframe, timeouts, last-refresh)
core/components/            # Layer 2 — קוראי ויזואל גנריים (slicer, KPI, gauge, chart)
core/text.py                # נרמול טקסט משותף (תווי BiDi, מירכאות, רווחים, מספרים)
db/connection.py            # מפעל חיבור גנרי
db/clients/<id>.py          # SQL לקריאה בלבד, קובץ לכל דוח
pages/<id>/page.py          # העמוד הראשי של כל דוח
pages/secondary_auth.py     # התחברות ArcGIS משותפת, מחוץ ל-core
data/<id>/                  # Layer 3 — רשומות זהב, קטלוגים וחוזים
data/raw/                   # קובצי Excel לייבוא למחסן
tests/unit/                 # בדיקות offline
tests/ui/<id>/              # ממשק, smoke ועדכניות
tests/sanity/<id>/          # השוואה לרשומת זהב YAML
tests/e2e/<id>/             # השוואה למסד נתונים
tests/helpers/              # קוד עזר משותף
tests/helpers/sanity_yaml/  # טעינת YAML ומנוע השוואה משותף לרשומות זהב
tests/plugins/              # דפדפן, אבחון כשלים ודוחות
scripts/                    # סקריפטי תחזוקה ובדיקות אבחון
reports/                    # CSV ו־manifest לריצה
docs/COVERAGE_CATALOG.md    # קטלוג KPI ↔ DB ↔ טסטים
.specify/memory/constitution.md  # עקרונות שכבות, אי-דליפת דומיין, חוזה הטסטים
```

`<id>` הוא המזהה הקבוע של הדשבורד מהטבלה למעלה. מסך נוסף נשמר כ־`pages/<id>/<screen>_page.py` או `pages/<id>/screen<N>.py`.
עמודים גדולים מפוצלים לפי תחום אחריות לקבצים נוספים באותה תיקייה, והמחלקה הראשית מרכיבה אותם. כך בנויים `pages/authorities_status/`, `pages/public_inquiries/` ו־`pages/hosen_status/`.

### שכבות (Layered Portal)

| שכבה | מיקום | מה מותר |
|------|--------|---------|
| Layer 0 | `core/portal/` (`ReportShell`) | התחברות/SSO, חיפוש קטלוג, המתנה ל-iframe, timeout לטעינת ויזואל, בדיקת עדכניות אחרונה |
| Layer 1 / Domain | `pages/<report>/` | אובייקטי עמוד. צי: `pages/fleet/` |
| Layer 2 | `core/components/` | קוראים גנריים ל-slicer, KPI, gauge ו-chart |
| Layer 3 | `data/<report>/` | `data/fleet/filters.json`, `data/fleet/filter_matrix.json`, `data/alerts_analysis/alerts_contract.yaml` |
| Warehouse | `db/connection.py`, `db/clients/<report>.py` | מפעל חיבור גנרי; SQL של דוח נשאר לקריאה בלבד |
| Helpers | `tests/helpers/` | מנוע parity, פתיחת דשבורד והשוואת YAML |

`ReportShell` ו-`Slicer` חייבים להישאר גנריים: אסור שידלוף אליהם לוגיקה של דשבורד ספציפי.
אחרי שינוי ב-Layer 0 או Layer 2, `pytest` על `tests/ui/fleet/` חייב לעבור ב-100%.

נרמול טקסט מרוכז ב־`core/text.py`. כל קובצי ה־YAML נטענים דרך `tests/helpers/sanity_yaml/loader.py`, וכל השוואה לרשומת זהב עוברת דרך `assert_matches` ב־`tests/helpers/sanity_yaml/compare.py`. כל דשבורד מגדיר את כללי ההשוואה שלו באמצעות `ComparisonRules`.

עקרונות נוספים:

- רפקטורינג אינו משנה את מה שטסט מאמת. כל שינוי בתוצאות pass/fail/skip חייב להיות מפורט ומוסבר.
- קריאה שנכשלה היא כשל של הטסט, ולא ערך ריק או skip.
- `core/` לא מכיל ידע ייחודי לדשבורד מסוים.
- לוגיקה משותפת קיימת במקום אחד; אסור לייבא פונקציות `_private` בין מודולים.
- כל פיצ'ר נמסר בשלבים קטנים, שכל אחד מהם ניתן לאימות בנפרד.

עקרונות מלאים: [`.specify/memory/constitution.md`](.specify/memory/constitution.md).

---

## הוספת דשבורד או בדיקה

1. בחרו מזהה קבוע באנגלית, במילים קטנות המופרדות בקו תחתון.
2. צרו `pages/<id>/page.py` שיורש מ־`ReportShell`, והוסיפו את שם המוצר ל־`data/portal/catalog.yaml`.
3. שמרו נתוני ייחוס ב־`data/<id>/`, ואם יש שאילתות SQL צרו `db/clients/<id>.py`.
4. הוסיפו בדיקות ל־`tests/ui/<id>/`, `tests/sanity/<id>/` או `tests/e2e/<id>/` לפי הכללים ב־[`tests/README.md`](tests/README.md).
5. עדכנו את טבלת הדשבורדים במסמך זה.

יש לעדכן את `README.md` בכל הוספה, הסרה או שינוי שם של דשבורד, שינוי במקור האימות שלו, או העברה של קבצים ופקודות שמתועדים כאן.

---

## הטמעה בצוות (BI / פיתוח)

### לפני שינוי בדשבורד

1. פתחו את [`docs/COVERAGE_CATALOG.md`](docs/COVERAGE_CATALOG.md).
2. זהו את ה-KPI / פילטר / גרף שמשתנה.
3. עדכנו Page Object / שאילתות DB לפי הצ'קליסט בקטלוג.
4. הריצו `pytest -m sanity` ואז `pytest -m regression`.
5. שמרו את ה-CSV מהריצה כראיה לאימות.

### בעלות (RACI מוצע)

| שינוי | BI | Data | Validation |
|-------|----|------|------------|
| כותרת ויזואל / slicer | R | C | A (עדכון selectors) |
| לוגיקת מידה / עמודת סטטוס | C | R | A (עדכון SQL + טסט) |
| טסט חדש / הרחבת מטריצה | C | C | R |

R = Responsible, A = Accountable לעדכון הריפו, C = Consulted.

### מה עדיין חסר להטמעה מלאה ב-CI

- Pipeline (GitHub Actions / Azure DevOps) עם העלאת HTML + CSV
- אסטרטגיית auth לא-אינטראקטיבית מוסכמת
- יעד פרסום קבוע לדוחות (SharePoint / blob / pages)

---

## פתרון תקלות נפוצות

| תסמין | בדיקה |
|--------|--------|
| כשל חיבור ל-DB | ODBC 17 מותקן? `DB_SERVER` / הרשאות Windows ל-SQL? |
| KPI `allocated` / `withdrawn` לא תואמים UI | ודא שיובאו FACT דרך `python scripts/import_excel_to_sql.py`; בדוק פילטרים (Unit/Category/Source חלים גם על FACT) |
| Timeout על iframe / KPI | הגדל `DEFAULT_TIMEOUT`; ודא שהסשן ב-`auth_state.json` עדיין תקף |
| ערכי פילטר לא נמצאים | עדכן `data/fleet/filters.json` לפי הנתונים בסביבה |
| SubUnit לא מופיע | בחר קודם `district` מתאים (cascading) |
| פקודה שמורה לא מוצאת קובץ | בדוק את הנתיב החדש ב[מיפוי השמות](specs/087-improve-project-navigation/name-mapping.md) |

---

## רישיון / מקור

ריפו: Validation-Core — בדיקות אימות לדשבורדים בפורטל.
