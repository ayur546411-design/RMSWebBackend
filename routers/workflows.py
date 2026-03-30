from fastapi import APIRouter, Depends, HTTPException
from typing import List
from datetime import datetime
from bson import ObjectId
from core.database import get_db
from core.dependencies import require_role
from models.workflow import WorkflowCreate, WorkflowResponse

router = APIRouter(prefix="/api/workflows", tags=["Workflows"])

def format_workflow(doc) -> dict:
    doc["id"] = str(doc["_id"])
    doc["created_by"] = str(doc["created_by"])
    return doc

@router.get("", response_model=List[WorkflowResponse])
async def get_workflows(current_user: dict = Depends(require_role(["admin"]))):
    db = get_db()
    cursor = db.workflows.find()
    workflows = await cursor.to_list(length=500)
    return [format_workflow(w) for w in workflows]

@router.post("", response_model=WorkflowResponse)
async def create_workflow(
    workflow: WorkflowCreate,
    current_user: dict = Depends(require_role(["admin"]))
):
    db = get_db()
    doc = workflow.dict()
    doc["created_by"] = ObjectId(current_user["id"])
    doc["created_at"] = datetime.utcnow()
    doc["updated_at"] = datetime.utcnow()

    result = await db.workflows.insert_one(doc)
    doc["_id"] = result.inserted_id
    
    return format_workflow(doc)

@router.put("/{workflow_id}", response_model=WorkflowResponse)
async def update_workflow(
    workflow_id: str,
    workflow: WorkflowCreate,
    current_user: dict = Depends(require_role(["admin"]))
):
    db = get_db()
    doc = workflow.dict()
    doc["updated_at"] = datetime.utcnow()

    result = await db.workflows.update_one(
        {"_id": ObjectId(workflow_id)},
        {"$set": doc}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Workflow not found")
        
    updated = await db.workflows.find_one({"_id": ObjectId(workflow_id)})
    return format_workflow(updated)

@router.delete("/{workflow_id}")
async def delete_workflow(
    workflow_id: str,
    current_user: dict = Depends(require_role(["admin"]))
):
    db = get_db()
    result = await db.workflows.delete_one({"_id": ObjectId(workflow_id)})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Workflow not found")
    return {"message": "Workflow deleted"}
