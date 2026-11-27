"""Optional demo data generator. Run only against a NEW/empty database."""
from backend.database.connection import Base, engine, SessionLocal
from backend import models
from decimal import Decimal
Base.metadata.create_all(bind=engine)
db=SessionLocal()
if db.query(models.Customer).count() or db.query(models.Product).count():
    raise SystemExit("Database is not empty. Refusing to seed; no records changed.")
customers=[]
for i in range(1,81):
    c=models.Customer(name=f"Customer {i:03d}",phone=f"90000{i:05d}",email=f"customer{i}@example.com",address="Chennai, Tamil Nadu")
    db.add(c); customers.append(c)
products=[]
names=["Masala Murukku","Butter Cookies","Banana Chips","Ribbon Pakoda","Mixture","Thatta","Peanut Chikki","Ragi Cookies","Potato Chips","Millet Ladoo"]
for i in range(1,61):
    p=models.Product(name=f"{names[(i-1)%len(names)]} {((i-1)//10)+1}",category=["Traditional","Cookies","Chips","Healthy Snacks"][(i-1)%4],sku=f"SF-{i:04d}",price=Decimal(str(25+(i%12)*5)),stock=30+(i%45),min_stock=12)
    db.add(p); products.append(p)
db.flush()
for i in range(1,101):
    c=customers[(i-1)%80]; p1=products[(i*3)%60]; p2=products[(i*7+1)%60]
    q1=(i%5)+1; q2=(i%3)+1
    total=p1.price*q1+p2.price*q2
    status=["Pending","Processing","Completed","Completed","Cancelled"][(i-1)%5]
    o=models.Order(customer_id=c.id,total=total,status=status); db.add(o); db.flush()
    o.items=[models.OrderItem(product_id=p1.id,quantity=q1,unit_price=p1.price),models.OrderItem(product_id=p2.id,quantity=q2,unit_price=p2.price)]
db.commit(); db.close()
print("Demo data created: 80 customers, 60 products, 100 orders, 200 order items.")
