from fastapi import APIRouter, Depends, HTTPException, status
from typing import List
from bson import ObjectId
from core.database import get_db
from core.dependencies import require_role
from models.user import UserResponse
from pydantic import BaseModel

router = APIRouter(prefix="/api/users", tags=["Users"])

class RoleUpdate(BaseModel):
    role: str

def format_user(doc) -> dict:
    doc["id"] = str(doc["_id"])
    return doc

@router.get("", response_model=List[UserResponse])
async def get_all_users(current_user: dict = Depends(require_role(["admin"]))):
    db = get_db()
    cursor = db.users.find()
    users = await cursor.to_list(length=1000)
    return [format_user(u) for u in users]

@router.patch("/{user_id}/role")
async def update_user_role(
    user_id: str,
    update_data: RoleUpdate,
    current_user: dict = Depends(require_role(["admin"]))
):
    db = get_db()
    result = await db.users.update_one(
        {"_id": ObjectId(user_id)},
        {"$set": {"role": update_data.role}}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="User not found or no change made")
    return {"message": "Role updated"}

@router.delete("/{user_id}")
async def delete_user(
    user_id: str,
    current_user: dict = Depends(require_role(["admin"]))
):
    db = get_db()
    result = await db.users.delete_one({"_id": ObjectId(user_id)})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    return {"message": "User deleted"}

@router.get("/stats")
async def get_user_stats(current_user: dict = Depends(require_role(["admin"]))):
    db = get_db()
    total = await db.users.count_documents({})
    admins = await db.users.count_documents({"role": "admin"})
    managers = await db.users.count_documents({"role": "manager"})
    employees = await db.users.count_documents({"role": "employee"})
    return {
        "total": total,
        "admins": admins,
        "managers": managers,
        "employees": employees
    }
