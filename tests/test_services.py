import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
from fastapi.testclient import TestClient
from app.main import app
client=TestClient(app)

def test_health():
    r=client.get('/health'); assert r.status_code==200 and r.json()['status']=='ok'

def test_evaluation_framework():
    r=client.get('/api/evaluation/framework'); assert r.status_code==200 and 'classification_accuracy' in r.json()['metrics']

def test_cost_per_wear():
    r=client.get('/api/shopping/cost-per-wear?price=1200&wears=20'); assert r.status_code==200 and r.json()['cost_per_wear']==60.0
