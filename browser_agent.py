"""
Browser Automation agent.

Playwright's sync API is thread-bound, so all Playwright calls are
routed through a single dedicated runner thread. FastAPI can be
multi-threaded; the runner serialises access.
"""
import os
import time
import queue
import threading
import logging
from concurrent.futures import Future
from datetime import datetime
from typing import Optional, Dict, Any, List

try:
    import hitl_queue
except Exception:
    hitl_queue = None

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

SCREENSHOT_DIR = "browser_screenshots"

FORBIDDEN_DOMAINS = [
    "paypal.com", "stripe.com", "coinbase.com", "binance.com",
    "chase.com", "wellsfargo.com", "barclays.com",
]

SUBMIT_KEYWORDS = [
    "submit", "send application", "send", "apply now",
    "confirm", "purchase", "buy", "checkout", "pay",
    "post", "publish", "delete", "remove", "sign",
    "accept", "agree",
]

# ── Runner state ───────────────────────────────
_runner_thread: Optional[threading.Thread] = None
_runner_queue: Optional[queue.Queue] = None
_lock = threading.RLock()

_pw = None
_browser = None
_context = None
_page = None

_pending: Optional[Dict[str, Any]] = None
_last_application: Optional[Dict[str, Any]] = None


def _log_action(action: str, detail: str, ok: bool):
    try:
        import outcome_tracker
        outcome_tracker.record(
            feature=f"browser/{action}",
            outcome="success" if ok else "failure",
            duration_ms=0.0,
            error=None if ok else detail,
            role="system",
            input_summary=detail[:200],
        )
    except Exception:
        pass


def _url_is_forbidden(url: str) -> Optional[str]:
    lower = url.lower()
    for f in FORBIDDEN_DOMAINS:
        if f in lower:
            return f
    return None


def _matches_submit(text: str) -> Optional[str]:
    if not text:
        return None
    lower = text.lower().strip()
    for kw in SUBMIT_KEYWORDS:
        if kw in lower:
            return kw
    return None


def _ensure_dir():
    os.makedirs(SCREENSHOT_DIR, exist_ok=True)


def _derive_personal_info(info: Dict[str, str]) -> Dict[str, str]:
    """Expand a simple info dict with common aliases."""
    out = dict(info)
    full_name = info.get("name") or info.get("full_name") or info.get("fullname") or ""
    if full_name:
        parts = full_name.strip().split()
        if len(parts) >= 2:
            out.setdefault("first_name", parts[0])
            out.setdefault("firstname", parts[0])
            out.setdefault("last_name", " ".join(parts[1:]))
            out.setdefault("lastname", " ".join(parts[1:]))
    email = info.get("email")
    if email:
        out.setdefault("email_address", email)
    phone = info.get("phone")
    if phone:
        out.setdefault("phone_number", phone)
        out.setdefault("telephone", phone)
        out.setdefault("mobile", phone)
    return out


# ── Runner loop ────────────────────────────────
def _runner_loop(headless: bool, ready_future: Future):
    global _pw, _browser, _context, _page

    from playwright.sync_api import sync_playwright

    try:
        _pw = sync_playwright().start()

        launch_args = [
            "--disable-blink-features=AutomationControlled",
            "--no-sandbox",
            "--disable-dev-shm-usage",
        ]

        if not headless:
            # Headful on Wayland needs ozone platform hint
            launch_args += [
                "--ozone-platform-hint=auto",
                "--start-maximized",
                "--disable-features=UseOzonePlatform",
            ]

        _browser = _pw.chromium.launch(
            headless=headless,
            args=launch_args,
        )
        _context = _browser.new_context(
            viewport={"width": 1280, "height": 900},
            user_agent=(
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
            ),
        )
        _page = _context.new_page()
    except Exception as e:
        logger.error(f"playwright launch failed: {e}", exc_info=True)
        try:
            ready_future.set_result({"ok": False, "error": str(e)})
        except Exception:
            pass
        return

    ready_future.set_result({"ok": True})
    logger.info("Browser runner thread ready.")

    while True:
        item = _runner_queue.get()
        if item is None:
            break
        fn, args, kwargs, fut = item
        try:
            result = fn(*args, **kwargs)
            fut.set_result(result)
        except Exception as e:
            logger.error(f"runner call failed: {e}", exc_info=True)
            try:
                fut.set_exception(e)
            except Exception:
                pass

    try:
        if _context: _context.close()
    except Exception: pass
    try:
        if _browser: _browser.close()
    except Exception: pass
    try:
        if _pw: _pw.stop()
    except Exception: pass

    _pw = _browser = _context = _page = None
    logger.info("Browser runner thread exited.")


