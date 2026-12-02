from fastapi import APIRouter, Depends

from auth import require_admin
from db import get_connection

# Every route in this router requires a verified admin token.
router = APIRouter(dependencies=[Depends(require_admin)])


@router.get("/admin/users")
def list_users():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, email, role, created_at FROM users")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [{"id": r[0], "email": r[1], "role": r[2], "created_at": str(r[3])} for r in rows]



@router.get("/admin/orders")
def list_orders(status: str = ""):
    conn = get_connection()
    cur = conn.cursor()
    query = "SELECT id, buyer_id, product_id, quantity, status, created_at FROM orders"
    if status:
        query += " WHERE status = %s"
        cur.execute(query, (status,))
    else:
        cur.execute(query)
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [
        {"id": r[0], "buyer_id": r[1], "product_id": r[2], "quantity": r[3], "status": r[4], "created_at": str(r[5])}
        for r in rows
    ]
