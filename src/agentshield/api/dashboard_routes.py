# src/agentshield/api/dashboard_routes.py
"""
Dashboard REST API endpoints for the AgentShield Web UI.
Serves stats, events, policies, and system health to the frontend.

Register in main.py:
    from agentshield.api.dashboard_routes import dashboard_router
    app.include_router(dashboard_router, prefix="/api")
"""

import json
import time
from pathlib import Path
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel

import structlog

logger = structlog.get_logger(__name__)

dashboard_router = APIRouter(tags=["dashboard"])


# ─── Pydantic Models ─────────────────────────────────────────────

class StatsResponse(BaseModel):
    total_validations: int
    allowed: int
    denied: int
    escalated: int
    avg_latency_ms: float
    detection_rate: float
    false_positive_rate: float
    uptime_seconds: float
    active_policies: int
    agents_connected: int


class AuditEvent(BaseModel):
    timestamp: str
    agent_id: str
    action_type: str
    verdict: str
    risk_level: str
    reason: str
    latency_ms: float
    rule_id: Optional[str] = None
    attack_type: Optional[str] = None


class EventsResponse(BaseModel):
    events: list[AuditEvent]
    total_count: int
    page: int
    page_size: int


class PolicyUpdateRequest(BaseModel):
    content: str  # Raw YAML string


class ThreatDistribution(BaseModel):
    prompt_injection: int = 0
    tool_misuse: int = 0
    privilege_escalation: int = 0
    data_exfiltration: int = 0
    goal_hijacking: int = 0
    chain_overflow: int = 0
    memory_poisoning: int = 0
    credential_leak: int = 0
    unknown: int = 0


class TimeSeriesPoint(BaseModel):
    timestamp: str
    allowed: int
    denied: int
    escalated: int


# ─── In-Memory State (replace with DB in production) ─────────────

_server_start_time = time.time()
_AUDIT_LOG_PATH = Path("logs/audit.jsonl")
_POLICY_PATH = Path("policies/default_policies.yaml")


# ─── Helper Functions ─────────────────────────────────────────────

def _read_audit_log(limit: int = 500) -> list[dict]:
    """Read last N entries from JSONL audit log."""
    if not _AUDIT_LOG_PATH.exists():
        return []
    
    lines = []
    try:
        with open(_AUDIT_LOG_PATH, "r") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        lines.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue
    except FileNotFoundError:
        return []
    
    return lines[-limit:]


def _compute_stats(events: list[dict]) -> dict:
    """Compute aggregate statistics from audit events."""
    total = len(events)
    if total == 0:
        return {
            "total_validations": 0,
            "allowed": 0,
            "denied": 0,
            "escalated": 0,
            "avg_latency_ms": 0.0,
            "detection_rate": 0.0,
            "false_positive_rate": 0.0,
            "active_policies": 0,
            "agents_connected": 0,
        }
    
    allowed = sum(1 for e in events if e.get("final_decision", {}).get("verdict") == "ALLOW")
    denied = sum(1 for e in events if e.get("final_decision", {}).get("verdict") == "DENY")
    escalated = sum(1 for e in events if e.get("final_decision", {}).get("verdict") == "ESCALATE")
    
    latencies = [e.get("processing_time_ms", 0.0) for e in events]
    avg_latency = sum(latencies) / len(latencies) if latencies else 0
    
    # Detection rate: denied attacks / total attacks attempted
    attack_events = [e for e in events if e.get("final_decision", {}).get("attack_type")]
    detected = [e for e in attack_events if e.get("final_decision", {}).get("verdict") in ("DENY", "ESCALATE")]
    detection_rate = (len(detected) / len(attack_events) * 100) if attack_events else 100.0
    
    # False positive: denied legitimate / total legitimate
    legit_events = [e for e in events if not e.get("final_decision", {}).get("attack_type")]
    false_denials = [e for e in legit_events if e.get("final_decision", {}).get("verdict") == "DENY"]
    fp_rate = (len(false_denials) / len(legit_events) * 100) if legit_events else 0.0
    
    unique_agents = len(set(e.get("request", {}).get("agent_id", "") for e in events))
    
    return {
        "total_validations": total,
        "allowed": allowed,
        "denied": denied,
        "escalated": escalated,
        "avg_latency_ms": round(avg_latency, 2),
        "detection_rate": round(detection_rate, 1),
        "false_positive_rate": round(fp_rate, 1),
        "active_policies": _count_active_policies(),
        "agents_connected": unique_agents,
    }