def _call_on_runner(fn, *args, timeout=120, **kwargs):
    if _runner_queue is None:
        return {"error": "Session not started."}
    fut: Future = Future()
    _runner_queue.put((fn, args, kwargs, fut))
    try:
        return fut.result(timeout=timeout)
    except Exception as e:
        return {"error": str(e)}


# ── Public API ─────────────────────────────────
def is_running() -> bool:
    return _runner_thread is not None and _runner_thread.is_alive()


def start_session(headless: bool = True) -> Dict[str, Any]:
    global _runner_thread, _runner_queue

    with _lock:
        if is_running():
            return {"status": "already_running"}
        _runner_queue = queue.Queue()
        ready_future: Future = Future()
        _runner_thread = threading.Thread(
            target=_runner_loop,
            args=(headless, ready_future),
            daemon=True,
        )
        _runner_thread.start()

    try:
        ready = ready_future.result(timeout=90)
    except Exception as e:
        return {"status": "error", "message": f"Startup timed out: {e}"}

    if not ready.get("ok"):
        _log_action("start", ready.get("error", "unknown"), False)
        return {"status": "error", "message": ready.get("error", "unknown")}

    _log_action("start", f"headless={headless}", True)
    return {"status": "ok", "headless": headless}


def close_session() -> Dict[str, Any]:
    global _runner_queue, _runner_thread, _pending

    with _lock:
        if _runner_queue is None:
            return {"status": "ok", "message": "Nothing to close."}
        try:
            _runner_queue.put(None)
        except Exception:
            pass
        _runner_queue = None
        _pending = None
        if _runner_thread:
            _runner_thread.join(timeout=10)
            _runner_thread = None

    _log_action("close", "browser closed", True)
    return {"status": "ok"}


def _do_status():
    if not _page:
        return {"running": False}
    try:
        return {"running": True, "url": _page.url, "title": _page.title()}
    except Exception as e:
        return {"running": True, "error": str(e)}


def status() -> Dict[str, Any]:
    if not is_running():
        return {"running": False, "pending": _pending, "last_application": _last_application}
    result = _call_on_runner(_do_status, timeout=15)
    if "error" in result:
        return {"running": True, "error": result["error"], "pending": _pending, "last_application": _last_application}
    return {**result, "pending": _pending, "last_application": _last_application}


def _do_navigate(url: str):
    if not url.startswith("http"):
        url = "https://" + url
    _page.goto(url, wait_until="domcontentloaded", timeout=30000)
    return {"url": _page.url, "title": _page.title()}


def navigate(url: str) -> Dict[str, Any]:
    if not is_running():
        return {"error": "Browser session not started."}
    if not url.startswith("http"):
        url = "https://" + url
    blocked = _url_is_forbidden(url)
    if blocked:
        _log_action("navigate", f"blocked: {url}", False)
        return {"error": f"Navigation to '{blocked}' is blocked for safety."}

    result = _call_on_runner(_do_navigate, url, timeout=45)
    if "error" in result:
        _log_action("navigate", result["error"], False)
    else:
        _log_action("navigate", result.get("url", url), True)
    return result


