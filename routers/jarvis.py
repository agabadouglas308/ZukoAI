from fastapi import APIRouter, HTTPException, status, Request, Depends, Header, Query
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import sqlite3
import hashlib
import hmac
import secrets
import time
from datetime import datetime, timedelta
from config import (
    JARVIS_FOUNDER_KEY, JARVIS_PEPPER,
    JARVIS_LOCKOUT_THRESHOLD, JARVIS_LOCKOUT_MINUTES
)

router = APIRouter()


def setup_database():
    conn = sqlite3.connect("jarvis.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS access_keys (
            id           INTEGER PRIMARY KEY,
            key_hash     TEXT UNIQUE NOT NULL,
            role         TEXT NOT NULL,
            label        TEXT,
            created_by   TEXT,
            created_at   TEXT,
            expires_at   TEXT,
            is_active    INTEGER DEFAULT 1,
            last_used    TEXT,
            failed_attempts INTEGER DEFAULT 0,
            locked_until TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS audit_log (
            id           INTEGER PRIMARY KEY,
            timestamp    TEXT NOT NULL,
            key_hash     TEXT,
            role         TEXT,
            action       TEXT NOT NULL,
            detail       TEXT,
            ip_address   TEXT,
            status       TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS rate_limits (
            key_hash     TEXT PRIMARY KEY,
            window_start INTEGER,
            request_count INTEGER
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS ip_lockouts (
            ip_address   TEXT PRIMARY KEY,
            failed_count INTEGER DEFAULT 0,
            locked_until TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS invitations (
            id           INTEGER PRIMARY KEY,
            code         TEXT UNIQUE NOT NULL,
            role         TEXT NOT NULL,
            email        TEXT,
            created_by   TEXT,
            created_at   TEXT,
            expires_at   TEXT,
            used         INTEGER DEFAULT 0,
            used_by_key  TEXT
        )
    """)
    conn.commit()
    conn.close()


setup_database()

ROLES = {
    "owner":  {"create_keys": True,  "revoke_keys": True,  "manage_roles": True,  "view_audit": True,  "execute_commands": True,  "rate_limit": 1000},
    "admin":  {"create_keys": True,  "revoke_keys": False, "manage_roles": False, "view_audit": True,  "execute_commands": True,  "rate_limit": 100},
    "member": {"create_keys": False, "revoke_keys": False, "manage_roles": False, "view_audit": False, "execute_commands": True,  "rate_limit": 30},
    "user":   {"create_keys": False, "revoke_keys": False, "manage_roles": False, "view_audit": False, "execute_commands": False, "rate_limit": 10},
}

RATE_LIMIT_WINDOW = 60


def hash_key(key: str) -> str:
    return hmac.new(JARVIS_PEPPER.encode(), key.encode(), hashlib.sha256).hexdigest()


def log_audit(key_hash, role, action, detail, ip_address, status):
    conn = sqlite3.connect("jarvis.db")
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO audit_log (timestamp, key_hash, role, action, detail, ip_address, status)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (datetime.now().isoformat(), key_hash, role, action, detail, ip_address, status))
    conn.commit()
    conn.close()


def check_rate_limit(key_hash: str, role: str) -> bool:
    current_time = int(time.time())
    limit = ROLES.get(role, ROLES["user"])["rate_limit"]
    conn = sqlite3.connect("jarvis.db")
    cursor = conn.cursor()
    cursor.execute("SELECT window_start, request_count FROM rate_limits WHERE key_hash = ?", (key_hash,))
    row = cursor.fetchone()
    if row:
        window_start, count = row
        if current_time - window_start >= RATE_LIMIT_WINDOW:
            cursor.execute("UPDATE rate_limits SET window_start = ?, request_count = 1 WHERE key_hash = ?", (current_time, key_hash))
            conn.commit()
            conn.close()
            return True
        elif count >= limit:
            conn.close()
            return False
        else:
            cursor.execute("UPDATE rate_limits SET request_count = request_count + 1 WHERE key_hash = ?", (key_hash,))
            conn.commit()
            conn.close()
            return True
    else:
        cursor.execute("INSERT INTO rate_limits (key_hash, window_start, request_count) VALUES (?, ?, 1)", (key_hash, current_time))
        conn.commit()
        conn.close()
        return True


def get_key_role(key: str) -> Optional[str]:
    key_hash = hash_key(key)
    conn = sqlite3.connect("jarvis.db")
    cursor = conn.cursor()
    cursor.execute("""
        SELECT role, is_active, expires_at, failed_attempts, locked_until
        FROM access_keys WHERE key_hash = ? AND is_active = 1
    """, (key_hash,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return None
    role, is_active, expires_at, failed, locked_until = row
    if locked_until and datetime.fromisoformat(locked_until) > datetime.now():
        return None
    if expires_at and datetime.fromisoformat(expires_at) < datetime.now():
        return None
    conn = sqlite3.connect("jarvis.db")
    cursor = conn.cursor()
    cursor.execute("UPDATE access_keys SET last_used = ? WHERE key_hash = ?", (datetime.now().isoformat(), key_hash))
    conn.commit()
    conn.close()
    return role


def verify_key(key: str) -> Optional[str]:
    if hmac.compare_digest(key, JARVIS_FOUNDER_KEY):
        return "owner"
    return get_key_role(key)


def check_ip_lockout(ip: str) -> bool:
    conn = sqlite3.connect("jarvis.db")
    cursor = conn.cursor()
    cursor.execute("SELECT failed_count, locked_until FROM ip_lockouts WHERE ip_address = ?", (ip,))
    row = cursor.fetchone()
    conn.close()
    if row and row[1]:
        if datetime.fromisoformat(row[1]) > datetime.now():
            return True
    return False


def record_failed_attempt(ip: str):
    conn = sqlite3.connect("jarvis.db")
    cursor = conn.cursor()
    cursor.execute("SELECT failed_count, locked_until FROM ip_lockouts WHERE ip_address = ?", (ip,))
    row = cursor.fetchone()
    if row:
        count, _ = row
        count += 1
        if count >= JARVIS_LOCKOUT_THRESHOLD:
            locked_until = (datetime.now() + timedelta(minutes=JARVIS_LOCKOUT_MINUTES)).isoformat()
            cursor.execute("UPDATE ip_lockouts SET failed_count = ?, locked_until = ? WHERE ip_address = ?", (count, locked_until, ip))
        else:
            cursor.execute("UPDATE ip_lockouts SET failed_count = ? WHERE ip_address = ?", (count, ip))
    else:
        cursor.execute("INSERT INTO ip_lockouts (ip_address, failed_count, locked_until) VALUES (?, 1, NULL)", (ip,))
    conn.commit()
    conn.close()


def clear_failed_attempts(ip: str):
    conn = sqlite3.connect("jarvis.db")
    cursor = conn.cursor()
    cursor.execute("DELETE FROM ip_lockouts WHERE ip_address = ?", (ip,))
    conn.commit()
    conn.close()


def send_invite_email(email: str, code: str, role: str):
    try:
        from email_agent import send_email
        send_email(email, "Zuko Invitation", f"You have been invited to Zuko as {role}. Your invite code is {code}.")
        return True
    except Exception as e:
        print(f"Failed to send invite email: {e}")
        return False


class ActivateRequest(BaseModel):
    key: str = Field(..., min_length=1)

class CreateKeyRequest(BaseModel):
    key: str = Field(..., min_length=1)
    role: str = Field(..., pattern="^(owner|admin|member|user)$")
    label: Optional[str] = Field(default=None, max_length=100)
    expires_in_days: Optional[int] = Field(default=None, ge=1, le=36500)

class RevokeKeyRequest(BaseModel):
    key: str = Field(..., min_length=1)
    revoker_key: str = Field(..., min_length=1)

class ExecuteCommandRequest(BaseModel):
    key: str = Field(..., min_length=1)
    command: str = Field(..., min_length=1, max_length=500)

class InviteRequest(BaseModel):
    email: str = Field(..., min_length=3)
    role: str = Field(..., pattern="^(admin|member|user)$")
    expires_in_days: int = Field(default=7, ge=1, le=30)

class RedeemInviteRequest(BaseModel):
    invite_code: str = Field(..., min_length=1)


@router.post("/activate", status_code=200)
def activate_jarvis(req: ActivateRequest, request: Request):
    ip = request.client.host if request.client else "unknown"
    if check_ip_lockout(ip):
        raise HTTPException(status_code=429, detail="IP is temporarily locked due to too many failed attempts.")
    role = verify_key(req.key)
    if not role:
        record_failed_attempt(ip)
        raise HTTPException(status_code=401, detail="Invalid access key")
    clear_failed_attempts(ip)
    if not check_rate_limit(hash_key(req.key), role):
        raise HTTPException(status_code=429, detail="Rate limit exceeded.")
    log_audit(hash_key(req.key), role, "activate", "Jarvis mode activated", ip, "success")
    return {"status": "success", "role": role, "permissions": ROLES[role]}


@router.post("/keys/create", status_code=201)
def create_access_key(req: CreateKeyRequest, request: Request):
    creator_role = verify_key(req.key)
    if not creator_role or not ROLES[creator_role]["create_keys"]:
        raise HTTPException(status_code=403, detail="Insufficient permissions to create keys")
    new_key = secrets.token_urlsafe(32)
    key_hash = hash_key(new_key)
    expires_at = None
    if req.expires_in_days:
        expires_at = (datetime.now() + timedelta(days=req.expires_in_days)).isoformat()
    conn = sqlite3.connect("jarvis.db")
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO access_keys (key_hash, role, label, created_by, created_at, expires_at, is_active)
        VALUES (?, ?, ?, ?, ?, ?, 1)
    """, (key_hash, req.role, req.label or "unnamed", req.key[:10] + "...", datetime.now().isoformat(), expires_at))
    conn.commit()
    conn.close()
    log_audit(hash_key(req.key), creator_role, "create_key", f"Created {req.role} key for {req.label}", request.client.host, "success")
    return {"status": "success", "key": new_key, "role": req.role, "expires_at": expires_at}


@router.post("/keys/revoke", status_code=200)
def revoke_access_key(req: RevokeKeyRequest, request: Request):
    revoker_role = verify_key(req.revoker_key)
    if not revoker_role or not ROLES[revoker_role]["revoke_keys"]:
        raise HTTPException(status_code=403, detail="Insufficient permissions to revoke keys")
    if hmac.compare_digest(req.key, JARVIS_FOUNDER_KEY):
        raise HTTPException(status_code=400, detail="Cannot revoke founder key")
    key_hash = hash_key(req.key)
    conn = sqlite3.connect("jarvis.db")
    cursor = conn.cursor()
    cursor.execute("UPDATE access_keys SET is_active = 0 WHERE key_hash = ?", (key_hash,))
    conn.commit()
    conn.close()
    log_audit(hash_key(req.revoker_key), revoker_role, "revoke_key", f"Revoked key {req.key[:10]}...", request.client.host, "success")
    return {"status": "success", "message": "Key revoked."}


@router.get("/audit", response_model=List[Dict[str, Any]])
def get_audit_log(key: str = None, limit: int = 20):
    role = verify_key(key or "")
    if not role or not ROLES[role]["view_audit"]:
        raise HTTPException(status_code=403, detail="Insufficient permissions to view audit log")
    conn = sqlite3.connect("jarvis.db")
    cursor = conn.cursor()
    cursor.execute("""
        SELECT timestamp, role, action, detail, ip_address, status
        FROM audit_log ORDER BY timestamp DESC LIMIT ?
    """, (limit,))
    entries = cursor.fetchall()
    conn.close()
    return [{"timestamp": e[0], "role": e[1], "action": e[2], "detail": e[3], "ip_address": e[4], "status": e[5]} for e in entries]


@router.post("/command", status_code=200)
def execute_command(req: ExecuteCommandRequest, request: Request):
    role = verify_key(req.key)
    if not role:
        raise HTTPException(status_code=401, detail="Invalid access key")
    if not ROLES[role]["execute_commands"]:
        raise HTTPException(status_code=403, detail="Insufficient permissions to execute commands")
    if not check_rate_limit(hash_key(req.key), role):
        raise HTTPException(status_code=429, detail="Rate limit exceeded.")
    log_audit(hash_key(req.key), role, "execute", f"Command: {req.command[:50]}", request.client.host, "success")
    return {"status": "success", "role": role, "response": f"Jarvis: {req.command} processed with {role} privileges."}


@router.get("/keys", response_model=List[Dict[str, Any]])
def list_keys(admin_key: str = Query(..., description="Admin/owner key")):
    role = verify_key(admin_key)
    if not role or not ROLES[role]["view_audit"]:
        raise HTTPException(status_code=403, detail="Insufficient permissions to view keys")
    conn = sqlite3.connect("jarvis.db")
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, role, label, created_by, created_at, expires_at, is_active, last_used
        FROM access_keys ORDER BY created_at DESC
    """)
    rows = cursor.fetchall()
    conn.close()
    return [{"id": r[0], "role": r[1], "label": r[2], "created_by": r[3],
             "created_at": r[4], "expires_at": r[5], "is_active": bool(r[6]),
             "last_used": r[7]} for r in rows]


@router.delete("/keys/{key_id}", status_code=200)
def force_revoke_key(key_id: int, admin_key: str = Query(..., description="Admin/owner key")):
    role = verify_key(admin_key)
    if not role or not ROLES[role]["revoke_keys"]:
        raise HTTPException(status_code=403, detail="Insufficient permissions to revoke keys")
    conn = sqlite3.connect("jarvis.db")
    cursor = conn.cursor()
    cursor.execute("UPDATE access_keys SET is_active = 0 WHERE id = ?", (key_id,))
    conn.commit()
    conn.close()
    log_audit(hash_key(admin_key), role, "force_revoke", f"Revoked key ID {key_id}", "system", "success")
    return {"status": "success", "message": f"Key {key_id} revoked."}


@router.post("/invites", status_code=201)
async def create_invite(req: InviteRequest, request: Request):
    creator_key = request.headers.get("X-Jarvis-Key")
    if not creator_key:
        raise HTTPException(status_code=400, detail="Missing creator key in X-Jarvis-Key header")
    creator_role = verify_key(creator_key)
    if not creator_role or not ROLES[creator_role]["create_keys"]:
        raise HTTPException(status_code=403, detail="Insufficient permissions to create invites")
    invite_code = secrets.token_urlsafe(8)
    expires_at = (datetime.now() + timedelta(days=req.expires_in_days)).isoformat()
    conn = sqlite3.connect("jarvis.db")
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO invitations (code, role, email, created_by, created_at, expires_at, used)
        VALUES (?, ?, ?, ?, ?, ?, 0)
    """, (invite_code, req.role, req.email, creator_role, datetime.now().isoformat(), expires_at))
    conn.commit()
    conn.close()
    sent = send_invite_email(req.email, invite_code, req.role)
    log_audit(hash_key(creator_key), creator_role, "create_invite", f"Invite for {req.email}", request.client.host, "success")
    return {"status": "success", "invite_code": invite_code, "email": req.email, "email_sent": sent, "expires_at": expires_at}


@router.post("/invites/redeem", status_code=200)
async def redeem_invite(req: RedeemInviteRequest, request: Request):
    conn = sqlite3.connect("jarvis.db")
    cursor = conn.cursor()
    cursor.execute("SELECT id, code, role, email, expires_at, used FROM invitations WHERE code = ?", (req.invite_code,))
    invite = cursor.fetchone()
    if not invite:
        conn.close()
        raise HTTPException(status_code=404, detail="Invalid invite code")
    invite_id, code, role, email, expires_at, used = invite
    if used:
        conn.close()
        raise HTTPException(status_code=400, detail="Invite already used")
    if datetime.fromisoformat(expires_at) < datetime.now():
        conn.close()
        raise HTTPException(status_code=400, detail="Invite expired")
    new_key = secrets.token_urlsafe(32)
    key_hash = hash_key(new_key)
    cursor.execute("""
        INSERT INTO access_keys (key_hash, role, label, created_by, created_at, expires_at, is_active)
        VALUES (?, ?, ?, ?, ?, ?, 1)
    """, (key_hash, role, f"Invite {email}", "invite", datetime.now().isoformat(), None))
    cursor.execute("UPDATE invitations SET used = 1, used_by_key = ? WHERE id = ?", (key_hash, invite_id))
    conn.commit()
    conn.close()
    log_audit(key_hash, role, "redeem_invite", f"Invite {code} redeemed", request.client.host, "success")
    return {"status": "success", "key": new_key, "role": role, "label": f"Invite {email}"}