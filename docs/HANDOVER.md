# מסמך חפיפה — Validation Core

מסמך כניסה מקצועי לצוות Validation / QA.  
חלק א׳ מסביר את מושגי האוטומציה שחייבים להבין לפני שנוגעים בקוד.  
חלק ב׳ מפרט איך הפרויקט הזה בנוי, איך מריצים, ואיך מוסיפים כיסוי.

| מסמך משלים | תפקיד |
|------------|--------|
| [`README.md`](../README.md) | התקנה מהירה, הרצה, ארטיפקטים |
| [`PROJECT_GUIDE.md`](PROJECT_GUIDE.md) | מדריך קצר יותר לפי סדר קריאה |
| [`COVERAGE_CATALOG.md`](COVERAGE_CATALOG.md) | מיפוי KPI ↔ DB ↔ טסטים לדשבורד הצי |
| [`.specify/memory/constitution.md`](../.specify/memory/constitution.md) | עקרונות שכבות ואי-דליפת דומיין |

**אם המסמך מרגיש מופשט — התחילו בסעיף הבא.** הוא עוקב אחרי בדיקת סינון אחת, מהשורה בטסט עד הלחיצה על המסך.

---

# קרא קודם — איך סינון אחד קורה בקוד

הדוגמה היא בדיקה אמיתית בדשבורד הצי:

`tests/ui/fleet/test_dashboard_filters.py` → `test_basic_district_and_category_filtering`

מה היא עושה במילים: קוראת כמה רכבים יש, בוחרת מחוז דן ואז משאית, ובודקת שהמספר ירד.

ארבעה קבצים משתתפים. כל אחד עושה דבר אחד:

| מי | קובץ | מה הוא עושה | מה הוא לא עושה |
|----|------|-------------|----------------|
| הטסט | `tests/ui/fleet/test_dashboard_filters.py` | קורא למתודה ומשווה מספר | לא מחפש אלמנטים |
| הערכים | `data/fleet/filters.json` | שומר את הטקסט שצריך לבחור (`מחוז דן`) | לא לוחץ |
| העמוד | `pages/fleet/page.py` | שומר איך קוראים לסלייסר במסך (`Unit`) | לא יודע את אלגוריתם הלחיצה |
| הסלייסר | `core/components/slicer.py` | מוצא את האלמנט לפי התפקיד ולוחץ | לא יודע שזה "מחוז" |

```text
טסט
  select_district("מחוז דן")
      עמוד  — מחזיק את ההגדרה: id=district, role_name=Unit, kind=dropdown
          Slicer.select
              מוצא combobox בשם Unit
              לוחץ
              מוצא option בשם "מחוז דן"
              לוחץ
              מחכה שה-KPI יתעדכן
  get_kpi_value("total")
      עמוד מוצא כפתור שהשם שלו "סה\"כ רכבים שנקלטו" וקורא את המספר
  assert המספר קטן יותר
```

---

## שלב 0 — הערך שרוצים לבחור נשמר ב-JSON

הטסט לא כותב `"מחוז דן"` בתוכו. הוא שולף מפתח.

`data/fleet/filters.json`:

```json
"districts": {
  "dan": "מחוז דן"
}
```

`tests/ui/fleet/conftest.py` טוען את הקובץ ל-fixture בשם `filter_data`.  
בטסט כותבים `filter_data["districts"]["dan"]` ומקבלים את המחרוזת `מחוז דן`.

למה ככה: אם השם במסך משתנה, מעדכנים את ה-JSON, לא כל טסט.

---

## שלב 1 — הטסט רק קורא למתודות

```python
@pytest.mark.sanity
def test_basic_district_and_category_filtering(dashboard, filter_data):
    initial_total = dashboard.get_kpi_value("total")

    dashboard.select_district(filter_data["districts"]["dan"])
    dashboard.select_category(filter_data["categories"]["truck"])

    filtered_total = dashboard.get_kpi_value("total")
    assert filtered_total < initial_total
```

`@pytest.mark.sanity` היא תגית. `pytest -m sanity` מריץ רק פונקציות עם התגית הזו.

`dashboard` מגיע מ-fixture. לפני שהפונקציה רצה, pytest כבר פתח את הדפדפן ובנה `MainDashboardPage`.  
הטסט לא יודע איך.

---

## שלב 2 — שומרים את הלוקייטור כהגדרה, לא כ-CSS

על העמוד, ב-`MainDashboardPage`, נשמרת רשימה. כל שורה היא סלייסר אחד:

```python
_SLICER_DEFINITIONS = (
    SlicerDefinition(
        id="district",          # השם הפנימי. הטסט והמתודה משתמשים בו
        role_name="Unit",       # השם ש-Power BI נותן לבקר (accessibility name)
        kind="dropdown",        # איך מפעילים: רשימה נפתחת
        cascade_rank=0,         # 0 = לבחור לפני sub_unit
    ),
    SlicerDefinition(
        id="category",
        role_name="VehicleCategory",
        kind="dropdown",
    ),
)
```

השדות האלה הם "התגיות" של הלוקייטור:

| שדה | משמעות | בדוגמה |
|-----|--------|--------|
| `id` | מפתח בקוד שלנו | `district` |
| `role_name` | השם שמופיע לנגישות על הבקר במסך | `Unit` |
| `kind` | צורת הבקר | `dropdown` / `checkbox` / `search` |
| `cascade_rank` | סדר בחירה כשיש תלות | מחוז לפני תת-יחידה |
| `host` | איפה הבקר יושב | ברירת מחדל `report` (בתוך ה-iframe) |

את `role_name` מוצאים פעם אחת בדפדפן: פותחים את הדוח, בודקים את שם ה-combobox (DevTools → Accessibility, או Playwright codegen).  
אחר כך **לא** מחפשים מחדש בכל טסט. השם יושב בהגדרה.

ב-`__init__` של העמוד מרכיבים את המפעיל הגנרי ומוסרים לו את הרשימה:

```python
self.dashboard = page.frame_locator("main iframe")   # כל הדוח חי בתוך iframe
self._slicer = Slicer(
    page=page,
    frame=self.dashboard,
    definitions=self._SLICER_DEFINITIONS,
    settle=self._slicer_settle,    # אחרי לחיצה: חכה שהמספרים יתיישבו
    timeout_ms=self.timeout,
)
```

המתודה שהטסט קורא לה היא שורה אחת. היא לא מחפשת כלום:

