from pathlib import Path

def daily_summary(conn, report_date):
    sql = Path(__file__).with_name('analytics.sql').read_text(encoding='utf-8')
    return dict(conn.execute(sql, {'report_date': report_date}).fetchone())
