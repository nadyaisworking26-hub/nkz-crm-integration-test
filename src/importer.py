import hashlib
import json

def canonical(event):
    return json.dumps(event, ensure_ascii=False, sort_keys=True, separators=(',', ':'))

def require(event, *keys):
    missing = [k for k in keys if k not in event]
    if missing:
        raise ValueError(f"{event.get('event_id')}: missing {missing}")

def import_events(conn, events):
    result = {'inserted_events': 0, 'duplicate_events': 0}
    with conn:
        for e in events:
            require(e, 'event_id', 'type', 'occurred_at', 'business_date')
            payload = canonical(e)
            digest = hashlib.sha256(payload.encode()).hexdigest()
            old = conn.execute('SELECT payload_hash FROM processed_events WHERE event_id=?', (e['event_id'],)).fetchone()
            if old:
                if old['payload_hash'] != digest:
                    raise ValueError(f"event_id reused with different payload: {e['event_id']}")
                result['duplicate_events'] += 1
                continue
            t = e['type']
            if t in ('application', 'form'):
                require(e, 'source', 'account_id', 'external_id')
                if t == 'form': require(e, 'visit_id')
                conn.execute('''INSERT INTO applications
                    (source,account_id,external_id,created_at,business_date,visit_id,payload_json)
                    VALUES(?,?,?,?,?,?,?)
                    ON CONFLICT(source,account_id,external_id) DO UPDATE SET
                    created_at=MIN(applications.created_at,excluded.created_at),
                    business_date=MIN(applications.business_date,excluded.business_date),
                    visit_id=COALESCE(applications.visit_id,excluded.visit_id),
                    payload_json=excluded.payload_json''',
                    (e['source'],e['account_id'],e['external_id'],e['occurred_at'],e['business_date'],e.get('visit_id'),payload))
            elif t == 'visit':
                require(e, 'source', 'external_id')
                conn.execute('''INSERT INTO visits(source,external_id,visited_at,business_date,payload_json)
                    VALUES(?,?,?,?,?) ON CONFLICT(source,external_id) DO UPDATE SET
                    visited_at=MIN(visits.visited_at,excluded.visited_at),
                    business_date=MIN(visits.business_date,excluded.business_date),payload_json=excluded.payload_json''',
                    (e['source'],e['external_id'],e['occurred_at'],e['business_date'],payload))
            elif t == 'booking_created':
                require(e, 'booking_id', 'source', 'account_id', 'application_external_id', 'nights')
                conn.execute('''INSERT INTO bookings
                    (booking_id,source,account_id,application_external_id,nights,status,status_updated_at,created_at,business_date)
                    VALUES(?,?,?,?,?,'active',?,?,?) ON CONFLICT(booking_id) DO UPDATE SET
                    source=excluded.source,account_id=excluded.account_id,
                    application_external_id=excluded.application_external_id,nights=excluded.nights,
                    status=CASE WHEN excluded.status_updated_at >= bookings.status_updated_at THEN 'active' ELSE bookings.status END,
                    status_updated_at=MAX(bookings.status_updated_at,excluded.status_updated_at),
                    created_at=MIN(bookings.created_at,excluded.created_at),
                    business_date=MIN(bookings.business_date,excluded.business_date)''',
                    (e['booking_id'],e['source'],e['account_id'],e['application_external_id'],int(e['nights']),e['occurred_at'],e['occurred_at'],e['business_date']))
            elif t == 'booking_cancelled':
                require(e, 'booking_id')
                row = conn.execute('SELECT 1 FROM bookings WHERE booking_id=?',(e['booking_id'],)).fetchone()
                if row:
                    conn.execute('''UPDATE bookings SET status='cancelled',status_updated_at=?
                        WHERE booking_id=? AND ? >= status_updated_at''',(e['occurred_at'],e['booking_id'],e['occurred_at']))
                else:
                    conn.execute('''INSERT INTO bookings
                        (booking_id,source,account_id,application_external_id,nights,status,status_updated_at,created_at,business_date)
                        VALUES(?,'unknown','unknown','unknown',0,'cancelled',?,?,?)''',
                        (e['booking_id'],e['occurred_at'],e['occurred_at'],e['business_date']))
            elif t == 'payment':
                require(e, 'payment_id', 'booking_id', 'payment_kind', 'amount_minor')
                conn.execute('''INSERT INTO payments
                    (payment_id,booking_id,payment_kind,amount_minor,paid_at,business_date,payload_json)
                    VALUES(?,?,?,?,?,?,?) ON CONFLICT(payment_id) DO NOTHING''',
                    (e['payment_id'],e['booking_id'],e['payment_kind'],int(e['amount_minor']),e['occurred_at'],e['business_date'],payload))
            else:
                raise ValueError(f'Unsupported event type: {t}')
            conn.execute('INSERT INTO processed_events(event_id,payload_hash) VALUES(?,?)',(e['event_id'],digest))
            result['inserted_events'] += 1
    return result
