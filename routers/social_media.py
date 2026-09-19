from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional

import instagram_poster
import telegram_poster
import threads_poster
import whatsapp_status
import linkedin_writer
import youtube_writer
import social_scheduler
import social_analytics

router = APIRouter()


class InstagramPostRequest(BaseModel):
    image_path: str = Field(..., min_length=1)
    topic: str = Field(..., min_length=1)
    mood: str = Field(default="happy", max_length=30)


class TelegramPostRequest(BaseModel):
    topic: str = Field(..., min_length=1)
    post_type: str = Field(default="general", max_length=20)


class ThreadsPostRequest(BaseModel):
    topic: str = Field(..., min_length=1)
    style: str = Field(default="casual", max_length=20)


class WhatsAppStatusRequest(BaseModel):
    topic: str = Field(..., min_length=1)
    category: str = Field(default="general", max_length=20)


class LinkedInPostRequest(BaseModel):
    topic: str = Field(..., min_length=1)
    tone: str = Field(default="professional", max_length=20)


class YouTubePackageRequest(BaseModel):
    topic: str = Field(..., min_length=1)
    video_type: str = Field(default="tutorial", max_length=20)


class SchedulePostRequest(BaseModel):
    platform: str = Field(..., min_length=1)
    content: str = Field(..., min_length=1)
    schedule_date: str = Field(..., min_length=1)
    schedule_time: str = Field(..., min_length=1)
    image_path: Optional[str] = None


class GenerateScheduledContentRequest(BaseModel):
    topic: str = Field(..., min_length=1)
    platform: str = Field(..., min_length=1)
    mood: str = Field(default="motivational", max_length=30)


@router.post("/instagram/post", status_code=status.HTTP_200_OK)
def post_instagram(req: InstagramPostRequest):
    try:
        instagram_poster.post_to_instagram(image_path=req.image_path, topic=req.topic, mood=req.mood)
        return {"status": "success", "message": "Instagram post sent."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Instagram post failed: {str(e)}")


@router.post("/telegram/post", status_code=status.HTTP_200_OK)
def post_telegram(req: TelegramPostRequest):
    try:
        content, success = telegram_poster.generate_and_post(topic=req.topic, post_type=req.post_type)
        if not success:
            raise HTTPException(status_code=500, detail="Telegram post failed.")
        return {"status": "success", "content": content}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Telegram post failed: {str(e)}")


@router.post("/threads/post", status_code=status.HTTP_200_OK)
def post_threads(req: ThreadsPostRequest):
    try:
        content = threads_poster.generate_threads_post(topic=req.topic, style=req.style)
        success, msg = threads_poster.post_to_threads(content)
        return {"status": "success" if success else "fallback", "message": msg, "content": content}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Threads post failed: {str(e)}")


@router.post("/whatsapp/status", status_code=status.HTTP_200_OK)
def generate_whatsapp_status(req: WhatsAppStatusRequest):
    try:
        content = whatsapp_status.generate_status(topic=req.topic, category=req.category)
        return {"status": "success", "content": content}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"WhatsApp status generation failed: {str(e)}")


@router.post("/linkedin/post", status_code=status.HTTP_200_OK)
def generate_linkedin_post(req: LinkedInPostRequest):
    try:
        content = linkedin_writer.write_general_post(topic=req.topic, tone=req.tone)
        return {"status": "success", "content": content}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"LinkedIn post generation failed: {str(e)}")


@router.post("/youtube/package", status_code=status.HTTP_200_OK)
def generate_youtube_package(req: YouTubePackageRequest):
    try:
        result = youtube_writer.generate_video_package(topic=req.topic, video_type=req.video_type)
        return {"status": "success", "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"YouTube package generation failed: {str(e)}")


@router.post("/scheduler/schedule", status_code=status.HTTP_201_CREATED)
def add_scheduled_post(req: SchedulePostRequest):
    try:
        social_scheduler.add_scheduled_post(
            platform=req.platform, content=req.content,
            schedule_date=req.schedule_date, schedule_time=req.schedule_time,
            image_path=req.image_path
        )
        return {"status": "success", "message": "Post scheduled."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Scheduling failed: {str(e)}")


@router.get("/scheduler/posts", response_model=List[Dict[str, Any]])
def get_scheduled_posts():
    try:
        posts = social_scheduler.get_scheduled_posts()
        return [
            {"id": p[0], "platform": p[1], "content": p[2], "image_path": p[3],
             "schedule_time": p[4], "schedule_date": p[5], "status": p[6], "date_added": p[7]}
            for p in posts
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch scheduled posts: {str(e)}")


@router.delete("/scheduler/posts/{post_id}", status_code=status.HTTP_200_OK)
def delete_scheduled_post(post_id: int):
    try:
        social_scheduler.delete_scheduled_post(post_id)
        return {"status": "success", "message": "Post deleted."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete post: {str(e)}")


@router.post("/scheduler/generate", status_code=status.HTTP_200_OK)
def generate_scheduled_content(req: GenerateScheduledContentRequest):
    try:
        content = social_scheduler.generate_post_content(topic=req.topic, platform=req.platform, mood=req.mood)
        return {"status": "success", "content": content}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Content generation failed: {str(e)}")


@router.get("/analytics/instagram", response_model=Dict[str, Any])
def get_instagram_analytics():
    try:
        stats = social_analytics.get_instagram_stats()
        if "error" in stats:
            raise HTTPException(status_code=500, detail=stats["error"])
        return stats
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analytics failed: {str(e)}")


@router.get("/analytics/followers/check", response_model=Dict[str, Any])
def check_followers():
    try:
        result = social_analytics.detect_unfollowers()
        if "error" in result:
            raise HTTPException(status_code=500, detail=result["error"])
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Follower check failed: {str(e)}")


@router.get("/analytics/history", response_model=List[Dict[str, Any]])
def get_analytics_history():
    try:
        history = social_analytics.get_follower_history()
        return [{"platform": row[0], "followers": row[1], "following": row[2], "timestamp": row[3]} for row in history]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"History fetch failed: {str(e)}")