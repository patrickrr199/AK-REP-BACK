from fastapi import APIRouter, Depends, HTTPException

from auth import get_current_user
from db import get_connection

router = APIRouter()


# Requires authentication; only the account owner or an admin may read a
# record. The stored password is never returned.
@router.get("/users/{user_id}")
def get_user(user_id: int, current_user: dict = Depends(get_current_user)):
    if current_user.get("role") != "admin" and current_user["sub"] != user_id:
        raise HTTPException(status_code=403, detail="Forbidden")
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, email, role, created_at FROM users WHERE id = %s", (user_id,))
    r = cur.fetchone()
    cur.close()
    conn.close()
    if not r:
        return {"error": "not found"}
    return {"id": r[0], "email": r[1], "role": r[2], "created_at": str(r[3])}
