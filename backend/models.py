from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Numeric, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from backend.database.connection import Base

class Customer(Base):
    __tablename__ = "customers"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False)
    phone = Column(String(30), default="")
    email = Column(String(180), default="")
    address = Column(Text, default="")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    orders = relationship("Order", back_populates="customer")

class Product(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(180), nullable=False)
    category = Column(String(100), default="General")
    sku = Column(String(60), unique=True, index=True)
    price = Column(Numeric(12,2), nullable=False, default=0)
    stock = Column(Integer, default=0)
    min_stock = Column(Integer, default=10)
    active = Column(Boolean, default=True)
    order_items = relationship("OrderItem", back_populates="product")

class Order(Base):
    __tablename__ = "orders"
    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    status = Column(String(40), default="Pending")
    total = Column(Numeric(12,2), default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    customer = relationship("Customer", back_populates="orders")
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")

class OrderItem(Base):
    __tablename__ = "order_items"
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Numeric(12,2), nullable=False)
    order = relationship("Order", back_populates="items")
    product = relationship("Product", back_populates="order_items")

class InventoryMovement(Base):
    __tablename__ = "inventory_movements"
    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    movement = Column(String(20), nullable=False)
    quantity = Column(Integer, nullable=False)
    note = Column(String(255), default="")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class ProductionBatch(Base):
    __tablename__ = "production_batches"
    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    planned = Column(Integer, default=0)
    produced = Column(Integer, default=0)
    wastage = Column(Integer, default=0)
    status = Column(String(40), default="Planned")
    production_date = Column(DateTime(timezone=True), server_default=func.now())

class Invoice(Base):
    __tablename__ = "invoices"
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    invoice_number = Column(String(60), unique=True, nullable=False)
    gst_rate = Column(Numeric(5,2), default=5)
    subtotal = Column(Numeric(12,2), default=0)
    tax = Column(Numeric(12,2), default=0)
    total = Column(Numeric(12,2), default=0)
    payment_status = Column(String(30), default="Unpaid")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class Dispatch(Base):
    __tablename__ = "dispatches"
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    tracking_reference = Column(String(100), default="")
    status = Column(String(40), default="Pending")
    delivery_address = Column(Text, default="")
    dispatch_date = Column(DateTime(timezone=True), server_default=func.now())

class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True, index=True)
    action = Column(String(80), nullable=False)
    entity = Column(String(80), nullable=False)
    record_id = Column(Integer, nullable=True)
    details = Column(Text, default="")
    actor = Column(String(100), default="Admin")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
