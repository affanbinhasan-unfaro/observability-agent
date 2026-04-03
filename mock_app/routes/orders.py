import asyncio
import random

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from db.connection import get_db
from mock_app.log_emitter import create_log_entry, emit_log

router = APIRouter()


class OrderCreate(BaseModel):
    item: str
    quantity: int
    price: float


@router.get("/api/orders")
async def list_orders(db: AsyncSession = Depends(get_db)) -> JSONResponse:
    await asyncio.sleep(random.uniform(0.01, 0.1))
    roll = random.random()

    if roll < 0.04:
        entry = create_log_entry(
            level="CRITICAL",
            service="order-service",
            endpoint="/api/orders",
            status_code=500,
            response_time_ms=random.uniform(300, 800),
            message="Data corruption detected in orders table",
            metadata={"error": "data_corruption"},
        )
        await emit_log(db, entry)
        return JSONResponse(status_code=500, content={"detail": "Data corruption detected"})

    if roll < 0.14:
        entry = create_log_entry(
            level="ERROR",
            service="order-service",
            endpoint="/api/orders",
            status_code=503,
            response_time_ms=random.uniform(200, 600),
            message="Order service unavailable: connection pool exhausted",
            metadata={"error": "pool_exhausted"},
        )
        await emit_log(db, entry)
        return JSONResponse(status_code=503, content={"detail": "Connection pool exhausted"})

    if roll < 0.22:
        entry = create_log_entry(
            level="ERROR",
            service="order-service",
            endpoint="/api/orders",
            status_code=500,
            response_time_ms=random.uniform(150, 400),
            message="Failed to fetch orders: transaction rollback",
            metadata={"error": "transaction_rollback"},
        )
        await emit_log(db, entry)
        return JSONResponse(status_code=500, content={"detail": "Transaction rollback"})

    entry = create_log_entry(
        level="INFO",
        service="order-service",
        endpoint="/api/orders",
        status_code=200,
        response_time_ms=random.uniform(15, 80),
        message="Orders listed successfully",
    )
    await emit_log(db, entry)
    return JSONResponse(content=[{"id": i, "item": f"item-{i}", "status": "pending"} for i in range(1, 4)])


@router.post("/api/orders", status_code=201)
async def create_order(order: OrderCreate, db: AsyncSession = Depends(get_db)) -> JSONResponse:
    await asyncio.sleep(random.uniform(0.01, 0.15))
    roll = random.random()

    if roll < 0.05:
        entry = create_log_entry(
            level="CRITICAL",
            service="order-service",
            endpoint="/api/orders",
            status_code=500,
            response_time_ms=random.uniform(400, 1000),
            message=f"Payment service unreachable for order {order.item}",
            metadata={"item": order.item, "error": "payment_unreachable"},
        )
        await emit_log(db, entry)
        return JSONResponse(status_code=500, content={"detail": "Payment service unreachable"})

    if roll < 0.18:
        entry = create_log_entry(
            level="ERROR",
            service="order-service",
            endpoint="/api/orders",
            status_code=500,
            response_time_ms=random.uniform(100, 300),
            message=f"Failed to create order: inventory check failed for {order.item}",
            metadata={"item": order.item, "error": "inventory_check_failed"},
        )
        await emit_log(db, entry)
        return JSONResponse(status_code=500, content={"detail": "Inventory check failed"})

    order_id = random.randint(1000, 9999)
    entry = create_log_entry(
        level="INFO",
        service="order-service",
        endpoint="/api/orders",
        status_code=201,
        response_time_ms=random.uniform(20, 150),
        message=f"Order {order_id} created for {order.item}",
        metadata={"order_id": order_id, "item": order.item, "quantity": order.quantity},
    )
    await emit_log(db, entry)
    return JSONResponse(
        status_code=201,
        content={"id": order_id, "item": order.item, "quantity": order.quantity, "status": "created"},
    )
