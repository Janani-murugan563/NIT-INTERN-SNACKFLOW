from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func
from decimal import Decimal
from datetime import datetime
from backend.database.connection import Base, engine, get_db
from backend import models, schemas

Base.metadata.create_all(bind=engine)
app = FastAPI(title="SnackFlow API", version="1.0.0", description="Smart Order-to-Audit Management System")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

def audit(db, action, entity, record_id=None, details=""):
    db.add(models.AuditLog(action=action, entity=entity, record_id=record_id, details=details))

@app.get("/")
def root():
    return {"name":"SnackFlow API","status":"online","docs":"/docs"}

@app.get("/api/health")
def health(db: Session = Depends(get_db)):
    db.execute(func.now().select())
    return {"status":"ok","database":"connected"}

@app.get("/api/customers", response_model=list[schemas.CustomerOut])
def customers(q: str = "", db: Session = Depends(get_db)):
    query = db.query(models.Customer)
    if q: query = query.filter(models.Customer.name.ilike(f"%{q}%"))
    return query.order_by(models.Customer.id.desc()).all()

@app.post("/api/customers", response_model=schemas.CustomerOut)
def create_customer(data: schemas.CustomerIn, db: Session = Depends(get_db)):
    obj=models.Customer(**data.model_dump()); db.add(obj); db.flush()
    audit(db,"CREATE","Customer",obj.id,obj.name); db.commit(); db.refresh(obj); return obj

@app.patch("/api/customers/{id}", response_model=schemas.CustomerOut)
def update_customer(id: int, data: schemas.CustomerIn, db: Session = Depends(get_db)):
    obj=db.get(models.Customer,id)
    if not obj: raise HTTPException(404,"Customer not found")
    for k,v in data.model_dump().items(): setattr(obj,k,v)
    audit(db,"UPDATE","Customer",id,obj.name); db.commit(); db.refresh(obj); return obj

@app.delete("/api/customers/{id}")
def delete_customer(id: int, db: Session = Depends(get_db)):
    obj=db.get(models.Customer,id)
    if not obj: raise HTTPException(404,"Customer not found")
    if obj.orders: raise HTTPException(409,"Customer has orders and cannot be deleted")
    audit(db,"DELETE","Customer",id,obj.name); db.delete(obj); db.commit(); return {"deleted":id}

@app.get("/api/products", response_model=list[schemas.ProductOut])
def products(q: str = "", db: Session = Depends(get_db)):
    query=db.query(models.Product)
    if q: query=query.filter(models.Product.name.ilike(f"%{q}%"))
    return query.order_by(models.Product.id.desc()).all()

@app.post("/api/products", response_model=schemas.ProductOut)
def create_product(data: schemas.ProductIn, db: Session = Depends(get_db)):
    obj=models.Product(**data.model_dump()); db.add(obj); db.flush()
    audit(db,"CREATE","Product",obj.id,obj.name); db.commit(); db.refresh(obj); return obj

@app.patch("/api/products/{id}", response_model=schemas.ProductOut)
def update_product(id: int, data: schemas.ProductIn, db: Session = Depends(get_db)):
    obj=db.get(models.Product,id)
    if not obj: raise HTTPException(404,"Product not found")
    for k,v in data.model_dump().items(): setattr(obj,k,v)
    audit(db,"UPDATE","Product",id,obj.name); db.commit(); db.refresh(obj); return obj

@app.delete("/api/products/{id}")
def delete_product(id: int, db: Session = Depends(get_db)):
    obj=db.get(models.Product,id)
    if not obj: raise HTTPException(404,"Product not found")
    if obj.order_items: raise HTTPException(409,"Product has order history and cannot be deleted")
    audit(db,"DELETE","Product",id,obj.name); db.delete(obj); db.commit(); return {"deleted":id}

@app.get("/api/orders")
def orders(db: Session = Depends(get_db)):
    rows=db.query(models.Order).options(joinedload(models.Order.customer),joinedload(models.Order.items)).order_by(models.Order.id.desc()).all()
    return [{"id":o.id,"customer":o.customer.name,"customer_id":o.customer_id,"status":o.status,"total":float(o.total or 0),"created_at":o.created_at,"items":[{"product":i.product.name,"product_id":i.product_id,"quantity":i.quantity,"unit_price":float(i.unit_price)} for i in o.items]} for o in rows]

