from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List
import requests

app = FastAPI(title="Billing Service")

# -----------------------
# MODELOS
# -----------------------
class Item(BaseModel):
    product_id: str
    quantity: int

class FacturaCreate(BaseModel):
    customer_name: str
    items: List[Item]

class ItemResponse(Item):
    product_name: str
    unit_price: int
    line_total: int

class FacturaResponse(BaseModel):
    id: str
    customer_name: str
    status: str
    total: int
    items: List[ItemResponse]

# -----------------------
# BASE DE DATOS EN MEMORIA
# -----------------------
FACTURAS = {}
FACTURA_ID_COUNTER = 1

# -----------------------
# ENDPOINTS
# -----------------------
@app.post("/billing/facturas", response_model=FacturaResponse, status_code=201)
def crear_factura(factura: FacturaCreate):
    global FACTURA_ID_COUNTER

    # Armar payload para inventory-service
    payload = {
        "customer_name": factura.customer_name,
        "items": [item.dict() for item in factura.items]
    }

    try:
        response = requests.post("http://localhost:7000/inventory/reserve", json=payload)
        response.raise_for_status()
    except requests.HTTPError as e:
        if response.status_code == 409:
            raise HTTPException(status_code=409, detail="Stock insuficiente")
        raise HTTPException(status_code=500, detail=f"Error en inventory: {str(e)}")
    except requests.RequestException as e:
        raise HTTPException(status_code=500, detail=f"No se pudo conectar con inventory: {str(e)}")

    reservation_id = response.json().get("reservation_id")

    # Construcción de la factura
    items_detalle = []
    total = 0
    for item in factura.items:
        inv_data = requests.get(f"http://localhost:7000/inventory/{item.product_id}").json()
        line_total = inv_data["unit_price"] * item.quantity
        total += line_total
        items_detalle.append(
            ItemResponse(
                product_id=item.product_id,
                quantity=item.quantity,
                product_name=inv_data["product_name"],
                unit_price=inv_data["unit_price"],
                line_total=line_total
            )
        )

    factura_id = f"fac-{FACTURA_ID_COUNTER}"
    FACTURA_ID_COUNTER += 1

    factura_guardada = FacturaResponse(
        id=factura_id,
        customer_name=factura.customer_name,
        status="committed",
        total=total,
        items=items_detalle
    )

    # Guardar en memoria
    FACTURAS[factura_id] = factura_guardada.dict()
    FACTURAS[factura_id]["reservation_id"] = reservation_id

    return factura_guardada


@app.get("/billing/facturas/{factura_id}", response_model=FacturaResponse)
def obtener_factura(factura_id: str):
    factura = FACTURAS.get(factura_id)
    if not factura:
        raise HTTPException(status_code=404, detail="Factura no encontrada")
    return factura


@app.post("/billing/facturas/{factura_id}/imprimir")
def imprimir_factura(factura_id: str):
    if factura_id not in FACTURAS:
        raise HTTPException(status_code=404, detail="Factura no encontrada")
    return {"status": "printing_queued"}

