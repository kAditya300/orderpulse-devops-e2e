import os
import sys
from unittest.mock import MagicMock
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Point sys.path to app/api so imports work cleanly
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../api")))

# Use an in-memory SQLite database for fast, isolated unit tests
os.environ["DATABASE_URL"] = "sqlite:///:memory:"

import main
from database import Base, get_db

SQLALCHEMY_TEST_URL = "sqlite:///:memory:"
engine = create_engine(
    SQLALCHEMY_TEST_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base.metadata.create_all(bind=engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

main.app.dependency_overrides[get_db] = override_get_db

# Mock Redis so tests don't require a running Redis instance
mock_redis = MagicMock()
mock_redis.get.return_value = None
mock_redis.llen.return_value = 0
main.redis_client = mock_redis

client = TestClient(main.app)

def test_healthz():
    res = client.get("/healthz")
    assert res.status_code == 200
    assert res.json() == {"status": "alive"}

def test_create_and_fetch_product():
    # 1. Create a product
    res = client.post("/products", json={"sku": "LAPTOP-01", "name": "MacBook Pro", "price": 1999.0, "stock": 10})
    assert res.status_code == 201
    assert res.json()["sku"] == "LAPTOP-01"

    # 2. Fetch the product (cache miss -> reads from DB)
    get_res = client.get("/products/LAPTOP-01")
    assert get_res.status_code == 200
    assert get_res.json()["source"] == "postgres_db"
    assert get_res.json()["stock"] == 10

def test_submit_order():
    res = client.post("/orders", json={"sku": "LAPTOP-01", "quantity": 2})
    assert res.status_code == 202
    assert res.json()["status"] == "PENDING"
