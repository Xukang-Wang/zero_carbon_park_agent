"""Local operational follow-up with transactional transitions and audit evidence."""
import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

DB = Path(__file__).resolve().parents[2] / 'data' / 'work_orders.db'
TRANSITIONS = {'pending': 'in_progress', 'in_progress': 'resolved', 'resolved': 'closed'}


@contextmanager
def connect():
    DB.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB, timeout=15)
    connection.row_factory = sqlite3.Row
    try:
        with connection:
            connection.execute('CREATE TABLE IF NOT EXISTS work_orders (id TEXT PRIMARY KEY, source_key TEXT UNIQUE, payload TEXT NOT NULL)')
            yield connection
    finally:
        connection.close()


def list_orders():
    with connect() as connection:
        orders = [json.loads(row['payload']) for row in connection.execute('SELECT payload FROM work_orders')]
    return sorted(orders, key=lambda item: item['updated_at'], reverse=True)


def create(overview, index, owner):
    alerts = overview['alerts']
    if index < 0 or index >= len(alerts) or alerts[index]['title'] == '当前为离线模拟数据':
        raise ValueError('请选择可处置的运行洞察')
    alert = alerts[index]
    source_key = f"{overview['fingerprint']}:{overview['period']['start']}:{alert['title']}"
    now = datetime.now(timezone.utc).isoformat()
    order = {'id': uuid.uuid4().hex, 'title': alert['title'], 'detail': alert['detail'],
             'severity': alert['severity'], 'owner': owner, 'status': 'pending',
             'source_fingerprint': overview['fingerprint'], 'source_day': overview['period']['start'][:10],
             'created_at': now, 'updated_at': now, 'version': 1,
             'events': [{'status': 'pending', 'actor': owner, 'note': '从运行洞察建立本地跟进工单', 'at': now}]}
    with connect() as connection:
        connection.execute('INSERT OR IGNORE INTO work_orders VALUES (?, ?, ?)', (order['id'], source_key, json.dumps(order, ensure_ascii=False)))
        return json.loads(connection.execute('SELECT payload FROM work_orders WHERE source_key=?', (source_key,)).fetchone()['payload'])


def transition(order_id, status, actor, note, version):
    with connect() as connection:
        connection.execute('BEGIN IMMEDIATE')
        row = connection.execute('SELECT payload FROM work_orders WHERE id=?', (order_id,)).fetchone()
        if row is None:
            raise KeyError('工单不存在')
        order = json.loads(row['payload'])
        if order['version'] != version:
            raise ValueError('工单已被更新，请刷新后重试')
        if TRANSITIONS.get(order['status']) != status:
            raise ValueError('不允许跳过处置或复核步骤')
        if not actor.strip() or not note.strip():
            raise ValueError('操作人和处置证据不能为空')
        now = datetime.now(timezone.utc).isoformat()
        order.update(status=status, updated_at=now, version=version + 1)
        order['events'].append({'status': status, 'actor': actor, 'note': note, 'at': now})
        connection.execute('UPDATE work_orders SET payload=? WHERE id=?', (json.dumps(order, ensure_ascii=False), order_id))
        return order
