"""
Registers executors for each HITL source.
Called once at startup from main.py.
"""
import logging
logger = logging.getLogger(__name__)


def register_all():
    import hitl_queue

    # ── Gateway (email + telegram replies) ──
    def gateway_executor(payload):
        import message_gateway
        approval_id = payload.get("approval_id")
        if not approval_id:
            return {"error": "Missing approval_id."}
        return message_gateway.approve(approval_id)

    hitl_queue.register_executor("gateway", gateway_executor)

    # ── Browser (submit clicks) ──
    def browser_executor(payload):
        import browser_agent
        return browser_agent.confirm_pending()

    hitl_queue.register_executor("browser", browser_executor)

    # ── File watcher (proposal execution) ──
    def file_watcher_executor(payload):
        import file_watcher
        proposal_id = payload.get("proposal_id")
        if not proposal_id:
            return {"error": "Missing proposal_id."}
        return file_watcher.execute_proposal(proposal_id)

    hitl_queue.register_executor("file_watcher", file_watcher_executor)

    # ── Alarms (irreversible delete) ──
    def alarm_executor(payload):
        import alarm_system
        alarm_id = payload.get("alarm_id")
        if not alarm_id:
            return {"error": "Missing alarm_id."}
        try:
            alarm_system.delete_alarm(alarm_id)
            return {"status": "deleted", "alarm_id": alarm_id}
        except Exception as e:
            return {"error": str(e)}

    hitl_queue.register_executor("alarm", alarm_executor)

    # ── Goals (execution of a decomposed plan) ──
    def goal_executor(payload):
        import goal_engine
        goal_id = payload.get("goal_id")
        if not goal_id:
            return {"error": "Missing goal_id."}
        goal_engine.execute_goal(goal_id)
        return {"status": "executed", "goal_id": goal_id}

    hitl_queue.register_executor("goal", goal_executor)

    # ── Jobs (send application) ──
    def jobs_executor(payload):
        try:
            from job_searcher import write_cover_letter
            letter = write_cover_letter(
                job_description=payload.get("job_description", ""),
                company_name=payload.get("company_name", ""),
                role_name=payload.get("role_name", ""),
            )
            return {"status": "drafted", "cover_letter": letter[:200]}
        except Exception as e:
            return {"error": str(e)}

    hitl_queue.register_executor("jobs", jobs_executor)

    # ── Email (direct send via gateway) ──
    def email_executor(payload):
        import message_gateway
        to_addr = payload.get("to")
        subject = payload.get("subject", "")
        body = payload.get("body", "")
        if not to_addr or not body:
            return {"error": "Missing 'to' or 'body'."}
        return message_gateway.send_email(to_addr, subject, body)

    hitl_queue.register_executor("email", email_executor)

    # ── Plugin install (mid-session package install) ──
    def plugin_executor(payload):
        import plugin_manager
        name = payload.get("plugin_name")
        if not name:
            return {"error": "Missing plugin_name."}
        return plugin_manager.install_plugin(name)

    hitl_queue.register_executor("plugin", plugin_executor)

    logger.info("HITL executors registered.")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    register_all()
