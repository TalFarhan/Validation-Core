# Scripts

סקריפטי תחזוקה ובדיקות אבחון מקומיות. מריצים אותם מתיקיית השורש של הפרויקט.

## `import_excel_to_sql.py`

מייבא את קובצי `data/raw/*.xlsx` אל SQL Server. שם כל קובץ הוא `[Schema].[Table]`.

**אזהרה:** הסקריפט מחליף את הטבלאות המתאימות במסד הנתונים (`if_exists="replace"`).

```powershell
python scripts/import_excel_to_sql.py
python -m scripts.import_excel_to_sql
```

החיבור מוגדר דרך `config/settings.py`.

## `probes/`

בדיקות אבחון מקומיות. הקובץ `probes/_probe_credit_titles.py` אינו נשמר ב־Git וכותב את הפלט שלו אל `result/_probe_credit_titles.json`.

```powershell
python scripts/probes/_probe_credit_titles.py
```