```python
def select_district(self, district_name: str) -> None:
    self._slicer.select("district", district_name)
```

---

## שלב 3 — מי מוצא את האלמנט: `Slicer` ב-`core/components/slicer.py`

העמוד אמר "district" + "מחוז דן".  
`Slicer.select` מתרגם את זה ללחיצות.

קודם הוא מוצא את תיבת הבחירה לפי **תפקיד + שם**, לא לפי class של Power BI:

```python
def control(self, slicer_id: str) -> Locator:
    definition = self._definition(slicer_id)          # district → role_name "Unit"
    return self._frame.get_by_role(
        "combobox",
        name=definition.role_name,                    # name="Unit"
        exact=True,
    )
```

`get_by_role("combobox", name="Unit")` הוא הלוקייטור.  
הוא אומר: בתוך ה-iframe, מצא תיבת בחירה שהשם הנגיש שלה הוא `Unit`.

אחר כך הבחירה עצמה:

```python
def select(self, slicer_id: str, value: str) -> None:
    dropdown = self.control(slicer_id)                # ה-combobox של Unit
    self.close_open()                                 # סוגר רשימות שנשארו פתוחות
    self._call_settle("before_select")                # העמוד שומר את המספר שלפני
    dropdown.click(force=True)                        # פותח את הרשימה

    option = self.option_by_role(value, definition.role_name)
    # option = listbox בשם "Unit" → option בשם "מחוז דן"
    expect(option).to_be_visible(timeout=self._timeout)  # מחכה שהשורה תופיע
    option.click(force=True)                          # בוחר

    self._call_settle("after_select")                 # מחכה שה-KPI יזוז
```

ואיך נבנית שורת האפשרות:

```python
def option_by_role(self, option_name: str, role_name: str) -> Locator:
    return self._frame.get_by_role(
        "listbox", name=role_name, exact=True        # הרשימה של Unit
    ).get_by_role(
        "option", name=option_name, exact=True       # השורה "מחוז דן"
    )
```

שלושה תגיות Playwright שחוזרות כאן:

| קריאה | תפקיד (`role`) | שם (`name`) | מה זה על המסך |
|--------|----------------|-------------|----------------|
| תיבת הסינון | `combobox` | `Unit` | הסלייסר הסגור |
| הרשימה שנפתחת | `listbox` | `Unit` | אותו בקר, פתוח |
| שורה ברשימה | `option` | `מחוז דן` | הערך שנבחר |

`Slicer` לא מכיל את המילים "מחוז" או "רכבים". הוא מקבל אותן מבחוץ.

---

## שלב 4 — אחרי הלחיצה מחכים שהמסך יתעדכן

Power BI לא מעדכן את המספר באותה מילישנייה.  
`settle` הוא hook של **העמוד** (הצי יודע אילו כרטיסים שלו). `Slicer` רק קורא לו.

```python
def _slicer_settle(self, kind: str = "after_select", ...):
    if kind == "before_select":
        self._slicer_prev_total = self.get_kpi_value("total", record=False)
        return False
    if kind == "after_select":
        self.wait_for_kpi_update("total", previous_total, required=False, ...)
        return ...
```

בלי ההמתנה הזו הטסט היה קורא את המספר הישן ונכשל באקראי.

---

## שלב 5 — מי קורא את המספר

גם כאן הלוקייטור שמור על העמוד, לא בטסט.

הכותרת העברית שמורה במילון:

```python
_KPI_TITLES = {
    "total": 'סה"כ רכבים שנקלטו',
}
```

הכרטיס נמצא ככפתור שהשם שלו מכיל את הכותרת:

```python
def _kpi_card(self, title: str):
    return self.dashboard.get_by_role(
        "button",
        name=re.compile(re.escape(title)),   # name מכיל "סה\"כ רכבים שנקלטו"
    )

def get_kpi_value(self, metric_type: str) -> int:
    value = self._read_kpi_value(self._kpi_card(self._KPI_TITLES[metric_type]))
    return value
```

הטסט כותב `get_kpi_value("total")`.  
העמוד מתרגם `total` → הכותרת בעברית → לוקייטור `button`.  
המספר נקרא מהטקסט של הכפתור.

---

## שלב 6 — מי פותח את הדשבורד לפני כל זה

ה-fixture ב-`tests/ui/fleet/conftest.py`:

```python
@pytest.fixture
def dashboard(auth_page, browser_context):
    return open_report(MainDashboardPage, auth_page, browser_context)
```

`open_report` (`tests/helpers/dashboard_fixture.py`) בונה את העמוד וקורא ל-`navigate`.  
`ReportShell.navigate` מתחבר לפורטל, מחפש את המוצר בקטלוג, נכנס ל-iframe, ומחכה ל-`_report_ready_locator`.  
בצי, "הדוח מוכן" = כרטיס `total` גלוי.

הטסט מתחיל רק אחרי שהכרטיס הזה על המסך.

---

## איך מוסיפים סינון חדש — אותו מסלול, חמישה צעדים

נניח שבמסך הופיע סלייסר חדש "סטטוס", והשם הנגיש שלו ב-Power BI הוא `VehicleStatus`. רוצים לבחור `פעיל`.

**1. שומרים את התגיות על העמוד** (`pages/.../page.py`):

```python
SlicerDefinition(
    id="status",
    role_name="VehicleStatus",   # מה שרואים ב-Accessibility, לא הטקסט העברי של הערך
    kind="dropdown",
)
```

**2. מתודה דקה על אותו עמוד:**

```python
def select_status(self, status_name: str) -> None:
    self._slicer.select("status", status_name)
```

**3. הערך לבחירה ב-JSON או ב-YAML, לא בטסט:**

```json
"statuses": { "active": "פעיל" }
```

**4. הטסט:**

```python
@pytest.mark.sanity
def test_status_filter_narrows_total(dashboard, filter_data):
    before = dashboard.get_kpi_value("total")
    dashboard.select_status(filter_data["statuses"]["active"])
    after = dashboard.get_kpi_value("total")
    assert after <= before
```

**5. מריצים רק את זה:**

```powershell
pytest tests/ui/fleet/test_dashboard_filters.py::test_status_filter_narrows_total -m sanity
```

לא נוגעים ב-`core/components/slicer.py` כל עוד הבקר הוא dropdown / checkbox / search רגיל.  
הקוד הגנרי כבר יודע ללחוץ. חסרים לו רק `id`, `role_name` והערך.

