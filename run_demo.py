import json
from pathlib import Path
from src.database import connect
from src.importer import import_events
from src.report import daily_summary

base = Path(__file__).parent
events = json.loads((base / 'data/sample_events.json').read_text(encoding='utf-8'))
conn = connect(base / 'data/demo.sqlite')
print('Импорт:', import_events(conn, events))
print('Сводка:', daily_summary(conn, '2026-12-20'))
conn.close()
