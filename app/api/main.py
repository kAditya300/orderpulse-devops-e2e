import os
import json
import time
import logging
import redis
from fastapi import FastAPI, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import text
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST

from database import engine, Base, get_db
from models import Product, Order

logging.basicConfig(level=logging.INFO, format='{"time":"%(asctime)s","level":"%(levelname)s","msg":"%(message)s"}')
logger = logging.getLogger("orderpulse-api")

Base.metadata.create_all(bind=engine)

app = FastAPI(title="OrderPulse API", version="1.0.0")

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
redis_client = redis.Redis.from_url(REDIS_URL, decode_responses=True)
QUEUE_NAME = "order_queue"

# Prometheus Metrics
REQUEST_LATENCY = Histogram("http_request_duration_seconds", "HTTP request latency", ["method", "endpoint"])
CACHE_HITS = Counter("redis_cache_hits_total", "Total Redis cache hits")
CACHE_MISSES = Counter("redis_cache_misses_total", "Total Redis cache misses")
ORDERS_CREATED = Counter("orders_created_total", "Total orders submitted", ["sku"])
QUEUE_DEPTH = Gauge("order_queue_depth", "Current pending orders in Redis queue")

class ProductCreate(BaseModel):
    sku: str
    name: str
    price: float = Field(gt=0)
    stock: int = Field(ge=0)

class OrderCreate(BaseModel):
    sku: str
    quantity: int = Field(gt=0)

@app.middleware("http")
async def track_metrics(request, call_next):
    start = time.time()
    response = await call_next(request)
    if request.url.path != "/metrics":
        REQUEST_LATENCY.labels(method=request.method, endpoint=request.url.path).observe(time.time() - start)
    return response

@app.get("/healthz")
def healthz():
    return {"status": "alive"}

@app.get("/readyz")
def readyz(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        redis_client.ping()
        return {"status": "ready", "postgres": "ok", "redis": "ok"}
    except Exception as exc:
        logger.error(f"Readiness check failed: {exc}")
        raise HTTPException(status_code=503, detail="Dependencies unavailable")

@app.get("/metrics")
def metrics():
    try:
        QUEUE_DEPTH.set(redis_client.llen(QUEUE_NAME))
    except Exception:
        pass
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

@app.post("/products", status_code=201)
def upsert_product(payload: ProductCreate, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.sku == payload.sku).first()
    if product:
        product.name = payload.name
        product.price = payload.price
        product.stock = payload.stock
    else:
        product = Product(**payload.model_dump())
        db.add(product)
    db.commit()
    db.refresh(product)
    # Invalidate stale cache on inventory update
    redis_client.delete(f"product:{payload.sku}")
    logger.info(f"Product {payload.sku} updated, stock={payload.stock}")
    return {"sku": product.sku, "name": product.name, "price": product.price, "stock": product.stock}

@app.get("/products/{sku}")
def get_product(sku: str, db: Session = Depends(get_db)):
    cache_key = f"product:{sku}"
    cached = redis_client.get(cache_key)
    if cached:
        CACHE_HITS.inc()
        data = json.loads(cached)
        data["source"] = "redis_cache"
        return data

    CACHE_MISSES.inc()
    product = db.query(Product).filter(Product.sku == sku).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    data = {"sku": product.sku, "name": product.name, "price": product.price, "stock": product.stock}
    redis_client.setex(cache_key, 60, json.dumps(data))
    data["source"] = "postgres_db"
    return data

@app.post("/orders", status_code=202)
def create_order(payload: OrderCreate, db: Session = Depends(get_db)):
    order = Order(sku=payload.sku, quantity=payload.quantity, status="PENDING")
    db.add(order)
    db.commit()
    db.refresh(order)

    redis_client.rpush(QUEUE_NAME, json.dumps({"order_id": order.id, "sku": order.sku, "quantity": order.quantity}))
    ORDERS_CREATED.labels(sku=payload.sku).inc()
    logger.info(f"Order {order.id} queued for sku={payload.sku} qty={payload.quantity}")
    return {"order_id": order.id, "status": order.status}

@app.get("/orders/{order_id}")
def get_order(order_id: int, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return {"order_id": order.id, "sku": order.sku, "quantity": order.quantity, "status": order.status}
