from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List

app = FastAPI(title="Mock Inventory Service")

# -----------------------
# INVENTARIO EN MEMORIA
# -----------------------
INVENTARIO = {
    "sku-001": {"product_name": "Lapiz", "stock": 10, "unit_price": 1200},
    "sku-005": {"product_name": "Cuaderno", "stock": 5, "unit_price": 1200},
}

# -----------------------
# MODELOS
# -----------------------
class ItemRequest(BaseModel):
    product_id: str
    quantity: int

class ReservationRequest(BaseModel):
    customer_name: str
    items: List[ItemRequest]

# -----------------------
# ENDPOINTS
# -----------------------
@app.post("/inventory/reserve")
def reserve_items(request: ReservationRequest):
    # Validar stock
    for item in request.items:
        if item.product_id not in INVENTARIO:
            raise HTTPException(status_code=404, detail=f"Producto {item.product_id} no encontrado")
        if INVENTARIO[item.product_id]["stock"] < item.quantity:
            raise HTTPException(status_code=409, detail=f"Stock insuficiente para {item.product_id}")

    # Descontar stock
    for item in request.items:
        INVENTARIO[item.product_id]["stock"] -= item.quantity

    # Simular id de reserva
    reservation_id = f"res-{request.customer_name.replace(' ', '').lower()}"

    return {"reservation_id": reservation_id}

@app.get("/inventory/{product_id}")
def get_product(product_id: str):
    if product_id not in INVENTARIO:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return INVENTARIO[product_id]
