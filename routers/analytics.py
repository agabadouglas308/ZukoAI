from fastapi import APIRouter, HTTPException, status
from typing import List, Dict, Any
import social_analytics

router = APIRouter()


@router.get("/stats", response_model=Dict[str, Any])
def get_instagram_stats_endpoint():
    try:
        stats = social_analytics.get_instagram_stats()
        if "error" in stats:
            raise HTTPException(status_code=500, detail=stats["error"])
        return stats
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get Instagram stats: {str(e)}")


@router.get("/followers/check", response_model=Dict[str, Any])
def detect_unfollowers_endpoint():
    try:
        result = social_analytics.detect_unfollowers()
        if "error" in result:
            raise HTTPException(status_code=500, detail=result["error"])
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to detect follower changes: {str(e)}")


@router.get("/history", response_model=List[Dict[str, Any]])
def get_follower_history_endpoint():
    try:
        history = social_analytics.get_follower_history()
        return [
            {"platform": row[0], "followers": row[1], "following": row[2], "timestamp": row[3]}
            for row in history
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch history: {str(e)}")