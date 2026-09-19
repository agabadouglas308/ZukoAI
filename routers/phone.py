from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
from typing import Optional, List
import phone_caller

router = APIRouter()


class ContactCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    phone_number: str = Field(..., min_length=7, max_length=20)
    relationship: Optional[str] = Field(default="", max_length=100)


class CallRequest(BaseModel):
    phone_number: str = Field(..., min_length=7, max_length=20)
    contact_name: Optional[str] = Field(default="", max_length=100)


class PrepareRequest(BaseModel):
    contact_name: str = Field(..., min_length=1, max_length=100)
    purpose: str = Field(..., min_length=1, max_length=500)


@router.post("/contacts/add", status_code=status.HTTP_201_CREATED)
def add_contact_endpoint(contact: ContactCreate):
    try:
        phone_caller.add_contact(
            name=contact.name,
            phone_number=contact.phone_number,
            relationship=contact.relationship
        )
        return {"status": "success", "message": f"Contact '{contact.name}' added."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/contacts", response_model=List[dict])
def list_contacts_endpoint():
    try:
        contacts = phone_caller.get_contacts()
        return [
            {"id": row[0], "name": row[1], "phone_number": row[2],
             "relationship": row[3], "date_added": row[4]}
            for row in contacts
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/contacts/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_contact_endpoint(contact_id: int):
    try:
        phone_caller.delete_contact(contact_id)
        return {"status": "success", "message": f"Contact ID {contact_id} deleted."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/call", status_code=status.HTTP_200_OK)
def make_call_endpoint(call_req: CallRequest):
    try:
        success, message = phone_caller.make_call(
            phone_number=call_req.phone_number,
            contact_name=call_req.contact_name
        )
        if success:
            return {"status": "success", "message": message}
        raise HTTPException(status_code=500, detail=message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/log", response_model=List[dict])
def get_call_log_endpoint():
    try:
        log = phone_caller.get_call_log()
        return [
            {"id": row[0], "contact_name": row[1], "phone_number": row[2],
             "call_type": row[3], "duration": row[4], "timestamp": row[5]}
            for row in log
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/prepare", response_model=dict)
def prepare_call_message_endpoint(prep_req: PrepareRequest):
    try:
        message = phone_caller.prepare_call_message(
            contact_name=prep_req.contact_name,
            purpose=prep_req.purpose
        )
        return {"status": "success", "message": message}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))