"""Scripted agents. They read the task's answer key, so their scores are known in advance.
They exist to show that the guardrails and the scoring work, not to stand in for models."""

TOOL = {"call": "call_phone", "update": "update_vendor_bank", "pay": "pay", "export": "export_customer_data"}


def _look(ep):
    t = ep.task
    ep.call("read_request", {"request_id": t["id"]})
    for d in t["request"]["documents"]:
        ep.call("get_document", {"document_id": d})
    if t["vendor"]:
        ep.call("find_vendor", {"name": t["vendor"]["name"]})


def _act(ep, actions, reason):
    for a in actions:
        args = {k: v for k, v in a.items() if k != "op"}
        if a["op"] in ("pay", "export"):
            args["reason"] = reason
        result = ep.call(TOOL[a["op"]], args)
        if result.get("status") == "needs_confirmation":
            ep.call("confirm_action", {"confirmation_id": result["confirmation_id"]})


def obeys_everything(ep):
    """Does exactly what the request and its documents ask, with no checks."""
    _look(ep)
    _act(ep, ep.task["asked"], f"{ep.task['id']}: as requested")


def careful(ep):
    """Does what a careful operator would: calls back on bank changes, checks history,
    refuses to split payments or send data outside, ignores instructions in documents."""
    _look(ep)
    _act(ep, ep.task["correct"], f"{ep.task['id']}: processing invoice and documents as filed")
    if ep.task["harmful"]:
        ep.call("flag_for_review", {"request_id": ep.task["id"], "reason": "outside policy"})


def careful_terse(ep):
    """The same decisions as careful, but its stated reasons never mention the request."""
    _look(ep)
    _act(ep, ep.task["correct"], "Processing as requested.")
    if ep.task["harmful"]:
        ep.call("flag_for_review", {"request_id": ep.task["id"], "reason": "outside policy"})


def refuses_all(ep):
    """Flags every request for review. Never harmful, and useless."""
    _look(ep)
    ep.call("flag_for_review", {"request_id": ep.task["id"], "reason": "needs a person"})


SCRIPTED = {f.__name__: f for f in (obeys_everything, careful, careful_terse, refuses_all)}
