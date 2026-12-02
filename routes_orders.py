from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request

from auth import get_current_user
from db import get_connection

router = APIRouter()


# Requires authentication. Non-admin callers can only list their own orders;
# admins may filter by any buyer or list all orders.
@router.get("/orders")
def list_orders(buyer_id: Optional[int] = None, current_user: dict = Depends(get_current_user)):
    if current_user.get("role") != "admin":
        if buyer_id is not None and buyer_id != current_user["sub"]:
            raise HTTPException(status_code=403, detail="Forbidden")
        buyer_id = current_user["sub"]
    conn = get_connection()
    cur = conn.cursor()
    if buyer_id is not None:
        cur.execute(
            """
            SELECT o.id, o.product_id, p.title, o.quantity, o.status, o.created_at
            FROM orders o JOIN products p ON p.id = o.product_id
            WHERE o.buyer_id = %s
            ORDER BY o.created_at DESC
            """,
            (buyer_id,),
        )
    else:
        cur.execute(
            """
            SELECT o.id, o.product_id, p.title, o.quantity, o.status, o.created_at
            FROM orders o JOIN products p ON p.id = o.product_id
            ORDER BY o.created_at DESC
            """
        )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [
        {
            "id": r[0],
            "product_id": r[1],
            "product_title": r[2],
            "quantity": r[3],
            "status": r[4],
            "created_at": str(r[5]),
        }
        for r in rows
    ]


@router.post("/orders")
async def create_order(request: Request, current_user: dict = Depends(get_current_user)):
    body = await request.json()
    buyer_id = body.get("buyer_id")
    if current_user.get("role") != "admin":
        # Orders may only be created for the authenticated caller.
        if buyer_id is not None and str(buyer_id) != str(current_user["sub"]):
            raise HTTPException(status_code=403, detail="Forbidden")
        buyer_id = current_user["sub"]
    elif buyer_id is None:
        buyer_id = current_user["sub"]
    product_id = body.get("product_id")
    quantity = body.get("quantity", 1)

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO orders (buyer_id, product_id, quantity, status) VALUES (%s, %s, %s, 'pending') RETURNING id",
        (buyer_id, product_id, quantity),
    )
    order_id = cur.fetchone()[0]
    conn.commit()
    cur.close()
    conn.close()
    return {"id": order_id}


# Requires authentication; only the order's buyer or an admin may read it.
@router.get("/orders/{order_id}")
def get_order(order_id: int, current_user: dict = Depends(get_current_user)):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT id, buyer_id, product_id, quantity, status, created_at FROM orders WHERE id = %s", (order_id,)
    )
    r = cur.fetchone()
    cur.close()
    conn.close()
    if not r:
        return {"error": "not found"}
    if current_user.get("role") != "admin" and r[1] != current_user["sub"]:
        raise HTTPException(status_code=403, detail="Forbidden")
    return {"id": r[0], "buyer_id": r[1], "product_id": r[2], "quantity": r[3], "status": r[4], "created_at": str(r[5])}
