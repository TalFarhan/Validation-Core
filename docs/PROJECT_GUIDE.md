# מדריך הפרויקט — Validation Core

מסגרת בדיקות לדוחות Power BI בפורטל הארגוני.  
היא פותחת דשבורד בדפדפן, קוראת את מה שמוצג על המסך, ומשווה את זה לערך צפוי: רשומת זהב ב-YAML, שאילתה למחסן SQL Server, או יחס פנימי בין ויזואלים באותו מסך.

הקהל: Validation / QA, BI ו-Data.  
המסמך הזה הוא סדר הקריאה. קטלוג המידות של דשבורד הצי נשאר ב-[`COVERAGE_CATALOG.md`](COVERAGE_CATALOG.md). עקרונות השכבות נשארים ב-[`.specify/memory/constitution.md`](../.specify/memory/constitution.md).

---

## שלב 1 — מושגים וספריות

### 1.1 מה נבדק

המוצר הנבדק הוא דוח Power BI שרץ בתוך iframe בפורטל.  
הבדיקה אינה בודקת את קוד הדוח. היא מתנהגת כמו משתמש: נכנסת לפורטל, פותחת מוצר מהקטלוג, ממתינה שהויזואל מוכן, קוראת מספר או תווית, ומשווה.

### 1.2 מילון

| מושג | משמעות בפרויקט |
|------|----------------|
| פורטל | אתר הקטלוג שממנו נפתח כל דוח. כתובת ב-`LOGIN_URL` / `PORTAL_CATALOG_URL`. |
| דשבורד / דוח | מוצר אחד בקטלוג. לכל דוח יש מילת חיפוש (`DASHBOARD_SEARCH_TERM`) ואובייקט עמוד. |
| iframe | המסגרת שבה Power BI מצייר את הדוח. כל קריאה של KPI, גרף או סלייסר מתבצעת בתוכה. |
| Page Object | מחלקה שמרכזת את הניווט והקריאה של דוח אחד. הטסט קורא למתודה, לא ללוקייטור. |
| `ReportShell` | המעטפת המשותפת: התחברות, חיפוש בקטלוג, המתנה ל-iframe, טריות הנתונים. |
| Slicer | בקר סינון של Power BI (רשימה, תיבת סימון, חיפוש). |
| KPI | כרטיס מספר. הכותרת בעברית שייכת לדוח. אופן הקריאה משותף. |
| Gauge | מד עם מינימום ומקסימום. |
| Golden record | קובץ YAML עם מספרים שצולמו לתרחיש קפוא (טווח תאריכים, מבצע, פילטרים). |
| Parity | השוואה חיה: אותו ויזואל מול שאילתת SQL שמגיעה מחוזה YAML. |
| מחסן (warehouse) | SQL Server. מקור האמת כשהבדיקה היא מול נתונים חיים, לא מול צילום. |
| Marker | תגית pytest שמחליטה איזו משפחה של בדיקות רצה: `sanity`, `data`, `regression`, `db_parity`. |
| שכבה (Layer) | גבול בקוד: מה מותר להיות גנרי, ומה חייב להישאר של דוח אחד. |

### 1.3 ספריות

הגרסאות המדויקות ב-[`requirements.txt`](../requirements.txt). Python הנדרש הוא 3.11+.