@app.post("/api/orders")
def create_order(data: schemas.OrderIn, db: Session = Depends(get_db)):
    if not db.get(models.Customer,data.customer_id): raise HTTPException(404,"Customer not found")
    total=Decimal("0"); lines=[]
    for item in data.items:
        p=db.get(models.Product,item.product_id)
        if not p or not p.active: raise HTTPException(400,"Invalid or inactive product")
        if p.stock < item.quantity: raise HTTPException(400,f"Insufficient stock for {p.name}")
        total += p.price * item.quantity; lines.append((p,item.quantity))
    order=models.Order(customer_id=data.customer_id,total=total,status="Pending"); db.add(order); db.flush()
    for p,qty in lines:
        p.stock -= qty
        order.items.append(models.OrderItem(product_id=p.id,quantity=qty,unit_price=p.price))
        db.add(models.InventoryMovement(product_id=p.id,movement="OUT",quantity=qty,note=f"Order #{order.id}"))
    audit(db,"CREATE","Order",order.id,f"Total {total}"); db.commit()
    return {"id":order.id,"total":float(total),"status":order.status}

@app.patch("/api/orders/{id}/status")
def update_order_status(id:int,data:schemas.StatusIn,db:Session=Depends(get_db)):
    obj=db.get(models.Order,id)
    if not obj: raise HTTPException(404,"Order not found")
    if data.status not in ["Pending","Processing","Completed","Cancelled"]: raise HTTPException(400,"Invalid status")
    obj.status=data.status; audit(db,"STATUS CHANGE","Order",id,data.status); db.commit(); return {"id":id,"status":obj.status}

@app.get("/api/dashboard")
def dashboard(db:Session=Depends(get_db)):
    customers=db.query(models.Customer).count(); products=db.query(models.Product).count()
    orders=db.query(models.Order).all()
    valid=[o for o in orders if o.status!="Cancelled"]
    revenue=sum((Decimal(o.total or 0) for o in valid),Decimal(0))
    low=db.query(models.Product).filter(models.Product.stock<=models.Product.min_stock).all()
    status={s:sum(1 for o in orders if o.status==s) for s in ["Pending","Processing","Completed","Cancelled"]}
    top=db.query(models.Product.name,func.sum(models.OrderItem.quantity).label("qty"),func.sum(models.OrderItem.quantity*models.OrderItem.unit_price).label("sales")).join(models.OrderItem).group_by(models.Product.id).order_by(func.sum(models.OrderItem.quantity).desc()).limit(5).all()
    recent=sorted(orders,key=lambda o:o.id,reverse=True)[:7]
    return {"customers":customers,"products":products,"orders":len(orders),"revenue":float(revenue),"pending":status["Pending"],"completed":status["Completed"],"low_stock":len(low),"out_of_stock":db.query(models.Product).filter(models.Product.stock==0).count(),"completion_rate":round(status["Completed"]/len(orders)*100,1) if orders else 0,"average_order_value":float(revenue/len(valid)) if valid else 0,"statuses":status,"top_products":[{"name":n,"quantity":int(q or 0),"revenue":float(s or 0)} for n,q,s in top],"recent":[{"id":o.id,"customer":o.customer.name,"date":o.created_at,"total":float(o.total or 0),"status":o.status,"items":len(o.items)} for o in recent],"low_stock_items":[{"id":p.id,"name":p.name,"stock":p.stock,"min_stock":p.min_stock} for p in low]}

@app.get("/api/inventory/movements")
def movements(db:Session=Depends(get_db)):
    rows=db.query(models.InventoryMovement).order_by(models.InventoryMovement.id.desc()).limit(100).all()
    return [{"id":r.id,"product_id":r.product_id,"product":db.get(models.Product,r.product_id).name,"movement":r.movement,"quantity":r.quantity,"note":r.note,"date":r.created_at} for r in rows]

@app.post("/api/inventory/movements")
def movement(data:schemas.MovementIn,db:Session=Depends(get_db)):
    p=db.get(models.Product,data.product_id)
    if not p: raise HTTPException(404,"Product not found")
    if data.movement not in ["IN","OUT"]: raise HTTPException(400,"Movement must be IN or OUT")
    if data.movement=="OUT" and p.stock<data.quantity: raise HTTPException(400,"Insufficient stock")
    p.stock += data.quantity if data.movement=="IN" else -data.quantity
    row=models.InventoryMovement(**data.model_dump()); db.add(row); audit(db,"STOCK "+data.movement,"Product",p.id,data.note); db.commit(); return {"stock":p.stock}

