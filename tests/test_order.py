from src.importer import import_events
from src.report import daily_summary

EXPECTED = {'report_date':'2026-12-20','unique_applications':3,'first_deposits':1,'sold_house_nights':2}

def test_form_can_arrive_before_visit(db, events):
    form = next(e for e in events if e['type']=='form')
    visit = next(e for e in events if e['type']=='visit')
    import_events(db, [form])
    assert db.execute('SELECT COUNT(*) FROM visits').fetchone()[0] == 0
    import_events(db, [visit])
    app = db.execute("SELECT visit_id FROM applications WHERE external_id='F1'").fetchone()
    assert app['visit_id'] == 'V1'
    assert db.execute('SELECT COUNT(*) FROM visits WHERE external_id=?',(app['visit_id'],)).fetchone()[0] == 1

def test_reverse_order_has_same_daily_result(db, events):
    import_events(db, list(reversed(events)))
    assert daily_summary(db, '2026-12-20') == EXPECTED

def test_cancel_can_arrive_before_booking_creation(db, events):
    created = next(e for e in events if e['type']=='booking_created' and e['booking_id']=='B2')
    cancelled = next(e for e in events if e['type']=='booking_cancelled' and e['booking_id']=='B2')
    import_events(db, [cancelled, created])
    row = db.execute("SELECT status,nights FROM bookings WHERE booking_id='B2'").fetchone()
    assert (row['status'],row['nights']) == ('cancelled',3)

def test_multiple_arrival_orders(db, events):
    orders = [events, list(reversed(events)), events[::2]+events[1::2], events[3:]+events[:3]]
    for i, order in enumerate(orders):
        if i:
            from src.database import connect
            conn = connect(':memory:')
        else:
            conn = db
        try:
            import_events(conn, order)
            assert daily_summary(conn, '2026-12-20') == EXPECTED
        finally:
            if conn is not db:
                conn.close()