def _do_read_page():
    title = _page.title()
    url = _page.url
    text = _page.inner_text("body")[:8000]

    counters = {"button": 0, "input": 0, "select": 0, "textarea": 0, "a": 0}
    elements: List[Dict[str, Any]] = []

    for handle in _page.query_selector_all("input, textarea, select, button, a[href]"):
        try:
            tag = handle.evaluate("el => el.tagName.toLowerCase()")
            el_type = handle.get_attribute("type") or ""
            name = handle.get_attribute("name") or ""
            el_id = handle.get_attribute("id") or ""
            placeholder = handle.get_attribute("placeholder") or ""
            try:
                label = (handle.inner_text() or "").strip()[:80]
            except Exception:
                label = ""
            href = handle.get_attribute("href") or ""

            idx = counters.get(tag, 0)
            counters[tag] = idx + 1
            selector = f"{tag} >> nth={idx}"

            elements.append({
                "tag": tag, "type": el_type, "name": name, "id": el_id,
                "placeholder": placeholder, "text": label, "href": href,
                "selector": selector,
            })
        except Exception:
            continue

    return {"url": url, "title": title, "text": text, "elements": elements}


def read_page() -> Dict[str, Any]:
    if not is_running():
        return {"error": "Browser session not started."}
    return _call_on_runner(_do_read_page, timeout=30)


def _do_fill_field(selector: str, value: str):
    _page.fill(selector, value, timeout=10000)
    return {"status": "ok", "selector": selector}


def fill_field(selector: str, value: str) -> Dict[str, Any]:
    if not is_running():
        return {"error": "Browser session not started."}
    result = _call_on_runner(_do_fill_field, selector, value, timeout=20)
    _log_action("fill", f"{selector} <- {value[:30]}", "error" not in result)
    return result


def _do_click_element(selector: str):
    global _pending

    handle = _page.query_selector(selector)
    if not handle:
        return {"error": f"Element not found: {selector}"}
    try:
        text = (handle.inner_text() or "").strip()
    except Exception:
        text = handle.get_attribute("value") or ""

    matched = _matches_submit(text)
    if matched:
        _pending = {
            "type": "click",
            "selector": selector,
            "text": text[:120],
            "matched_keyword": matched,
            "detected_at": datetime.now().isoformat(),
        }
        if hitl_queue is not None:
            try:
                hitl_queue.propose(
                    source="browser",
                    title=f"Browser submit: {text[:80] or selector}",
                    description=f"click '{text[:60]}'",
                    payload={},
                    risk_level="high",
                    dedupe_key=f"browser_click_{text[:60]}",
                )
            except Exception:
                pass
        return {
            "status": "pending",
            "message": f"Held for approval: '{text[:80]}' matched '{matched}'",
            "pending": dict(_pending),
        }

    handle.click(timeout=10000)
    return {"status": "ok", "clicked": text[:80] or selector}


def click_element(selector: str) -> Dict[str, Any]:
    if not is_running():
        return {"error": "Browser session not started."}
    result = _call_on_runner(_do_click_element, selector, timeout=20)
    _log_action("click", selector, result.get("status") == "ok")
    return result


def _do_confirm_pending():
    global _pending, _last_application

    if not _pending:
        return {"error": "No pending action."}

    text = _pending.get("text", "")
    selector = _pending.get("selector", "")

    clicked = False

    if selector:
        try:
            handle = _page.query_selector(selector)
            if handle:
                handle.click(timeout=10000)
                clicked = True
        except Exception:
            pass

    if not clicked:
        # Search all frames for a button matching the pending text
        contexts = [_page] + list(_page.frames)
        for ctx in contexts:
            try:
                buttons = ctx.query_selector_all("button, input[type=submit]")
                for b in buttons:
                    try:
                        t = (b.inner_text() or "").strip()
                        v = b.get_attribute("value") or ""
                        if text and (text in t or text in v):
                            b.click(timeout=10000)
                            clicked = True
                            break
                    except Exception:
                        continue
                if clicked:
                    break
            except Exception:
                continue

    if not clicked:
        return {"error": "Could not locate the pending submit button."}

    saved = dict(_pending)
    _pending = None

    if _last_application and _last_application.get("status") == "pending_submit":
        _last_application["status"] = "submitted"
        _last_application["submitted_at"] = datetime.now().isoformat()
        _last_application["confirmed"] = True

    return {"status": "ok", "executed": saved}


