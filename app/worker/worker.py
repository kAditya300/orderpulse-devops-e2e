import os
import sys
import json
import time
import logging
import redis

sys.path.append("/app/api")
from database import SessionLocal
from models import Product, Order

logging.basicConfig(level=logging.INFO, format='{"time":"%(asctime)s","level":"%(levelname)s","msg":"%(message)s"}')
logger = logging.getLogger("orderpulse-worker")

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
redis_client = redis.Redis.from_url(REDIS_URL, decode_responses=True)
QUEUE_NAME = "order_queue"

def process_order(job: dict):
    db = SessionLocal()
    try:
        order = db.query(Order).filter(Order.id == job["order_id"]).with_for_update().first()
        if not order or order.status != "PENDING":
            return

        # Row-level lock prevents overselling under concurrent load
        product = db.query(Product).filter(Product.sku == job["sku"]).with_for_update().first()
        if not product or product.stock < job["quantity"]:
            order.status = "OUT_OF_STOCK"
            logger.warning(f"Order {order.id} marked OUT_OF_STOCK for sku={job['sku']}")
        else:
            product.stock -= job["quantity"]
            order.status = "CONFIRMED"
            redis_client.delete(f"product:{job['sku']}")
            logger.info(f"Order {order.id} CONFIRMED. Remaining stock for {job['sku']}: {product.stock}")

        db.commit()
    except Exception as exc:
        db.rollback()
        logger.error(f"Error processing order {job}: {exc}")
    finally:
        db.close()

def main():
    logger.info("OrderPulse Inventory Worker started, listening on Redis queue...")
    while True:
        try:
            item = redis_client.blpop(QUEUE_NAME, timeout=5)
            if item:
                _, raw_job = item
                process_order(json.loads(raw_job))
        except Exception as exc:
            logger.error(f"Worker loop error: {exc}")
            time.sleep(2)

if __name__ == "__main__":
    main()
