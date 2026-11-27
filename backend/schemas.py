from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, List
from decimal import Decimal

class CustomerIn(BaseModel):
    name: str
    phone: str = ""
    email: str = ""
    address: str = ""
class CustomerOut(CustomerIn):
    id: int
    model_config = ConfigDict(from_attributes=True)

class ProductIn(BaseModel):
    name: str
    category: str = "General"
    sku: Optional[str] = None
    price: Decimal = Field(ge=0)
    stock: int = Field(default=0, ge=0)
    min_stock: int = Field(default=10, ge=0)
    active: bool = True
class ProductOut(ProductIn):
    id: int
    model_config = ConfigDict(from_attributes=True)

class ItemIn(BaseModel):
    product_id: int
    quantity: int = Field(gt=0)
class OrderIn(BaseModel):
    customer_id: int
    items: List[ItemIn]
class StatusIn(BaseModel):
    status: str
class MovementIn(BaseModel):
    product_id: int
    movement: str
    quantity: int = Field(gt=0)
    note: str = ""
class BatchIn(BaseModel):
    product_id: int
    planned: int = Field(gt=0)
    produced: int = 0
    wastage: int = 0
    status: str = "Planned"