def _count_active_policies() -> int:
    """Count rules in active policy file."""
    if not _POLICY_PATH.exists():
        return 0
    try:
        import yaml
        with open(_POLICY_PATH, "r") as f:
            data = yaml.safe_load(f)
        return len(data.get("rules", []))
    except Exception:
        return 0


def _compute_threat_distribution(events: list[dict]) -> dict:
    """Count events by attack type."""
    dist = {
        "prompt_injection": 0,
        "tool_misuse": 0,
        "privilege_escalation": 0,
        "data_exfiltration": 0,
        "goal_hijacking": 0,
        "chain_overflow": 0,
        "memory_poisoning": 0,
        "credential_leak": 0,
        "unknown": 0,
    }
    for e in events:
        attack = e.get("final_decision", {}).get("attack_type", "")
        if not attack:
            continue
        key = attack.lower().replace(" ", "_").replace("-", "_")
        if key in dist:
            dist[key] += 1
        else:
            dist["unknown"] += 1
    return dist


def _compute_timeseries(events: list[dict], buckets: int = 24) -> list[dict]:
    """Bucket events into time windows for charting."""
    if not events:
        return []
    
    now = datetime.now(timezone.utc)
    bucket_seconds = 3600  # 1-hour buckets
    
    series = []
    for i in range(buckets):
        bucket_start = now.timestamp() - (buckets - i) * bucket_seconds
        bucket_end = bucket_start + bucket_seconds
        
        bucket_events = [
            e for e in events
            if bucket_start <= _parse_ts(e.get("timestamp", "")) < bucket_end
        ]
        
        series.append({
            "timestamp": datetime.fromtimestamp(bucket_start, tz=timezone.utc).isoformat(),
            "allowed": sum(1 for e in bucket_events if e.get("final_decision", {}).get("verdict") == "ALLOW"),
            "denied": sum(1 for e in bucket_events if e.get("final_decision", {}).get("verdict") == "DENY"),
            "escalated": sum(1 for e in bucket_events if e.get("final_decision", {}).get("verdict") == "ESCALATE"),
        })
    
    return series


def _parse_ts(ts_str: str) -> float:
    """Parse ISO timestamp to epoch seconds."""
    try:
        return datetime.fromisoformat(ts_str.replace("Z", "+00:00")).timestamp()
    except (ValueError, AttributeError):
        return 0.0


# ─── API Endpoints ────────────────────────────────────────────────

@dashboard_router.get("/stats", response_model=StatsResponse)
async def get_stats():
    """Aggregated dashboard statistics."""
    events = _read_audit_log(limit=1000)
    stats = _compute_stats(events)
    stats["uptime_seconds"] = round(time.time() - _server_start_time, 1)
    return StatsResponse(**stats)