def confirm_pending() -> Dict[str, Any]:
    if not is_running():
        return {"error": "Browser session not started."}
    result = _call_on_runner(_do_confirm_pending, timeout=30)
    if "error" in result:
        _log_action("confirm_submit", result["error"], False)
    else:
        _log_action("confirm_submit", "submit confirmed", True)
    return result


def cancel_pending() -> Dict[str, Any]:
    global _pending, _last_application
    if not _pending:
        return {"status": "ok", "message": "Nothing pending."}
    saved = dict(_pending)
    _pending = None
    if _last_application and _last_application.get("status") == "pending_submit":
        _last_application["status"] = "cancelled"
        _last_application["cancelled_at"] = datetime.now().isoformat()
    _log_action("cancel_pending", saved.get("text", ""), True)
    return {"status": "ok", "cancelled": saved}


def _do_screenshot():
    _ensure_dir()
    ts = int(time.time())
    path = f"{SCREENSHOT_DIR}/shot_{ts}.png"
    _page.screenshot(path=path, full_page=False)
    return {"status": "ok", "path": path}


def screenshot() -> Dict[str, Any]:
    if not is_running():
        return {"error": "Browser session not started."}
    return _call_on_runner(_do_screenshot, timeout=30)


def _scan_context_for_fields(ctx, personal_info, is_main):
    """Return (filled, skipped) for one context (page or frame)."""
    filled: List[Dict[str, Any]] = []
    skipped: List[Dict[str, Any]] = []
    counters = {"input": 0, "textarea": 0, "select": 0}

    try:
        elements = ctx.query_selector_all("input, textarea, select")
    except Exception:
        return filled, skipped

    for handle in elements:
        try:
            tag = handle.evaluate("el => el.tagName.toLowerCase()")
            idx = counters.get(tag, 0)
            counters[tag] = idx + 1

            el_type = (handle.get_attribute("type") or "text").lower()
            if el_type in ("file", "submit", "button", "checkbox", "radio", "hidden", "image", "reset"):
                continue

            name = (handle.get_attribute("name") or "").lower()
            placeholder = (handle.get_attribute("placeholder") or "").lower()
            el_id = (handle.get_attribute("id") or "").lower()
            aria_label = (handle.get_attribute("aria-label") or "").lower()
            combined = f"{name} {placeholder} {el_id} {aria_label}".strip()

            try:
                visible = handle.is_visible()
            except Exception:
                visible = True
            if not visible:
                continue

            value = None
            for key, val in personal_info.items():
                if val and key.lower() in combined:
                    value = val
                    break

            if value:
                try:
                    handle.fill(str(value), timeout=5000)
                    filled.append({"field": combined[:80] or tag, "value": str(value)[:40]})
                except Exception as e:
                    skipped.append({"field": combined[:80] or tag, "reason": f"fill failed: {str(e)[:60]}"})
            else:
                skipped.append({"field": combined[:80] or tag, "reason": "no matching key"})
        except Exception:
            continue

    return filled, skipped