| ספרייה | תפקיד כאן | תיעוד |
|--------|-----------|--------|
| [pytest](https://docs.pytest.org/) | איסוף בדיקות, fixtures, markers, דיווח כשל | https://docs.pytest.org/en/stable/ |
| [Playwright ל-Python](https://playwright.dev/python/) | Chromium: ניווט, לחיצה, iframe, המתנות, trace וצילום מסך | https://playwright.dev/python/docs/intro |
| [python-dotenv](https://github.com/theskumar/python-dotenv) | טעינת `.env` אל `config/settings.py` | https://saurabh-kumar.com/python-dotenv/ |
| [PyYAML](https://pyyaml.org/) | קריאת חוזי הבדיקה ורשומות הזהב | https://pyyaml.org/wiki/PyYAMLDocumentation |
| [SQLAlchemy](https://docs.sqlalchemy.org/) 2 | מנוע חיבור ומחרוזות שאילתה לקריאה בלבד | https://docs.sqlalchemy.org/en/20/ |
| [pyodbc](https://github.com/mkleehammer/pyodbc/wiki) | גשר ODBC אל SQL Server עם `Trusted_Connection` | https://github.com/mkleehammer/pyodbc/wiki |
| [pandas](https://pandas.pydata.org/docs/) ו-[openpyxl](https://openpyxl.readthedocs.io/) | קריאה של קובצי ה-Excel הגולמיים תחת `data/raw/` | https://pandas.pydata.org/docs/ |
| [pytest-html](https://pytest-html.readthedocs.io/) | דוח HTML תחת `result/runs/<stamp>/report.html` | https://pytest-html.readthedocs.io/ |
| [pytest-reportportal](https://github.com/reportportal/agent-python-pytest) | דיווח אופציונלי. כבוי כברירת מחדל. מופעל עם `pytest --reportportal` | https://reportportal.io/docs |

הדפדפן עצמו מותקן בנפרד: `playwright install chromium`.  
תיעוד Power BI (המוצר הנבדק, לא ספרייה שלנו): https://learn.microsoft.com/power-bi/

`greenlet` נעול בגרסה כי Playwright תלוי בו. אין לקרוא לו מהבדיקות.

### 1.4 שלושה סוגי "אמת" שהבדיקה יכולה להחזיק

1. **המסך עצמו** — הטריות של הכיתוב "הדשבורד עודכן לאחרונה ב:", או יחס בין שני ויזואלים (יום + לילה = הסכום בלי המתג).
2. **רשומת זהב** — מספרים שנשמרו ב-YAML לתרחיש ידוע. השינוי במחסן אחרי צילום הרשומה ישבור את הבדיקה בכוונה, עד שמעדכנים את הקובץ.
3. **המחסן החי** — שאילתת `SELECT` על הטבלאות. הערך ב-UI חייב להתאים לתוצאת השאילתה בזמן הריצה.

---

## שלב 2 — איך בדיקה גנרית פוגשת דשבורד ו-YAML

הקוד הגנרי לא מכיר "רכבים", "התרעות" או "אשראי".  
הוא יודע לפתוח פורטל, לחפש מחרוזת שקיבל, לקרוא מספר ליד כותרת שקיבל, ולהשוות.  
השם של הדוח, הכותרות בעברית, הפילטרים והמספרים הצפויים מגיעים מבחוץ.

```mermaid
flowchart TD
    test["טסט pytest"] --> fixture["fixture של הסוויטה"]
    fixture --> shell["ReportShell: פורטל, קטלוג, iframe"]
    shell --> page["Page Object של הדוח"]
    page --> readers["קוראים גנריים: Slicer, KPI, Chart, VisualTable"]
    readers --> ui["ערך שנקרא מהמסך"]
    yamlGolden["YAML רשומת זהב"] --> compare["השוואה"]
    yamlParity["YAML חוזה parity: כותרת + SQL"] --> engine["מנוע parity"]
    sql["db/clients: שאילתה חיה"] --> compare
    engine --> compare
    ui --> compare
    ui --> engine
```

### 2.1 מה גנרי ומה של הדוח

| שאלה | מי עונה | איפה |
|------|---------|------|
| איך מתחברים לפורטל ושומרים סשן? | גנרי | `browser_session`, `core/portal/page.py` |
| איזה מוצר לחפש בקטלוג? | הדוח | `DASHBOARD_SEARCH_TERM` על מחלקת העמוד. בצי: `DASHBOARD_SEARCH_TERM` ב-`.env`, ברירת מחדל `שליטה בניוד` |
| מתי הדוח נחשב טעון? | הדוח | `_report_ready_locator()` |
| איך לוחצים על סלייסר? | גנרי | `core/components/slicer.py` |
| איזה סלייסר, ואיזו תווית לבחור? | הדוח | `SlicerDefinition` בעמוד, או ערכים ב-YAML / JSON |
| איך קוראים מספר מכרטיס? | גנרי | `core/components/kpi.py` |
| מה כותרת הכרטיס? | הדוח או ה-YAML | למשל `סה"כ רכבים בשימוש` |
| איך פותחים "הצג כטבלה"? | גנרי | `core/components/visual_table.py` |
| איזה גרף, ואיזו שורת סיכום לדלג? | הדוח | `read_chart_segments` בצי, עם האסימון `סה"כ` |
| מה המספר הנכון? | החוזה | YAML, או SQL ב-`db/clients/` |

אחרי שינוי בקורא גנרי, שער העשן של הצי (`tests/ui/fleet/`) חייב לעבור. זה החוזה של השכבה המשותפת.

### 2.2 חמש משפחות בדיקה

**א. טריות (כמעט כל הדשבורדים)**  
הטסט הוא שורה אחת: `dashboard.verify_freshness()`.  
`ReportShell` מחפש ב-iframe את הכיתוב הגנרי `הדשבורד עודכן לאחרונה ב:` ובודק שהחותמת בתוך 24 שעות. אין YAML ואין SQL.

**ב. רשומת זהב — UI מול YAML**  
הטסט טוען YAML, מפעיל על המסך את אותו תרחיש (מבצע, טווח תאריכים, פילטרים), קורא דרך ה-Page Object, ומשווה מפתח מפתח.

| קובץ | תרחיש קפוא | מי צורך אותו |
|------|------------|--------------|
| `data/fleet/db_sanity_all.yaml` | תמונת צי: סיכום, פילוח יחידות, מקור משיכה, קטגוריות, סיבות זיכוי, שורות כרטסת | `tests/sanity/fleet/` |
| `data/alerts_analysis/db_sanity_am_kalavi.yaml` | מבצע "עם כלביא" במסך תמונת מצב, וטווח תאריכים במסך אוכלוסייה | `tests/sanity/alerts_analysis/`, `tests/sanity/alerts_analysis/` |
| `data/credit_consumption/db_sanity_purim2026.yaml` | פורים 2026: KPI, מגמות, התרעות יומיות, טבלת ייצוא | `tests/sanity/credit_consumption/` |
| `data/public_inquiries/db_sanity.yaml` | פניות הסברה, מענה כתוב, אוקטובר 2026 | הקובץ קיים. אין עדיין סוויטת טסטים שקוראת אותו |

דוגמה מהצי. ה-YAML מחזיק את המספרים. הטסט לא ממציא אותם:

```yaml
summary:
  total_vehicles_in_use: 358
  total_vehicles_received: 363
units_breakdown:
  מחוז צפון: 71
```

הטסט של הגרף קורא את הוויזואל דרך "הצג כטבלה" ומשווה כל תווית לערך בקובץ. אם הגרף לא חשף אף תווית מהרשומה, הבדיקה הקיימת מדווחת `skip`. לפי עיקרון IX ב[חוקה](../.specify/memory/constitution.md), קריאה שנכשלה חייבת לגרום לכשל של הטסט, ולא לערך ריק או ל-`skip`. ערך גלוי שגוי הוא כשל.

**ג. Parity — YAML עם SQL, קוראים גנריים**  
`data/alerts_analysis/alerts_contract.yaml` אינו רשימת מספרים. כל מדד הוא:

- `name` — כותרת הוויזואל על המסך
- `visual` — `kpi`, `gauge`, `chart` או `map`
- `sql_query` — השאילתה, עם `:start_date`, `:end_date`, ולפעמים `:category_id`
- `scope` — כשיש שתי כותרות זהות במסכים שונים

`tests/helpers/db_parity_engine.py` (`validate_dashboard_generic`) טוען את הרשימה, קורא את המסך עם `KPI` ו-`Chart`, מריץ את ה-SQL דרך לקוח שמספק `scalar` / `rows` / `cell`, ונכשל על פער.  
המנוע לא יודע שזו התרעה. הכותרת וה-SQL נשארים בקובץ.  
הטסט `tests/e2e/alerts_analysis/test_db_parity.py` מסומן `db_parity` וכרגע מדולג (`skip`), כדי שהמיקוד יישאר על רשומת הזהב.

**ד. מחסן חי בלי YAML של מספרים — הצי**  
`tests/e2e/fleet/` משווה KPI, טבלה, גרפים וטולטיפים אל `db/clients/fleet.py`.  
הפילטרים שמפעילים את התרחיש יושבים ב-`data/fleet/filters.json` וב-`data/fleet/filter_matrix.json`.  
המיפוי העסקי KPI ↔ טבלה ↔ טסט מתועד ב-[`COVERAGE_CATALOG.md`](COVERAGE_CATALOG.md).

**ה. אינווריאנטים על המסך**  
`tests/ui/alerts_analysis/test_population_invariants.py` לא פונה ל-YAML ולמחסן.  
הוא בודק שהמסך עקבי עם עצמו: ניקוי פילטרים מחזיר את התמונה, וסכום שעות היום והלילה שווה לגרף בלי המתג.

### 2.3 מה קורה בפועל בריצה אחת של רשומת זהב

1. pytest מעלה Chromium ומשחזר `auth_state.json`, או מחכה להתחברות ידנית.
2. ה-fixture בונה את מחלקת העמוד וקורא ל-`navigate`.
3. `ReportShell` פותח את הקטלוג, מחפש את מילת הדוח, נכנס ל-iframe, ומחכה ללוקייטור המוכנות של אותו דוח.
4. הטסט קורא YAML עם `yaml.safe_load`.
5. מתודות העמוד מפעילות את הפילטרים שכתובים ברשומה.
6. מתודות העמוד קוראות כרטיסים וגרפים. הן מרכיבות קוראים גנריים ומעבירות להם כותרות של הדוח.
7. הטסט משווה. פער נכתב כ-`ui=... golden=...`.
8. בסוף הריצה נשמרים HTML, CSV בעברית, ובכשל גם צילום מסך.

---

## שלב 3 — ארכיטקטורה

החלוקה נועדה לאפשר דוח חדש בלי להעתיק התחברות, iframe וסלייסרים, ובלי לשתול מילה של דוח אחד בתוך הקוד המשותף.

```text
בדיקה (tests/)
    קוראת למתודות של אובייקט עמוד
        pages/<דוח>/          שכבת הדוח
            יורשת ReportShell
            מרכיבה Slicer / KPI / Chart / VisualTable
                core/portal/          שכבה 0 — מעטפת הפורטל
                core/components/      שכבה 2 — קוראי ויזואל
        data/<דוח>/           שכבה 3 — חוזים וקטלוגים
        db/clients/<דוח>.py   מחסן, קריאה בלבד
        db/connection.py      מפעל חיבור גנרי
```

יורשים: `BasePage` (timeout ו-retry) → `ReportShell` → עמוד הדוח.  
`Slicer` הוא רכיב שמרכיבים, לא מחלקת בסיס.

### 3.1 שכבה 0 — `core/portal/page.py`

`ReportShell` מחזיק רק התנהגות של כל דוח Power BI בפורטל:

- כניסה ו-SSO
- חיפוש בקטלוג לפי המחרוזת שהעמוד מספק
- המתנה ל-iframe ולטעינת ויזואל
- כיתוב הטריות
- נקודת הרחבה `_bypass_secondary_auth` — ברירת המחדל ריקה. דוחות ArcGIS מממשים אותה ב-`pages/secondary_auth.py`, מחוץ ל-`core/`

העמוד של הדוח חייב לממש `_report_ready_locator`. בלי זה אי אפשר לדעת שהדוח הנכון עלה.

### 3.2 שכבת הדוח — `pages/<report>/`

כאן מותרות כותרות, שמות סלייסרים, טאבים, טולטיפים ו-drill-down.  
הטסטים מייבאים את המחלקה. אסור להגדיר אובייקט עמוד בתוך `tests/`.

הקבצים המרכזיים:

| דוח | מחלקה | קובץ |
|-----|--------|------|
| צי | `MainDashboardPage` | `pages/fleet/page.py` |
| התרעות | `AlertsAnalysisPage` | `pages/alerts_analysis/page.py` |
| אוכלוסייה (עמוד 2 של התרעות) | `AlertsPopulationPage` | `pages/alerts_analysis/population_page.py` |
| תמונת מצב (עמוד 1 של התרעות) | `StatusPicturePage` | `pages/alerts_analysis/status_picture_page.py` |
| צריכת אשראי | `CreditConsumptionPage` | `pages/credit_consumption/page.py` |
| שאר המוצרים | מחלקה דקה על `ReportShell` | `pages/<שם>/page.py` |

עמודים גדולים מפוצלים לפי תחום אחריות לקבצים נוספים באותה תיקייה, והמחלקה הראשית מרכיבה אותם. כך בנויים `pages/authorities_status/`, `pages/public_inquiries/` ו־`pages/hosen_status/`.

### 3.3 שכבה 2 — `core/components/`

| מודול | יודע | לא יודע |
|-------|------|---------|
| `slicer.py` | dropdown, checkbox, search, "נקה את כל" | שמות עסקיים של פילטרים |
| `kpi.py` | איתור כרטיס לפי כותרת, נרמול מספר, סקאלת gauge | שמות KPI |
| `chart.py` | סדר קטגוריות, סימני data, מקרא | טולטיפ ו-drill-down |
| `visual.py` | scope, ריק מול אפס, ספירת סימנים | שמות דוחות |
| `visual_table.py` | קליק ימני, "הצג כטבלה" / "Show as a table", קריאת גריד, "חזרה לדוח" | כותרת גרף של הצי, אסימון `סה"כ` |

#### Shared Power BI actions

Dashboard pages use these public actions and supply their own titles, labels, and generic options.

| Action | Public API |
| --- | --- |
| Dismiss a menu or backdrop | `ReportShell.dismiss_overlay(options=OverlayOptions(...), target=...)`. Standalone components call `ReportShell.dismiss_overlay_for(page, frame_provider, options=..., target=...)`. |
| Secondary authentication | A gated dashboard sets `secondary_auth_handler = staticmethod(bypass_secondary_auth)`. `ReportShell` dispatches the handler; the default is a no-op. The sign-in flow remains in `pages/secondary_auth.py`. |
| Find a visual container | `find_visual_container(root, title, anchor=..., options=VisualContainerOptions(...), retry_page=...)` in `core/components/visual.py`. |
| Find and fill an input | `find_input(frame, labels, exact=...)` and `fill_input(page, target, value, options=InputOptions(...), retry_page=...)` in `core/components/input.py`. |
| Read a KPI | `KPI.read(title, container=..., scope=..., options=KPIReadOptions(...))`, `read_kpi_locator(locator, output=...)`, and `read_kpi_snapshot(title, options)` in `core/components/kpi.py`. |
| Scroll a virtual grid | `scroll_grid(grid, mode)` and `wait_for_grid_paint(grid)` in `core/components/virtual_grid.py`. |

`tests/unit/test_core_public_imports.py` checks that dashboard pages use only public functions from `core/`.

### 3.4 שכבה 3 — `data/<report>/`

`core/` לא קורא את הקבצים האלה.

| נתיב | תוכן |
|------|------|
| `data/fleet/db_sanity_all.yaml` | רשומת זהב של הצי |
| `data/fleet/filters.json` | ערכי סלייסר לתרחישים |
| `data/fleet/filter_matrix.json` | צירופי סינון לרגרסיה |
| `data/alerts_analysis/db_sanity_am_kalavi.yaml` | רשומת זהב של שני מסכי ההתרעות |
| `data/alerts_analysis/alerts_contract.yaml` | חוזה parity: כותרת + SQL |
| `data/credit_consumption/db_sanity_purim2026.yaml` | רשומת זהב פורים 2026 |
| `data/public_inquiries/db_sanity.yaml` | רשומת זהב להסברה, בלי סוויטה עדיין |
| `data/raw/*.xlsx` | ייצוא גולמי של טבלאות הצי |

### 3.5 מחסן — `db/`

`db/connection.py` בונה מחרוזת `mssql+pyodbc` עם `Trusted_Connection`. הוא לא מכיל SQL עסקי.  
`db/clients/fleet.py` ו-`db/clients/alerts_analysis.py` הם קריאה בלבד, קובץ לכל דוח.  
`core/` לא מייבא את `db.clients`. ה-`conftest` בשורש והתוספים שב־`tests/plugins/` לא מייבאים עמוד של דוח ולא לקוח SQL, כדי שאיסוף בדיקות של דוח אחד לא יטען דוח אחר.

### 3.6 בדיקות ועוזרים

| נתיב | תפקיד |
|------|--------|
| `conftest.py` | רישום תוספי pytest |
| `tests/plugins/` | דפדפן, סשן, התחברות, אבחון כשלים, דוח ריצה |
| `tests/helpers/dashboard_fixture.py` | `bind_dashboard` — פותח את מחלקת העמוד על הטאב המשותף |
| `tests/helpers/db_parity_engine.py` | המנוע הגנרי של חוזה ה-YAML |
| `core/text.py` | מודול נרמול הטקסט המשותף: הסרת תווי BiDi, קיפול מירכאות, רווחים, מספרים ותאריכים. סקריפטי דפדפן מקבלים את תווי ה־BiDi דרך `render_bidi_patterns` |
| `tests/helpers/sanity_yaml/loader.py` | `load_yaml` ו־`load_dashboard` — טעינת כל קובצי ה־YAML |
| `tests/helpers/sanity_yaml/compare.py` | `assert_matches` — מנוע ההשוואה המשותף לרשומות זהב. כל דשבורד מעביר `ComparisonRules` ו־`RowRules` משלו |
| `tests/ui/<דוח>/` | עשן, פילטרים, אינווריאנטים |
| `tests/sanity/<דוח>/` | רשומת זהב |
| `tests/e2e/<דוח>/` | רגרסיה מול המחסן |
| `tests/unit/` | פונקציות טהורות בלי דפדפן |
| `reports/test_run_report.py` | CSV בעברית: שם, סטטוס, משך, פעולה, שאילתה, פלט |

### 3.7 כללי גבול שכדאי לזכור

- מילה של דוח אחד בתוך `core/` נפסלת. הדוח הבא לא יוכל להשתמש בשכבה.
- טסט מפעיל את הדפדפן דרך אובייקט העמוד.
- שינוי בשכבה 0 או 2 נמדד מול עשן הצי.
- שאילתה עסקית נשארת ב-`db/clients/` ונשארת `SELECT`.
- רפקטורינג אינו משנה את מה שטסט מאמת. כל שינוי בתוצאות pass/fail/skip חייב להיות מפורט ומוסבר.
- קריאה שנכשלה היא כשל של הטסט, ולא ערך ריק או skip.
- `core/` אינו מכיל ידע ייחודי לדשבורד מסוים.
- לוגיקה משותפת קיימת במקום אחד; אסור לייבא פונקציות `_private` בין מודולים.
- כל פיצ'ר נמסר בשלבים קטנים, שכל אחד מהם ניתן לאימות בנפרד.

### 3.8 Page reader errors, optional UI, and cleanup

**Failed reads.** A reader that supplies data to an assertion must fail explicitly when it cannot locate, retrieve, or parse that data. Raise `ReadError` from `core/errors.py`, chained with `from exc`. The message identifies the page object, reader, step, and target, followed by the original error type and message. Use `redact_read_error()` for diagnostic values. Callers propagate `ReadError` and `LoadTimeoutError`; both inherit from `AssertionError`, so a caller that handles an ordinary assertion must re-raise these two errors first. A failed read must not become an empty value, an omitted assertion, or a skipped test.

**Retries.** Catch specific exceptions, such as `playwright.sync_api.TimeoutError` for waits and `playwright.sync_api.Error` for browser reads. For a repeatable read, use the existing retry method:

```python
text = self.retry_with_backoff(
    lambda step_ms: locator.inner_text(timeout=step_ms),
    description="ReportShell.read_title: read failed for report title",
    retry_on=(PlaywrightError,),
)
```

A successful value, including `0`, `False`, empty text, or an empty collection, is returned immediately. Exhausted retries raise `LoadTimeoutError` with the original cause. Inner `ReadError` and `LoadTimeoutError` propagate without another retry cycle. A closed page or browser fails immediately. Parsing errors (`ValueError`, `TypeError`, `KeyError`) fail immediately with context, and unexpected programming errors propagate. Shared components receive the owning page through the optional `retry_page` argument and use `resolve_retry_page()` when used independently. Existing retry callers that omit `retry_on` retain their previous behavior.

**Optional UI.** Confirm absence with a successful presence check. Document beside the reader which element is optional, which condition is tolerated, and why. For example, a loading spinner may never appear if the report has already loaded; a spinner that appears and remains visible fails. If an optional element is present and its content is required, failing to read that content fails the test. A closed browser is never treated as optional absence.

**Cleanup.** Catch only expected browser errors for browser cleanup and expected file errors for file cleanup. If cleanup fails while another error is active, preserve the original error and attach the cleanup details with `add_note()`. If required cleanup fails after a successful operation, raise a contextual failure. `handle_cleanup_error()` in `core/errors.py` implements this behavior for cleanup performed inside an active exception handler. Supplementary diagnostics for an already failing test may be omitted if collecting them fails, provided the original test failure remains.

Report newly failing tests as findings. Keep assertions, reference data, and skip conditions intact, and run `tests/ui/fleet/` after changing shared or navigation code.

---

## שלב 4 — איך מריצים

התקנה, משתני סביבה והתחברות מפורטים ב-[`README.md`](../README.md). התמצית:

1. `MANUAL_LOGIN=true` בפעם הראשונה. נפתח דפדפן, מתחברים לפורטל, והסשן נשמר ב-`auth_state.json`.
2. אחר כך `MANUAL_LOGIN=false` משחזר את הסשן.
3. חיבור ה-SQL הוא זהות Windows דרך ODBC Driver 17.

| פקודה | מה רץ |
|-------|--------|
| `pytest -m sanity` | עשן וטריות, ורשומות זהב שמסומנות `sanity` |
| `pytest -m data` | בדיקות הצי מול המחסן |
| `pytest -m regression` | רגרסיית הצי: KPI, פילטרים, טבלאות, גרפים |
| `pytest -m db_parity` | חוזה ה-SQL הגנרי. כרגע מדולג |
| `pytest tests/ui/fleet/` | שער אחרי שינוי בשכבה המשותפת |
| `pytest --reportportal` | אותו ריצה, עם דיווח ל-ReportPortal אם המפתח הוגדר |

אחרי ריצה, תחת `result/` (לא ב-git): HTML, CSV בעברית, צילומי מסך, ו-trace כשהמעקב דולק.

---

## שלב 5 — הדשבורדים הקיימים

כל השורות נפתחות מאותו פורטל דרך `ReportShell`.  
עומק הבדיקה שונה: חלקם רק "הדוח עלה והנתונים טריים", וחלקם משווים כל ויזואל לרשומה או למחסן.

### 5.1 כיסוי מלא או חלקי

**שליטה בניוד** — מילת קטלוג `שליטה בניוד` (מ-`.env`).  
עמוד: `MainDashboardPage`.  
ארבעה KPI: סה"כ רכבים שנקלטו, סה"כ רכבים בשימוש, רכבים שזוכו, רכבים שווסתו.  
ארבעה גרפים: מקור משיכה, יחידות, קטגוריות, סיבות זיכוי. טאבים וטבלת רכבים.  
בדיקות: עשן ו-SLA טעינה, UX של סלייסרים, רגרסיה מול SQL (`tests/e2e/fleet/`), רשומת זהב (`data/fleet/db_sanity_all.yaml`).  
המחסן: `[DIM].[Vehicle]`, `[FACT].[SigningReturnVehicle]`, `[FACT].[VehicleFlow]` דרך `db/clients/fleet.py`.  
פירוט המידות: [`COVERAGE_CATALOG.md`](COVERAGE_CATALOG.md).

**ניתוח התרעות** — מילת קטלוג `ניתוח התרעות`. מוצר אחד, שני מסכים.

| מסך | מחלקה | מה נבדק מול הרשומה |
|-----|--------|---------------------|
| תמונת מצב, נחיתה | `StatusPicturePage` | אזורי התרעה, אוכלוסייה, סוגי התרעות, עשרת היישובים. בחירת מבצע "עם כלביא" |
| ניתוח אוכלוסייה, עמוד 2 | `AlertsPopulationPage` | כרטיסי אוכלוסייה, יישובים, היררכיה, גרפי תאריך ושעה |

בנוסף: עשן טריות, אינווריאנטים על עמוד 2, וחוזה parity ב-`data/alerts_analysis/alerts_contract.yaml` (ההרצה מדולגת).  
לקוח SQL: `db/clients/alerts_analysis.py`, בסיס `DB_ALERTS_NAME`.

**צריכת אשראי** — מילת קטלוג `צריכת אשראי`.  
עמוד: `CreditConsumptionPage`. סוגר חלון "דף מידע" אם הוא מופיע.  
שני מסכים ברשומה `data/credit_consumption/db_sanity_purim2026.yaml`: סיכום (KPI, מגמות לפי מתג, התרעות יומיות) וייצוא נתונים.  
יש גם עשן טריות. אין עדיין לקוח SQL ייעודי במחסן.

### 5.2 עשן טריות בלבד

הטסט בכל אחד מהם: `test_dashboard_updated_within_24_hours` קורא ל-`verify_freshness()`.  
אובייקט העמוד מחזיק מילת קטלוג ולוקייטור מוכנות, בלי סלייסרים ובלי רשומת זהב מחוברת.

| מוצר בקטלוג | מחלקה | הערה |
|-------------|--------|------|
| תמונת מצב הפסקות חשמל | `PowerOutagesPage` | מוכנות לפי "לקוחות חיוניים מופסקים" |
| מרס"ל | `MarsalPage` | |
| הערכת מצב רשויות | `AuthoritiesStatusPage` | |
| תמ"צ חוסן | `HosenStatusPage` | |
| כשירויות חילוץ במרחב האזרחי | `RescueCapabilitiesPage` | |
| ניתוח פניות הסברה | `PublicInquiriesPage` | רשומת הזהב של ההסברה כבר ב-`data/public_inquiries/db_sanity.yaml`, בלי טסטים |
| תמ"צ אירועים המוניים | `MassEventsPage` | אחרי הקטלוג: מסך כניסה משני (ArcGIS) |
| תמ"צ שליטה - סטטוס הנחיות מצילות חיים | `LifeSavingGuidelinesPage` | אותו מסך כניסה משני |
| מערכת המא"יה | `MayaSystemPage` | אותו מסך כניסה משני |
| תמ"צ מחסים ציבוריים | `PublicSheltersPage` | אותו מסך כניסה משני |

מסך הכניסה המשותף יושב ב-`pages/secondary_auth.py`. `ReportShell` רק קורא ל-hook. מימוש הלחיצות נשאר מחוץ ל-`core/`.

**הערכת מצב רשויות** — `pages/authorities_status/page.py` מכיל את ה-facade‏ `AuthoritiesStatusPage`, שמאחד שבע מחלקות מסך: `AuthoritiesStatusScreen1` עד `AuthoritiesStatusScreen7` בקבצים `pages/authorities_status/screen1.py` עד `pages/authorities_status/screen7.py`. כל אחת מהן יורשת מ-`AuthoritiesStatusCommon` ב-`pages/authorities_status/common.py`, שבו נמצאים הניווט, הפילטרים והקריאה המשותפים. סקריפטי JavaScript ארוכים שמורים ב-`pages/authorities_status/js/`. הטסטים ממשיכים לייבא את `AuthoritiesStatusPage` מ-`pages.authorities_status.page`.

### 5.3 עומק במבט אחד

| עומק | דשבורדים |
|------|----------|
| פורטל + מחסן חי + רשומת זהב + עשן | שליטה בניוד |
| שני מסכים + רשומת זהב + אינווריאנטים + חוזה SQL מדולג | ניתוח התרעות |
| שני מסכים + רשומת זהב + עשן | צריכת אשראי |
| הדוח נפתח והכיתוב טרי | שאר עשרת המוצרים |
| קובץ מספרים בלי סוויטה | הסברה (`data/public_inquiries/`) |

---

## שלב 6 — לאן הולכים כשמוסיפים כיסוי

הסדר שהפרויקט כבר מיישם, מהדק אל העמוק:

1. **חיבור לשכבה 0.** מחלקה ב-`pages/<דוח>/` שיורשת `ReportShell`, עם מילת קטלוג ולוקייטור מוכנות. סוויטת עשן שקוראת ל-`verify_freshness()`.
2. **קריאה מהמסך.** מתודות על העמוד. סלייסר דרך `Slicer`. כרטיס דרך `KPI`. גרף דרך `Chart` או `VisualTable`. הכותרות נשארות בעמוד.
3. **רשומת זהב.** YAML תחת `data/<דוח>/` עם התרחיש (תאריכים, פילטרים, מספרים). טסט תחת `tests/sanity/` שמפעיל את התרחיש ומשווה.
4. **מחסן חי.** קובץ ב-`db/clients/<דוח>.py`, או חוזה `metrics` עם `name` + `sql_query` אם הוויזואלים מתאימים למנוע ה-parity.
5. **קטלוג.** כשמידה או סלייסר משתנים, מעדכנים את עמוד הדוח, את ה-SQL ואת מסמך הכיסוי של אותו דוח.

דוח חדש לא מעתיק את מסלול ההתחברות. הוא מממש את שתי הנקודות שהמעטפת משאירה לו: מה לחפש בקטלוג, ומה אומר שהדוח עלה.
