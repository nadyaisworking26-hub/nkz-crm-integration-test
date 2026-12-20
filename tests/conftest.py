import json
from pathlib import Path
import pytest
from src.database import connect

@pytest.fixture
def events():
    p = Path(__file__).parents[1] / 'data' / 'sample_events.json'
    return json.loads(p.read_text(encoding='utf-8'))

@pytest.fixture
def db(tmp_path):
    conn = connect(tmp_path / 'test.sqlite')
    yield conn
    conn.close()