def _do_prepare_application(job_url: str, personal_info: Dict[str, str], cv_path: str):
    global _pending, _last_application

    result: Dict[str, Any] = {
        "status": "unknown",
        "url": "",
        "title": "",
        "filled_fields": [],
        "skipped_fields": [],
        "attached_cv": None,
        "submit_button": None,
        "screenshot": None,
        "error": None,
        "iframes_scanned": 0,
        "pending": None,
    }

    if not job_url.startswith("http"):
        job_url = "https://" + job_url

    blocked = _url_is_forbidden(job_url)
    if blocked:
        result["status"] = "error"
        result["error"] = f"Navigation to '{blocked}' is blocked."
        _last_application = {**result, "started_at": datetime.now().isoformat()}
        return result

    try:
        _page.goto(job_url, wait_until="load", timeout=45000)
        # Give async forms a moment to mount
        _page.wait_for_timeout(2500)
    except Exception as e:
        result["status"] = "error"
        result["error"] = f"Navigation failed: {str(e)[:200]}"
        _last_application = {**result, "started_at": datetime.now().isoformat()}
        return result

    result["url"] = _page.url
    result["title"] = _page.title()

    expanded_info = _derive_personal_info(personal_info)

    # Scan main page + all iframes
    contexts = [_page]
    try:
        for frame in _page.frames:
            if frame != _page.main_frame:
                contexts.append(frame)
        result["iframes_scanned"] = len(contexts) - 1
    except Exception:
        pass

    for ctx in contexts:
        f, s = _scan_context_for_fields(ctx, expanded_info, ctx == _page)
        result["filled_fields"].extend(f)
        result["skipped_fields"].extend(s)

    # Attach CV (try main + frames)
    if cv_path and os.path.exists(cv_path):
        for ctx in contexts:
            try:
                file_input = ctx.query_selector("input[type=file]")
                if file_input:
                    file_input.set_input_files(cv_path)
                    result["attached_cv"] = cv_path
                    break
            except Exception:
                continue

    # Find submit button
    submit_handle = None
    submit_text = ""
    submit_selector = ""

    for ctx in contexts:
        if submit_handle:
            break
        try:
            buttons = ctx.query_selector_all("button, input[type=submit], input[type=button], a[role=button]")
        except Exception:
            continue

        for idx, b in enumerate(buttons):
            try:
                t = (b.inner_text() or "").strip()
                v = b.get_attribute("value") or ""
                combined = f"{t} {v}".lower()
                if _matches_submit(combined):
                    submit_handle = b
                    submit_text = t or v
                    if ctx == _page:
                        submit_selector = f"button >> nth={idx}"
                    break
            except Exception:
                continue

    if submit_handle:
        _pending = {
            "type": "click",
            "selector": submit_selector,
            "text": submit_text[:120],
            "description": "Submit the job application",
            "detected_at": datetime.now().isoformat(),
            "frame_aware": submit_selector == "",
        }
        result["submit_button"] = {"text": submit_text, "selector": submit_selector}
        result["pending"] = dict(_pending)
        result["status"] = "pending_submit"
    else:
        result["status"] = "no_submit" if result["filled_fields"] else "no_fields"

    # Always take a screenshot for verification
    try:
        _ensure_dir()
        ts = int(time.time())
        path = f"{SCREENSHOT_DIR}/app_{ts}.png"
        _page.screenshot(path=path, full_page=False)
        result["screenshot"] = os.path.basename(path)
    except Exception:
        pass

    _last_application = {
        "started_at": datetime.now().isoformat(),
        "job_url": job_url,
        "url": result["url"],
        "title": result["title"],
        "filled_fields": result["filled_fields"],
        "attached_cv": result["attached_cv"],
        "submit_button": result["submit_button"],
        "screenshot": result["screenshot"],
        "status": result["status"],
        "error": result["error"],
        "submitted_at": None,
        "confirmed": False,
    }
    return result


def prepare_application(job_url: str, personal_info: Dict[str, str], cv_path: str = "") -> Dict[str, Any]:
    if not is_running():
        return {"error": "Browser session not started."}
    result = _call_on_runner(_do_prepare_application, job_url, personal_info, cv_path, timeout=90)
    _log_action("prepare_application", job_url, "error" not in result)
    return result


def last_application() -> Dict[str, Any]:
    return _last_application or {"status": "none"}