אם ה-`role_name` שגוי, הכשל נראה כמו timeout על `get_by_role("combobox", name="...")` — מתקנים את השם בהגדרה, לא בטסט.

---

## אותו רעיון במסך רשויות (בלי JSON נפרד)

ב-`pages/authorities_status/common.py` התגיות יושבות כזוגות `(id, תווית עברית)`:

```python
FILTER_ROLES = (
    ("date", "בחירת תאריך"),
    ("district", "בחירת מחוז"),
    ("sub_district", "בחירת נפה"),
)
```

הטסט ב-`tests/sanity/authorities_status/test_screen1_sanity.py` לא מחפש אלמנטים. הוא קורא:

```python
page.select_screen_1_filter("date", str(report_date))
page.wait_for_screen_1_idle()
```

הערכים הצפויים (המספרים) יושבים ב-`data/authorities_status/db_sanity.yaml`, לא בטסט.  
הטסט טוען את הבלוק, מפעיל את הפילטרים שכתובים שם, קורא את המסך, ומשווה מפתח מול מפתח.

### מבנה הקוד של מסך הרשויות

`pages/authorities_status/page.py` הוא facade: המחלקה `AuthoritiesStatusPage` מאחדת את שבעת המסכים ושומרת על הממשק הקיים שממנו הטסטים מייבאים אותה.

| קובץ | מחלקה | אחריות |
|------|-------|--------|
| `pages/authorities_status/common.py` | `AuthoritiesStatusCommon` | אתחול, ניווט, פילטרים, קריאה משותפת ותצוגת טבלה |
| `pages/authorities_status/screen1.py` | `AuthoritiesStatusScreen1` | מסך 1 |
| `pages/authorities_status/screen2.py` | `AuthoritiesStatusScreen2` | מסך 2 |
| `pages/authorities_status/screen3.py` | `AuthoritiesStatusScreen3` | מסך 3 |
| `pages/authorities_status/screen4.py` | `AuthoritiesStatusScreen4` | מסך 4 |
| `pages/authorities_status/screen5.py` | `AuthoritiesStatusScreen5` | מסך 5 |
| `pages/authorities_status/screen6.py` | `AuthoritiesStatusScreen6` | מסך 6 |
| `pages/authorities_status/screen7.py` | `AuthoritiesStatusScreen7` | מסך 7 |

כל מחלקת מסך יורשת מ-`AuthoritiesStatusCommon`, שיורשת מ-`ReportShell`. כל המסכים חולקים מופע אחד ואת אותו דף דפדפן. סקריפטי JavaScript ארוכים נמצאים ב-`pages/authorities_status/js/common/` וב-`pages/authorities_status/js/screen1/` עד `screen7/`, ונטענים באמצעות `load_script`. שינוי ייעודי למסך נעשה בקובץ של אותו מסך.

---

# חלק א׳ — מושגי אוטומציה

## 1. מהי אוטומציה של בדיקות

אוטומציה של בדיקות היא קוד שמבצע תרחיש משתמש (או שאילתה) ומוודא תוצאה צפויה בלי לחיצה ידנית.  
בפרויקט הזה האוטומציה **לא בודקת את קוד הדוח ב-Power BI**. היא מתנהגת כמו משתמש:

1. נכנסת לפורטל
2. פותחת דשבורד מהקטלוג
3. ממתינה שהמסך מוכן
4. קוראת מספר / תווית / שורה מטבלה
5. משווה לערך צפוי (YAML, SQL, או יחס פנימי במסך)

אם יש פער — הבדיקה נכשלת, נשמרים צילום מסך / trace / CSV, והצוות מקבל ראיה.

### 1.1 למה אוטומציה ולא רק בדיקה ידנית

| ידני | אוטומטי |
|------|---------|
| איטי, תלוי אדם | חוזר באותה צורה בכל הרצה |
| קשה לכסות מטריצת פילטרים | מטריצה יכולה לרוץ בלילה |
| קשה להוכיח "עבר" אחרי שינוי BI | CSV + HTML + ReportPortal כראיה |
| מתאים לחקירה חד-פעמית | מתאים לרגרסיה ול-sanity חוזר |

אוטומציה **לא מחליפה** שיקול דעת עסקי. היא תופסת נסיגות במספרים, בכותרות, בטעינה ובסינון.

### 1.2 פירמידת בדיקות (כפי שמשתמשים בה כאן)

```text
        /\
       /  \      E2E / רגרסיה UI↔DB   — איטי, יקר, ערך עסקי גבוה
      /----\
     /      \    Sanity / Golden      — UI מול YAML קפוא
    /--------\
   /          \  Unit                  — פונקציות טהורות בלי דפדפן
  /------------\
```

| סוג | מה בודק | דוגמה בפרויקט |
|-----|---------|----------------|
| Unit | לוגיקה טהורה (נרמול מספר, פרסור שורות) | `tests/unit/` |
| UI Smoke / Sanity | הדשבורד נפתח, טרי, או תואם רשומת זהב | `tests/ui/`, `tests/sanity/` |
| E2E / Data | UI מול מחסן SQL חי | `tests/e2e/` |
| Invariants | המסך עקבי עם עצמו | למשל סכום יום+לילה |

---

## 2. pytest — מנוע הבדיקות

