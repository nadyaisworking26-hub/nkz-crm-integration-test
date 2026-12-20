from src.importer import import_events
from src.report import daily_summary

EXPECTED = {'report_date':'2026-12-20','unique_applications':3,'first_deposits':1,'sold_house_nights':2}

def test_repeated_import_is_idempotent(db, events):
    first = import_events(db, events)
    second = import_events(db, events)
    assert first['inserted_events'] == len(events)
    assert second['inserted_events'] == 0
    assert db.execute('SELECT COUNT(*) FROM applications').fetchone()[0] == 3
    assert db.execute('SELECT COUNT(*) FROM payments').fetchone()[0] == 2
    assert daily_summary(db, '2026-12-20') == EXPECTED

def test_same_vk_id_in_two_accounts_is_two_applications(db, events):
    import_events(db, events)
    rows = db.execute("SELECT account_id,external_id FROM applications WHERE source='vk' ORDER BY account_id").fetchall()
    assert [(r['account_id'],r['external_id']) for r in rows] == [('vk-1','42'),('vk-2','42')]

def test_payment_id_dedupes_even_if_event_id_differs(db, events):
    import_events(db, events)
    assert db.execute("SELECT COUNT(*) FROM payments WHERE payment_id='P1'").fetchone()[0] == 1

def test_reusing_event_id_with_changed_payload_fails(db, events):
    import_events(db, events[:1])
    changed = dict(events[0], external_id='999')
    try:
        import_events(db, [changed])
    except ValueError:
        pass
    else:
        raise AssertionError('Expected conflicting event_id to fail')