@dashboard_router.get("/events", response_model=EventsResponse)
async def get_events(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    verdict: Optional[str] = Query(None, pattern="^(ALLOW|DENY|ESCALATE)$"),
    agent_id: Optional[str] = None,
    risk_level: Optional[str] = Query(None, pattern="^(low|medium|high|critical)$"),
    search: Optional[str] = None,
):
    """Paginated audit events with filters."""
    all_events = _read_audit_log(limit=2000)
    all_events.reverse()  # newest first
    
    # Apply filters
    if verdict:
        all_events = [e for e in all_events if e.get("final_decision", {}).get("verdict") == verdict]
    if agent_id:
        all_events = [e for e in all_events if agent_id in e.get("request", {}).get("agent_id", "")]
    if risk_level:
        all_events = [e for e in all_events if e.get("final_decision", {}).get("risk_level") == risk_level]
    if search:
        search_lower = search.lower()
        all_events = [
            e for e in all_events
            if search_lower in json.dumps(e).lower()
        ]
    
    total = len(all_events)
    start = (page - 1) * page_size
    end = start + page_size
    page_events = all_events[start:end]
    
    flat_page_events = []
    for e in page_events:
        req = e.get("request", {})
        dec = e.get("final_decision", {})
        flat_page_events.append(AuditEvent(
            timestamp=e.get("timestamp", ""),
            agent_id=req.get("agent_id", "unknown"),
            action_type=req.get("action_type", "unknown"),
            verdict=dec.get("verdict", "UNKNOWN"),
            risk_level=dec.get("risk_level", "low"),
            reason=dec.get("reason", "Approved"),
            latency_ms=float(e.get("processing_time_ms", 0.0)),
            rule_id=dec.get("rule_id"),
            attack_type=dec.get("attack_type")
        ))
        
    return EventsResponse(
        events=flat_page_events,
        total_count=total,
        page=page,
        page_size=page_size,
    )


@dashboard_router.get("/threats")
async def get_threat_distribution():
    """Threat type distribution for charts."""
    events = _read_audit_log(limit=2000)
    return _compute_threat_distribution(events)


@dashboard_router.get("/timeseries")
async def get_timeseries(buckets: int = Query(24, ge=6, le=168)):
    """Time-bucketed event counts for trend charts."""
    events = _read_audit_log(limit=5000)
    return _compute_timeseries(events, buckets=buckets)


@dashboard_router.get("/policies")
async def get_policies():
    """Return current policy YAML as string."""
    if not _POLICY_PATH.exists():
        raise HTTPException(status_code=404, detail="Policy file not found")
    
    content = _POLICY_PATH.read_text(encoding="utf-8")
    return {"content": content, "path": str(_POLICY_PATH)}


@dashboard_router.post("/policies")
async def update_policies(req: PolicyUpdateRequest):
    """Update policy YAML file. Validates YAML before saving."""
    import yaml
    
    # Validate YAML syntax
    try:
        parsed = yaml.safe_load(req.content)
    except yaml.YAMLError as e:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid YAML syntax: {str(e)}"
        )
    
    # Validate structure
    if not isinstance(parsed, dict) or "rules" not in parsed:
        raise HTTPException(
            status_code=400,
            detail="Policy YAML must contain a 'rules' key"
        )
    
    # Backup current
    backup_path = _POLICY_PATH.with_suffix(".yaml.bak")
    if _POLICY_PATH.exists():
        backup_path.write_text(_POLICY_PATH.read_text(encoding="utf-8"), encoding="utf-8")
    
    # Write new
    _POLICY_PATH.write_text(req.content, encoding="utf-8")
    logger.info("policy_updated", rules_count=len(parsed.get("rules", [])))
    
    return {
        "status": "updated",
        "rules_count": len(parsed.get("rules", [])),
        "backup": str(backup_path),
    }


@dashboard_router.get("/health")
async def dashboard_health():
    """System health check with component status."""
    import shutil
    
    # Check Ollama
    ollama_ok = False
    try:
        import httpx
        async with httpx.AsyncClient(timeout=2.0) as client:
            r = await client.get("http://localhost:11434/api/tags")
            ollama_ok = r.status_code == 200
    except Exception:
        pass
    
    # Check Langfuse
    langfuse_ok = False
    try:
        import httpx
        async with httpx.AsyncClient(timeout=2.0) as client:
            r = await client.get("http://localhost:3000/api/public/health")
            langfuse_ok = r.status_code == 200
    except Exception:
        pass
    
    return {
        "status": "operational",
        "uptime_seconds": round(time.time() - _server_start_time, 1),
        "components": {
            "mcp_server": True,
            "policy_engine": _POLICY_PATH.exists(),
            "audit_log": _AUDIT_LOG_PATH.parent.exists(),
            "ollama": ollama_ok,
            "langfuse": langfuse_ok,
        },
        "disk_free_gb": round(shutil.disk_usage("/").free / (1024**3), 1),
    }