[pytest](https://docs.pytest.org/) אוסף קבצי `test_*.py`, מריץ פונקציות `test_*`, ומדווח pass / fail / skip.

### 2.1 מבנה בדיקה בסיסי

```python
import pytest

@pytest.mark.sanity
def test_example(dashboard):
    actual = dashboard.read_kpi("סה\"כ רכבים בשימוש")
    assert actual == 358, f"ui={actual} expected=358"
```

- שם הקובץ והפונקציה מתחילים ב-`test_` — אחרת pytest לא יאסוף אותם.
- `assert` הוא מנגנון הכשל. ההודעה אחרי הפסיק מופיעה בדוח כשיש פער.
- הפרמטר `dashboard` הוא **fixture** — pytest מזריק אותו אוטומטית.

### 2.2 Fixtures — הכנה משותפת

Fixture היא פונקציה שמכינה משאב לבדיקה (דפדפן, עמוד, חיבור DB) ומנקה אחריו.

| מושג | משמעות |
|------|--------|
| `scope="session"` | נוצר פעם אחת לכל הריצה (למשל דפדפן) |
| `scope="function"` | נוצר מחדש לכל טסט (ברירת מחדל) |
| `yield` | קוד לפני = setup; אחרי = teardown |
| `conftest.py` | קובץ שבו fixtures נראים לכל התיקייה ומתחתיה |

בפרויקט:

- שורש `conftest.py` — רושם את התוספים שב־`tests/plugins/`: דפדפן, סשן, auth, אבחון כשלים, דוחות ריצה ו־ReportPortal
- `tests/<suite>/<dashboard>/conftest.py` — קושר Page Object ספציפי דרך `bind_dashboard`

### 2.3 Markers — תגיות סינון

Marker מסמן משפחת בדיקות. מריצים לפי תגית:

```powershell
pytest -m sanity
pytest -m regression
pytest -m "sanity and not db_parity"
```

הגדרה ב-`pytest.ini`:

| Marker | שימוש |
|--------|--------|
| `sanity` | עשן, טריות, רשומות זהב |
| `data` | אימות מול DB |
| `regression` | רגרסיה מלאה (KPI, פילטרים, גרפים, טבלאות) |
| `db_parity` | חוזה YAML עם SQL גנרי |

`--strict-markers` אומר שתגית לא רשומה ב-`pytest.ini` תיכשל באיסוף.

### 2.4 Skip / XFail

| כלי | מתי |
|-----|-----|
| `pytest.skip("סיבה")` | התנאי לסביבה לא מתקיים (למשל ויזואל לא מוצג) |
| `@pytest.mark.skip` | הבדיקה כבויה במכוון |
| `xfail` | ידוע שנכשל; לא שובר את הריצה |

בפרויקט: אם אף עוגן מסך לא נראה — הבדיקה עושה `skip` במקום fail כוזב.

### 2.5 Parametrize

הרצה של אותה בדיקה על כמה קלטים:

```python
@pytest.mark.parametrize("district", ["צפון", "דרום"])
def test_filter(dashboard, district):
    dashboard.select_filter("district", district)
    ...
```

בצי משתמשים גם במטריצת JSON (`filter_matrix.json`) במקום לכתוב את כל הצירופים בקוד.

---

## 3. Playwright — שליטה בדפדפן

[Playwright](https://playwright.dev/python/) מפעיל Chromium (או דפדפן אחר), לוחץ, מקליד, קורא DOM, מצלם מסך ושומר trace.

### 3.1 מושגי ליבה

| מושג | משמעות |
|------|--------|
| Browser | תהליך הדפדפן |
| BrowserContext | פרופיל מבודד (cookies, storage) — כמו חלון פרטי |
| Page | לשונית |
| Locator | שאילתה לאובייקט במסך (כפתור, טקסט, תא) |
| Expect | המתנה חכמה עד שתנאי מתקיים |
| Frame / iframe | מסמך בתוך מסמך — Power BI רץ בתוך iframe בפורטל |
| storage state | קובץ JSON של cookies/localStorage (`auth_state.json`) |

### 3.2 Locators — איך מוצאים אלמנט

סדר עדיפות מומלץ:

1. תפקיד + שם (`get_by_role("button", name="...")`) — יציב ונגיש
2. טקסט גלוי למשתמש (`get_by_text`)
3. תווית / placeholder
4. CSS / XPath — רק כשאין ברירה (Power BI לעיתים דורש)

**אסור** לפזר לוקייטורים בתוך גוף הטסט. הם שייכים ל-Page Object.

### 3.3 Waits — למה בדיקות "נופלות באקראי"

Power BI טוען ויזואלים באיחור. לחיצה מיד אחרי ניווט תיכשל.

| גישה רעה | גישה נכונה |
|----------|------------|
| `time.sleep(5)` קבוע | `expect(locator).to_be_visible(timeout=...)` |
| הנחה שהמסך מוכן אחרי URL | לוקייטור מוכנות של הדוח (`_report_ready_locator`) |
| לחיצה בלי המתנה לסלייסר | `Slicer` עם retry + settle hook |

בפרויקט: `DEFAULT_TIMEOUT`, `TIMEOUT_STEPS_MS` ו-SLA טעינה מוגדרים ב-`.env`.

### 3.4 Auth ו-SSO

התחברות ארגונית (Microsoft SSO / MFA) לא אוטומטית מלאה בדרך כלל.

דפוס מקובל (ומיושם כאן):

1. הרצה ראשונה עם `MANUAL_LOGIN=true` — אדם מתחבר בדפדפן שנפתח
2. Playwright שומר `auth_state.json`
3. הרצות הבאות עם `MANUAL_LOGIN=false` משחזרות את הסשן

חשוב: חלונות SSO חייבים להישאר popups. בפרויקט יש מדיניות "טאב יחיד" לפורטל, **אבל** לא ל-Microsoft login (`browser_session.py`).

### 3.5 Artifacts לדיבוג

| ארטיפקט | מתי שימושי |
|---------|------------|
| Screenshot | מה היה על המסך ברגע הכשל |
| Trace (zip) | ניגון מחדש של הפעולות ב-Playwright Trace Viewer |
| Video | סרטון מלא של הריצה (יקר; אופציונלי) |
| HTML report | סיכום pass/fail לכל הטסטים |
| CSV | דוח עסקי בעברית לצוות BI/Validation |

---

## 4. Page Object Model (POM)

### 4.1 הרעיון

הטסט מתאר **מה** לבדוק.  
אובייקט העמוד מתאר **איך** לעשות את זה במסך.

```text
טסט:          page.select_filter("date", "01/01/2026")
              actual = page.read_screen_1_metrics()
              assert actual["kpi"] == expected

Page Object:  מוצא את הסלייסר, לוחץ, ממתין, קורא KPI לפי כותרת
```

יתרונות:

- שינוי ב-UI של Power BI → מתקנים מקום אחד
- טסטים נשארים קריאים לעסק
- אפשר לשתף קוראים גנריים (Slicer, KPI) בין דוחות

### 4.2 מה אסור ב-POM

- לוקייטור גולמי בתוך קובץ טסט
- העתקת לוגיקת התחברות לכל דוח מחדש
- ערבוב SQL עסקי בתוך מחלקת העמוד (שייך ל-`db/clients/`)

### 4.3 Composition מול Inheritance

| דפוס | בפרויקט |
|------|---------|
| Inheritance | `BasePage` → `ReportShell` → `AuthoritiesStatusCommon` → `AuthoritiesStatusScreen1`…`AuthoritiesStatusScreen7` → `AuthoritiesStatusPage` |
| Composition | העמוד **מרכיב** `Slicer` / `KPI` / `VisualTable` — לא יורש מהם |

`Slicer` הוא משתף פעולה, לא מחלקת בסיס.

---

## 5. סוגי "אמת" בבדיקות נתונים

בדיקת UI לנתונים צריכה מקור צפוי. יש שלושה:

### 5.1 רשומת זהב (Golden Record)

קובץ YAML עם מספרים שצולמו לתרחיש קפוא (תאריך, מבצע, פילטרים).

```yaml
summary:
  total_vehicles_in_use: 358
units_breakdown:
  מחוז צפון: 71
```

| יתרון | חיסרון |
|-------|--------|
| מהיר, יציב, לא תלוי DB בזמן ריצה | מתנתק מהמחסן החי; צריך לעדכן אחרי שינוי נתונים מכוון |

כשהמחסן השתנה בכוונה — מעדכנים את ה-YAML. כשה-UI שגוי — הטסט נכשל.

### 5.2 Parity / מחסן חי

אותו ויזואל מול `SELECT` בזמן הריצה.  
מקור האמת הוא SQL Server.

| יתרון | חיסרון |
|-------|--------|
| תמיד עדכני | דורש ODBC, הרשאות, וסביבת נתונים יציבה יחסית |

### 5.3 אינווריאנטים על המסך

בדיקות בלי YAML ובלי SQL: למשל "יום + לילה = הסכום בלי המתג", או "ניקוי פילטרים מחזיר את התמונה".

---

## 6. Flakiness — בדיקות לא יציבות

בדיקה flaky עוברת ונכשלת לסירוגין בלי שינוי קוד.

גורמים נפוצים ב-Power BI:

- iframe עדיין לא מוכן
- ויזואל וירטואלי (גריד שמציג רק שורות גלויות)
- אנימציות / רענון אחרי סלייסר
- סשן auth שפג
- תחרות על אותו דפדפן / טאב

עקרונות הפחתה:

1. המתנות מבוססות מצב, לא sleep קבוע
2. לוקייטור מוכנות לכל דוח
3. retry רק על כשלי פורטל חולפים (כפי שעושה `open_report`)
4. לא לשתף מצב מסך מלוכלך בין טסטים בלי איפוס מודע
5. ארטיפקטים טובים (screenshot + trace) במקום ניחושים

---

## 7. דיווח ותצפית (Observability)

ריצה בלי ראיות קשה לחקירה. מינימום מקצועי:

| פלט | שימוש |
|-----|--------|
| Consol / pytest -v | דיבוג מקומי |
| HTML | סטטוס לכל טסט |
| CSV עסקי | מסירה ל-BI / Validation |
| ReportPortal | היסטוריית launches, פילטרים, צרופות |

Launch ב-ReportPortal = ריצה אחת.  
Attributes (למשל `dashboard:authorities_status`, `type:sanity`) מאפשרים סינון.

---

## 8. Spec-Driven Development (בקצרה)

הפרויקט משתמש ב-Spec Kit: לפני מימוש גדול כותבים מפרט (`spec.md`), תוכנית (`plan.md`) ומשימות (`tasks.md`) תחת `specs/<מספר>-<שם>/`.

| שלב | תוצר |
|-----|------|
| Specify | מה צריך לעבוד (Acceptance Criteria) |
| Plan | איך טכנית, מול החוקה |
| Tasks | רשימת עבודה מסודרת |
| Implement | מימוש לפי המשימות |

החוקה (Constitution) מגדירה מה אסור לשבור: שכבות, אי-דליפת דומיין, שער עשן הצי.

---

# חלק ב׳ — הפרויקט Validation Core

## 9. מטרת המוצר

**Validation Core** היא מסגרת pytest + Playwright לאימות דוחות Power BI בפורטל הארגוני מול:

- רשומות זהב ב-YAML
- מחסן SQL Server (בעיקר דשבורד הצי)
- אינווריאנטים פנימיים במסך

קהל יעד: Validation / QA, BI, Data.

המוצר הנבדק הוא **הדוח כפי שהמשתמש רואה אותו**, לא שכבת ה-DAX עצמה ולא קוד הפורטל.

---

## 10. ארכיטקטורת שכבות

החלוקה קיימת כדי שאפשר יהיה להוסיף דוח חדש בלי להעתיק התחברות/iframe/סלייסר, ובלי לשתול מילים של דוח אחד בקוד המשותף.

```text
בדיקה (tests/)
    ↓ קוראת למתודות בלבד
Page Object (pages/<דוח>/)
    ↓ יורש / מרכיב
ReportShell (core/portal/)          ← שכבה 0: פורטל, SSO, קטלוג, iframe, טריות
Slicer / KPI / Chart / VisualTable  ← שכבה 2: קוראים גנריים
    ↓
data/<דוח>/                         ← שכבה 3: YAML / JSON חוזים
db/clients/<דוח>.py                 ← מחסן, SELECT בלבד
```

### 10.1 טבלת שכבות

| שכבה | מיקום | מותר | אסור |
|------|--------|------|------|
| 0 | `core/portal/page.py` (`ReportShell`) | Login/SSO, קטלוג, iframe, timeout ויזואל, טריות | שמות KPI של דוח, SQL עסקי |
| בסיס | `core/base_page.py` | timeout, retry | לוגיקת דוח |
| דומיין | `pages/<report>/` | כותרות עבריות, טאבים, drill-down, settle | הגדרת עמוד בתוך `tests/` |
| 2 | `core/components/` | Slicer, KPI, Gauge, Chart, VisualTable, VirtualGrid | תוויות ספציפיות לדוח |
| 3 | `data/<report>/` | רשומות זהב, מטריצות פילטרים, חוזי parity | קריאה מתוך `core/` |
| Warehouse | `db/connection.py` + `db/clients/` | חיבור גנרי; SQL לקריאה בלבד לפי דוח | כתיבה ל-DB; ייבוא מ-`core/` |
| Helpers | `tests/helpers/` | `bind_dashboard`, מנוע parity | לוגיקת צי ספציפית |
| Auth משני | `pages/secondary_auth.py` | ArcGIS login משותף | העברה ל-`core/` |

### 10.2 עקרונות חוקה שחייבים לזכור

1. **Zero Domain Leakage** — מילה של דוח אחד בתוך `core/` נפסלת.
2. **Existing Tests Are the Contract** — אחרי שינוי ב-Layer 0/2, `tests/ui/fleet/` חייב 100% ירוק.
3. **Page Object Discipline** — הטסט לא מדבר עם לוקייטורים.
4. **Warehouse as Source of Truth** — ב-E2E האמת היא SQL, לא "נראה לי מהמסך".
5. **Observability** — ריצה בלי CSV/HTML/screenshot בכשל אינה שלמה.
6. **Refactoring Preserves Test Validation** — רפקטורינג אינו משנה את מה שטסט מאמת. כל שינוי בתוצאות pass/fail/skip חייב להיות מפורט ומוסבר.
7. **Failed Reads Fail Tests** — קריאה שנכשלה היא כשל של הטסט, ולא ערך ריק או skip.
8. **Core Contains No Dashboard-Specific Knowledge** — `core/` אינו מכיל ידע ייחודי לדשבורד מסוים.
9. **Single Source of Shared Logic and Public Interfaces** — לוגיקה משותפת קיימת במקום אחד; אסור לייבא פונקציות `_private` בין מודולים.
10. **Incremental, Independently Verifiable Delivery** — כל פיצ'ר נמסר בשלבים קטנים, שכל אחד מהם ניתן לאימות בנפרד.

פירוט מלא: [`.specify/memory/constitution.md`](../.specify/memory/constitution.md).

---

## 11. מפת תיקיות

```text
Validation-Core-main/
├── .env / .env.example          # הגדרות סביבה (לא קומיטים ל-.env)
├── auth_state.json              # סשן דפדפן (gitignored)
├── browser_session.py           # מדיניות טאב יחיד + שמירת auth
├── conftest.py                  # רישום תוספי pytest
├── pytest.ini                   # markers, ReportPortal base config
├── requirements.txt
├── config/settings.py           # טעינת .env
├── core/
│   ├── base_page.py
│   ├── portal/page.py           # ReportShell
│   └── components/              # slicer, kpi, chart, visual_table, virtual_grid…
├── pages/
│   ├── secondary_auth.py
│   ├── fleet/
│   ├── alerts_analysis/
│   ├── authorities_status/
│   ├── hosen_status/
│   └── …                        # שאר הדוחות
├── data/
│   ├── fleet/                   # YAML זהב + filters + matrix
│   ├── alerts_analysis/
│   ├── credit_consumption/
│   ├── public_inquiries/
│   ├── hosen_status/
│   ├── authorities_status/      # רשויות
│   └── raw/*.xlsx               # ייבוא אופציונלי למחסן
├── db/
│   ├── connection.py
│   └── clients/                 # fleet.py, alerts_analysis.py
├── tests/
│   ├── plugins/                 # דפדפן, אבחון כשלים, דוחות ו־RP enrichment
│   ├── helpers/
│   ├── unit/
│   ├── ui/<dashboard>/          # smoke / freshness / UX
│   ├── sanity/<dashboard>/      # golden YAML
│   └── e2e/<dashboard>/         # רגרסיה מול DB
├── reports/                     # CSV + bundle ל-ReportPortal
├── scripts/                     # סקריפטי תחזוקה
├── result/                      # פלט ריצות (gitignored)
├── docs/                        # מדריכים וקטלוג כיסוי
├── specs/                       # Spec Kit — מפרטים לפי פיצ'ר
└── .specify/memory/constitution.md
```

---

## 12. זרימת ריצה מקצה לקצה

```mermaid
flowchart TD
    A["pytest ...]"] --> B["tests/plugins/browser: דפדפן + auth_state"]
    B --> C["suite conftest: bind_dashboard(PageClass)"]
    C --> D["ReportShell.navigate"]
    D --> E["קטלוג → חיפוש מוצר → iframe → ready locator"]
    E --> F["טסט: פילטרים / קריאה / השוואה"]
    F --> G{"סוג אמת"}
    G --> H["YAML זהב"]
    G --> I["SQL חי"]
    G --> J["אינווריאנט מסך"]
    F --> K["result/runs/stamp/: HTML, CSV, screenshot, trace"]
```

### 12.1 מה קורה בפועל

1. pytest מעלה Chromium ומשחזר `auth_state.json` (או מחכה ל-login ידני).
2. Fixture הסוויטה קורא ל-`bind_dashboard(PageClass)` → `open_report`.
3. `ReportShell` פותח קטלוג, מחפש את מילת הדוח, נכנס ל-iframe, ממתין ל-`_report_ready_locator`.
4. אם יש Auth משני (ArcGIS) — ה-hook `_bypass_secondary_auth` רץ; המימוש ב-`pages/secondary_auth.py`.
5. הטסט טוען YAML / מפעיל פילטרים / קורא ויזואלים דרך המתודות של העמוד.
6. השוואה: הודעת כשל בפורמט `ui=... golden=...`.
7. בסוף הריצה: `result/runs/<stamp>/` עם HTML, CSV, ובכשל גם screenshot/trace.

### 12.2 דוגמת קישור fixture (רשויות)

```python
# tests/sanity/authorities_status/conftest.py
from pages.authorities_status.page import AuthoritiesStatusPage
from tests.helpers.dashboard_fixture import bind_dashboard

authorities_status_dashboard = bind_dashboard(
    AuthoritiesStatusPage, "authorities_status_dashboard"
)
```

הטסט מקבל את ה-fixture, בלי לדעת איך נפתח הפורטל.

---

## 13. רכיבים גנריים חשובים

### 13.1 `ReportShell` (`core/portal/page.py`)

אחריות:

- כניסה ו-SSO
- מעבר לקטלוג וחיפוש לפי מחרוזת שהעמוד מספק
- המתנה ל-iframe ולטעינת ויזואל
- `verify_freshness()` — כיתוב גנרי `הדשבורד עודכן לאחרונה ב:` בתוך 24 שעות
- hook `_bypass_secondary_auth` (ברירת מחדל ריקה)

כל Page Object **חייב** לממש `_report_ready_locator`.

### 13.2 `Slicer` (`core/components/slicer.py`)

יודע: dropdown, checkbox, search, "נקה את כל".  
לא יודע: שמות עסקיים. העמוד מעביר `SlicerDefinition` + תווית לבחירה + settle.

### 13.3 `KPI` / `Chart` / `VisualTable` / `VirtualGrid`

| מודול | תפקיד |
|-------|--------|
| `kpi.py` | איתור כרטיס לפי כותרת, נרמול מספר, gauge |
| `chart.py` | קטגוריות / סימני data / מקרא |
| `visual_table.py` | קליק ימני → "הצג כטבלה" → קריאת גריד → חזרה לדוח |
| `virtual_grid.py` | איסוף שורות מגריד וירטואלי (גלילה) |

### 13.4 מנוע Parity (`tests/helpers/db_parity_engine.py`)

קורא חוזה YAML של `name` + `visual` + `sql_query`, משווה UI ל-SQL.  
המנוע לא מכיר "התרעות" — רק כותרת ושאילתה מהקובץ.

---

## 14. סוויטות הבדיקה

| תיקייה | תפקיד | Marker טיפוסי |
|--------|--------|----------------|
| `tests/ui/<dashboard>/` | Smoke: טעינה, טריות, UX פילטרים | `sanity` |
| `tests/sanity/<dashboard>/` | רשומת זהב UI↔YAML | `sanity` |
| `tests/e2e/<dashboard>/` | רגרסיה מול מחסן | `data` / `regression` |
| `tests/unit/` | בלי דפדפן | — |
| `tests/helpers/` | לא טסטים — עוזרים משותפים | — |

שער איכות אחרי שינוי בשכבה משותפת:

```powershell
pytest tests/ui/fleet/
```

---

## 15. מפת הדשבורדים ועומק הכיסוי

כל הדוחות נפתחים מאותו פורטל דרך `ReportShell`. העומק שונה.

### 15.1 כיסוי עמוק

| מוצר | Page Object | נתונים | בדיקות עיקריות |
|------|-------------|--------|----------------|
| שליטה בניוד | `pages/fleet/page.py` | `data/fleet/` + `db/clients/fleet.py` | ui smoke, sanity YAML, e2e מול SQL |
| ניתוח התרעות (2 מסכים) | `AlertsAnalysisPage`, `AlertsPopulationPage`, `StatusPicturePage` | `data/alerts_analysis/` + `db/clients/alerts_analysis.py` | sanity YAML, invariants, parity (מדולג) |
| צריכת אשראי | `CreditConsumptionPage` | `data/credit_consumption/db_sanity_purim2026.yaml` | sanity + smoke טריות |
| ניתוח פניות הסברה | `PublicInquiriesPage` | `data/public_inquiries/db_sanity.yaml` | sanity + smoke |
| הערכת מצב רשויות | `AuthoritiesStatusPage` | `data/authorities_status/db_sanity.yaml` | sanity מסך 1+2 + smoke |
| תמ"צ חוסן | `HosenStatusPage` | `data/hosen_status/db_sanity.yaml` | sanity מסכים 1–4 + smoke |

### 15.2 בעיקר טריות / עשן

הטסט המרכזי: `verify_freshness()` — הדוח נפתח והכיתוב טרי.

| מוצר | מחלקה | הערה |
|------|--------|------|
| תמונת מצב הפסקות חשמל | `PowerOutagesPage` | |
| מרס"ל | `MarsalPage` | |
| כשירויות חילוץ | `RescueCapabilitiesPage` | |
| תמ"צ אירועים המוניים | `MassEventsPage` | Auth משני ArcGIS |
| הנחיות מצילות חיים | `LifeSavingGuidelinesPage` | Auth משני |
| מערכת המא"יה | `MayaSystemPage` | Auth משני |
| תמ"צ מחסים ציבוריים | `PublicSheltersPage` | Auth משני |

### 15.3 עומק במבט אחד

| עומק | דשבורדים |
|------|----------|
| פורטל + מחסן חי + רשומת זהב + עשן | שליטה בניוד |
| רשומת זהב + אינווריאנטים (+ חוזה SQL מדולג) | ניתוח התרעות |
| רשומת זהב מרובת מסכים + עשן | אשראי, הסברה, רשויות, חוסן |
| נפתח + טרי | שאר המוצרים |

לקטלוג מידות הצי בלבד: [`COVERAGE_CATALOG.md`](COVERAGE_CATALOG.md).

---

## 16. התקנה והרצה

### 16.1 דרישות

- Python 3.11+
- Windows + ODBC Driver 17 for SQL Server (לבדיקות data/e2e)
- גישה לפורטל (SSO) ולמחסן (Trusted Connection)
- Chromium ל-Playwright

### 16.2 התקנה

```powershell
cd Validation-Core-main
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
playwright install chromium
copy .env.example .env
# עריכת .env: DB, כתובות פורטל, MANUAL_LOGIN
```

### 16.3 התחברות ראשונה

1. `MANUAL_LOGIN=true` ב-`.env`
2. הרצת טסט קצר — התחברות ידנית בדפדפן
3. נוצר `auth_state.json`
4. להמשך: `MANUAL_LOGIN=false`

### 16.4 פקודות נפוצות

```powershell
pytest -m sanity                          # עשן + זהב
pytest -m regression                      # רגרסיית צי
pytest -m data                            # מול DB
pytest tests/ui/fleet/          # שער שכבה משותפת
pytest tests/sanity/authorities_status/ -m sanity
pytest --reportportal                     # דיווח ל-RP (דורש RP_API_KEY + stack)
```

### 16.5 פלט ריצה

אחרי כל הרצה:

```text
result/runs/<stamp>/
├── manifest.json
├── report.html / junit.xml / run.csv
├── videos/                    # אם הופעל
└── <dashboard>/<screen>/<test>/
    ├── log.txt
    ├── steps.csv
    ├── screenshot.png         # בכשל
    └── trace.zip              # אם tracing דלוק
```

`result/latest.txt` מצביע על חותמת הריצה האחרונה.

---

## 17. משתני סביבה מרכזיים

| משתנה | תפקיד |
|--------|--------|
| `LOGIN_URL` / `PORTAL_CATALOG_URL` | כניסה וקטלוג |
| `DASHBOARD_SEARCH_TERM` | ברירת מחדל לצי (`שליטה בניוד`) |
| `AUTH_FILE` | נתיב ל-`auth_state.json` |
| `MANUAL_LOGIN` | התחברות ידנית חד-פעמית |
| `HEADLESS` | דפדפן ברקע |
| `DEFAULT_TIMEOUT` | timeout בסיסי (ms) |
| `DASHBOARD_LOAD_SLA_MS` | SLA לטעינת KPI בצי |
| `ENABLE_TRACING` / `ENABLE_VIDEO` | ארטיפקטים כבדים |
| `DB_SERVER` / `DB_NAME` / `DB_*_TABLE` | מחסן הצי |
| `DB_ALERTS_NAME` | בסיס נתונים להתרעות (כשיש) |
| `RP_API_KEY` | ReportPortal (אופציונלי) |

רשימה מלאה: [`.env.example`](../.env.example), `config/settings.py`.

---

## 18. איך מוסיפים דוח / מסך חדש

סדר מומלץ (מהדק לעמוק):

### שלב א — חיבור לשכבה 0

1. יצירת `pages/<report>/page.py` שיורש `ReportShell`
2. הגדרת מילת קטלוג + `_report_ready_locator`
3. במידת הצורך: מימוש `_bypass_secondary_auth` דרך `secondary_auth`
4. `tests/ui/<report>/conftest.py` עם `bind_dashboard`
5. טסט טריות: `dashboard.verify_freshness()`

### שלב ב — קריאה מהמסך

1. מתודות על העמוד: בחירת סלייסר, קריאת KPI/טבלה/גרף
2. שימוש ב-`Slicer` / `KPI` / `VisualTable` / `VirtualGrid`
3. כותרות עבריות נשארות בעמוד — לא ב-`core/`

### שלב ג — רשומת זהב

1. YAML תחת `data/<report>/` עם תרחיש (תאריכים, פילטרים, מספרים)
2. `tests/sanity/<report>/` שטוען YAML, מפעיל תרחיש, משווה
3. הודעות כשל בפורמט `ui=... golden=...`
4. `skip` רק כשאין מה להשוות (עוגן לא מוצג)

### שלב ד — מחסן חי (אופציונלי)

1. `db/clients/<report>.py` — `SELECT` בלבד
2. או חוזה parity ב-YAML אם הוויזואלים מתאימים למנוע הגנרי
3. עדכון קטלוג כיסוי אם מדובר בצי

### שלב ה — תיעוד

- עדכון מדריך / קטלוג לפי הצורך
- לפיצ'ר גדול: `specs/` דרך Spec Kit

**אל תעתיקו** את מסלול ההתחברות. מממשים רק: מה לחפש בקטלוג, ומה אומר שהדוח עלה.

---

## 19. ReportPortal (אופציונלי)

- כבוי כברירת מחדל — אין `--reportportal` ב-`addopts`
- הפעלה: `pytest --reportportal` עם `RP_API_KEY` ו-stack מ-`docker-compose.reportportal.yml`
- שם launch בסיסי: `Validation-Core UI Suite`
- בריצת דשבורד בודד, `tests/plugins/reporting.py` מעשיר שם ו-attributes מנתיב הטסטים  
  (למשל `Authorities Status Dashboard - Sanity`, `dashboard:authorities_status`, `type:sanity`)
- כשל ב-enrichment לא משנה תוצאות טסטים

---

## 20. תהליך עבודה בצוות

### לפני שינוי בדשבורד (BI)

1. לזהות את המידה / הסלייסר ב-[`COVERAGE_CATALOG.md`](COVERAGE_CATALOG.md) (לצי) או ב-YAML של הדוח
2. לעדכן Page Object / SQL / YAML
3. להריץ `pytest -m sanity` ואז רגרסיה רלוונטית
4. לשמור CSV כראיה

### RACI מוצע

| שינוי | BI | Data | Validation |
|-------|----|------|------------|
| כותרת ויזואל / slicer | R | C | A (selectors) |
| לוגיקת מידה / עמודת סטטוס | C | R | A (SQL + טסט) |
| טסט חדש / הרחבת מטריצה | C | C | R |

R = Responsible, A = Accountable, C = Consulted.

### מה עדיין חסר להטמעת CI מלאה

- Pipeline עם העלאת HTML/CSV
- אסטרטגיית auth לא-אינטראקטיבית מוסכמת
- יעד פרסום קבוע לדוחות

---

## 21. פתרון תקלות נפוצות

| תסמין | מה לבדוק |
|--------|-----------|
| כשל חיבור ל-DB | ODBC 17? `DB_SERVER`? הרשאות Windows? |
| Timeout על iframe / KPI | `DEFAULT_TIMEOUT`; תוקף `auth_state.json`; מוכנות הדוח |
| KPI לא תואם UI (צי) | ייבוא FACT (`python scripts/import_excel_to_sql.py`); פילטרים דרך DIM |
| ערך פילטר לא נמצא | עדכון `data/*/filters.json` או YAML לפי הסביבה |
| SubUnit חסר (צי) | לבחור קודם `district` (cascading) |
| Fail אחרי שינוי BI מכוון | לעדכן YAML זהב / קטלוג — לא לכבות טסט בשקט |
| SSO נתקע בלופ | לא לחסום popup של Microsoft; לבדוק `browser_session` |
| טסט skipped על עוגנים | הוויזואל לא רונדר — לבדוק פילטרים / מסך / הרשאות נתונים |
| ReportPortal לא מדווח | `--reportportal`, `RP_API_KEY`, endpoint `127.0.0.1:8080` |

---

## 22. צ׳קליסט יום ראשון לחפיפה

- [ ] קריאת חלק א׳ במסמך זה (מושגים)
- [ ] התקנת venv + Playwright + `.env`
- [ ] התחברות ידנית אחת ושמירת `auth_state.json`
- [ ] הרצת `pytest tests/ui/fleet/test_dashboard_smoke.py -q`
- [ ] הרצת sanity של דוח אחד (למשל רשויות או צי)
- [ ] פתיחת `result/runs/.../report.html` ו-CSV
- [ ] קריאת החוקה (עקרונות I–VII)
- [ ] מעבר על Page Object אחד + YAML זהב תואם
- [ ] (אופציונלי) הבנת `specs/` האחרון תחת `specs/055-...`

---

## 23. מילון מהיר (עברית ↔ קוד)

| עברית | באנגלית / בקוד |
|--------|----------------|
| מעטפת דוח | `ReportShell` |
| אובייקט עמוד | Page Object |
| סלייסר / פילטר | `Slicer` |
| כרטיס מספר | KPI |
| רשומת זהב | Golden YAML (`db_sanity*.yaml`) |
| השוואת UI↔DB | Parity / e2e |
| סימן pytest | Marker |
| מתקן משותף | Fixture |
| לוקייטור מוכנות | `_report_ready_locator` |
| סשן דפדפן שמור | `auth_state.json` |
| חוקת הפרויקט | Constitution |
| שער עשן | `tests/ui/fleet/` |

---

*מסמך זה משקף את מבנה הריפו במועד כתיבתו. בעת סתירה עם החוקה או עם הטסטים עצמם — הטסטים והחוקה גוברים.*
