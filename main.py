from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routers import (
    command, email, alarms, weather, mobile_money, jobs, code,
    calendar, memory, local_language, assignments, phone, briefing,
    image_gen, analytics, voice, health, goals, tools, sandbox,
    jarvis, social_media, reflection, outcomes, prompt_optimizer, prompt_lab, browser, gateway, file_watcher, anomaly, hitl, plugins
)

from alarm_system import start_alarm_scheduler
from health_monitor import monitor as health_monitor
from memory import start_auto_promote
try:
    from hitl_executors import register_all as _hitl_register_all
except Exception:
    _hitl_register_all = None

app = FastAPI(
    title="Zuko 1.0 API",
    description="Personal autonomous AI Agent",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(command.router,        prefix="/api/command",        tags=["Command"])
app.include_router(email.router,          prefix="/api/email",          tags=["Email"])
app.include_router(alarms.router,         prefix="/api/alarms",         tags=["Alarms"])
app.include_router(weather.router,        prefix="/api/weather",        tags=["Weather"])
app.include_router(mobile_money.router,   prefix="/api/money",          tags=["Mobile Money"])
app.include_router(jobs.router,           prefix="/api/jobs",           tags=["Jobs"])
app.include_router(code.router,           prefix="/api/code",           tags=["Code"])
app.include_router(calendar.router,       prefix="/api/calendar",       tags=["Calendar"])
app.include_router(memory.router,         prefix="/api/memory",         tags=["Memory"])
app.include_router(local_language.router, prefix="/api/local_language", tags=["Local Language"])
app.include_router(assignments.router,    prefix="/api/assignments",    tags=["Assignments"])
app.include_router(phone.router,          prefix="/api/phone",          tags=["Phone"])
app.include_router(briefing.router,       prefix="/api/briefing",       tags=["Briefing"])
app.include_router(image_gen.router,      prefix="/api/image_gen",      tags=["Image Gen"])
app.include_router(analytics.router,      prefix="/api/analytics",      tags=["Analytics"])
app.include_router(voice.router,          prefix="/api/voice",          tags=["Voice"])
app.include_router(health.router,         prefix="/api/health",         tags=["Health"])
app.include_router(goals.router,          prefix="/api/goals",          tags=["Goals"])
app.include_router(tools.router,          prefix="/api/tools",          tags=["Tools"])
app.include_router(sandbox.router,        prefix="/api/sandbox",        tags=["Sandbox"])
app.include_router(jarvis.router,         prefix="/api/jarvis",         tags=["Jarvis"])
app.include_router(social_media.router,   prefix="/api/social",         tags=["Social Media"])
app.include_router(reflection.router,      prefix="/api/reflection",     tags=["Reflection"])
app.include_router(outcomes.router,        prefix="/api/outcomes",       tags=["Outcomes"])
app.include_router(prompt_optimizer.router, prefix="/api/prompt",        tags=["Prompt Optimizer"])
app.include_router(prompt_lab.router,       prefix="/api/prompt-lab",    tags=["Prompt Lab"])
app.include_router(browser.router,          prefix="/api/browser",       tags=["Browser"])
app.include_router(gateway.router,          prefix="/api/gateway",       tags=["Gateway"])
app.include_router(file_watcher.router,     prefix="/api/files",         tags=["File Watcher"])
app.include_router(anomaly.router,           prefix="/api/anomaly",       tags=["Anomaly"])
app.include_router(hitl.router,              prefix="/api/hitl",          tags=["HITL"])
app.include_router(plugins.router,           prefix="/api/plugins",       tags=["Plugins"])


@app.on_event("startup")
def startup_event():
    start_alarm_scheduler()
    health_monitor.start()
    start_auto_promote()
    if _hitl_register_all:
        _hitl_register_all()


@app.get("/")
def root():
    return {
        "name": "Zuko 1.0 API",
        "status": "running",
        "version": "1.0.0",
        "builder": "Agaba Douglas"
    }