@app.get("/api/production")
def production(db:Session=Depends(get_db)):
    rows=db.query(models.ProductionBatch).order_by(models.ProductionBatch.id.desc()).all()
    return [{"id":r.id,"product":db.get(models.Product,r.product_id).name,"product_id":r.product_id,"planned":r.planned,"produced":r.produced,"wastage":r.wastage,"status":r.status,"date":r.production_date} for r in rows]

@app.post("/api/production")
def create_batch(data:schemas.BatchIn,db:Session=Depends(get_db)):
    if not db.get(models.Product,data.product_id): raise HTTPException(404,"Product not found")
    row=models.ProductionBatch(**data.model_dump()); db.add(row)
    if data.status=="Completed" and data.produced>0:
        p=db.get(models.Product,data.product_id); p.stock += data.produced
        db.add(models.InventoryMovement(product_id=p.id,movement="IN",quantity=data.produced,note="Completed production batch"))
    db.flush(); audit(db,"CREATE","ProductionBatch",row.id); db.commit(); return {"id":row.id}

@app.get("/api/audit")
def audit_logs(db:Session=Depends(get_db)):
    return [{"id":r.id,"action":r.action,"entity":r.entity,"record_id":r.record_id,"details":r.details,"actor":r.actor,"date":r.created_at} for r in db.query(models.AuditLog).order_by(models.AuditLog.id.desc()).limit(300).all()]

@app.get("/api/invoices")
def invoices(db:Session=Depends(get_db)):
    return [{"id":r.id,"order_id":r.order_id,"invoice_number":r.invoice_number,"subtotal":float(r.subtotal),"tax":float(r.tax),"total":float(r.total),"gst_rate":float(r.gst_rate),"payment_status":r.payment_status,"date":r.created_at} for r in db.query(models.Invoice).order_by(models.Invoice.id.desc()).all()]

@app.post("/api/invoices/{order_id}")
def create_invoice(order_id:int,gst_rate:float=5,db:Session=Depends(get_db)):
    o=db.get(models.Order,order_id)
    if not o: raise HTTPException(404,"Order not found")
    if db.query(models.Invoice).filter_by(order_id=order_id).first(): raise HTTPException(409,"Invoice already exists")
    sub=Decimal(o.total or 0); tax=(sub*Decimal(str(gst_rate))/100).quantize(Decimal("0.01"))
    inv=models.Invoice(order_id=order_id,invoice_number=f"SF-{datetime.now():%Y%m%d}-{order_id:04d}",gst_rate=gst_rate,subtotal=sub,tax=tax,total=sub+tax)
    db.add(inv); audit(db,"GENERATE","Invoice",order_id,inv.invoice_number); db.commit(); return {"invoice_number":inv.invoice_number,"subtotal":float(sub),"tax":float(tax),"total":float(sub+tax)}

@app.get("/api/dispatch")
def dispatches(db:Session=Depends(get_db)):
    rows=db.query(models.Dispatch).order_by(models.Dispatch.id.desc()).all()
    return [{"id":r.id,"order_id":r.order_id,"tracking_reference":r.tracking_reference,"status":r.status,"delivery_address":r.delivery_address,"date":r.dispatch_date} for r in rows]

@app.post("/api/dispatch")
def create_dispatch(order_id:int,tracking_reference:str="",delivery_address:str="",db:Session=Depends(get_db)):
    if not db.get(models.Order,order_id): raise HTTPException(404,"Order not found")
    row=models.Dispatch(order_id=order_id,tracking_reference=tracking_reference,delivery_address=delivery_address); db.add(row); db.flush(); audit(db,"CREATE","Dispatch",row.id); db.commit(); return {"id":row.id}

@app.get("/api/reports/sales.csv")
def sales_csv(db:Session=Depends(get_db)):
    from fastapi.responses import StreamingResponse
    import io,csv
    out=io.StringIO(); w=csv.writer(out); w.writerow(["Order ID","Customer","Date","Status","Total"])
    for o in db.query(models.Order).order_by(models.Order.id):
        w.writerow([o.id,o.customer.name,o.created_at,o.status,float(o.total or 0)])
    out.seek(0); return StreamingResponse(iter([out.getvalue()]),media_type="text/csv",headers={"Content-Disposition":"attachment; filename=snackflow_sales.csv"})
