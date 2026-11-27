from sqlalchemy import Column, Integer, String, Float, DateTime
from datetime import datetime, timezone
from database import Base

class Product(Base):
    __tablename__ = "products"
    sku = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False)
    price = Column(Float, nullable=False)
    stock = Column(Integer, nullable=False)

class Order(Base):
    __tablename__ = "orders"
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    sku = Column(String, nullable=False, index=True)
    quantity = Column(Integer, nullable=False)
    status = Column(String, default="PENDING", nullable=False)  # PENDING, CONFIRMED, OUT_OF_STOCK
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
