from fastapi import APIRouter
from mobile_money import sync_transactions, get_transactions, get_summary

router = APIRouter()


@router.get("/summary")
async def money_summary():
    result = get_summary()
    return {**result, "status": "ok"}


@router.get("/transactions")
async def money_transactions(limit: int = 20):
    rows = get_transactions(limit)
    result = []
    for r in rows:
        result.append({
            "id": r[0], "type": r[1], "amount": r[2],
            "sender": r[3], "recipient": r[4], "balance": r[5],
            "timestamp": r[6], "raw_message": r[7],
        })
    return {"transactions": result, "status": "ok"}


@router.post("/sync")
async def sync_money():
    new_count = sync_transactions()
    return {"new_transactions": new_count, "status": "ok"}