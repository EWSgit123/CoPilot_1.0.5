"""Optional GA4 + local session analytics for the HRBP Streamlit app.

GA4 is fail-safe: if it is not configured, the app continues to work.
No employee names, IDs, comments, or other HR record contents are sent to GA4.
"""

import json
import os
import random
import time
import urllib.parse
import urllib.request
from typing import Any
from datetime import date, timedelta

try:
    from google.analytics.data_v1beta import BetaAnalyticsDataClient
    from google.analytics.data_v1beta.types import DateRange, Dimension, Metric, RunReportRequest
    from google.oauth2 import service_account
except Exception:
    BetaAnalyticsDataClient = None
    DateRange = Dimension = Metric = RunReportRequest = None
    service_account = None

import streamlit as st

GA4_ENDPOINT = "https://www.google-analytics.com/mp/collect"


def _get_setting(name: str) -> str | None:
    """Read a setting from env vars or Streamlit secrets.

    Supports both the recommended root-level secrets:
        GA4_MEASUREMENT_ID = "G-..."

    and a grouped section, which is useful if the user keeps analytics
    settings under [ga4] or [analytics].
    """
    value = os.getenv(name)
    if value:
        return value.strip().strip('"').strip("'")

    try:
        direct = st.secrets.get(name)
        if direct:
            return str(direct).strip().strip('"').strip("'")

        for section_name in ("ga4", "analytics", "GA4"):
            section = st.secrets.get(section_name)
            if section and hasattr(section, "get"):
                nested = section.get(name)
                if nested:
                    return str(nested).strip().strip('"').strip("'")
    except Exception:
        pass
    return None


def _get_client_id() -> str:
    if "ga4_client_id" not in st.session_state:
        st.session_state["ga4_client_id"] = (
            f"{random.randint(100000000, 999999999)}."
            f"{random.randint(100000000, 999999999)}"
        )
    return st.session_state["ga4_client_id"]


def _get_session_id() -> str:
    if "ga4_session_id" not in st.session_state:
        st.session_state["ga4_session_id"] = str(int(time.time()))
    return st.session_state["ga4_session_id"]


def _local_counts() -> dict:
    if "analytics_counts" not in st.session_state:
        st.session_state["analytics_counts"] = {
            "module_usage": {},
            "actions": {},
            "scenarios": {},
            "ai_started": 0,
            "ai_success": 0,
            "ai_errors": 0,
            "feedback_submitted": 0,
            "feedback_useful": 0,
        }
    return st.session_state["analytics_counts"]


def _update_local_counts(event_name: str, params: dict) -> None:
    counts = _local_counts()
    module = str(params.get("module", "Unknown"))

    if event_name == "module_opened":
        counts["module_usage"][module] = counts["module_usage"].get(module, 0) + 1
    elif event_name == "action_used":
        action = str(params.get("action", "Unknown action"))
        key = f"{module} — {action}"
        counts["actions"][key] = counts["actions"].get(key, 0) + 1
    elif event_name == "scenario_used":
        scenario = str(params.get("scenario", "Unknown scenario"))
        key = f"{module} — {scenario}"
        counts["scenarios"][key] = counts["scenarios"].get(key, 0) + 1
    elif event_name == "ai_request":
        status = params.get("status")
        if status == "started":
            counts["ai_started"] += 1
        elif status == "success":
            counts["ai_success"] += 1
    elif event_name == "ai_error":
        counts["ai_errors"] += 1
    elif event_name == "feedback_submitted":
        counts["feedback_submitted"] += 1
        if params.get("useful") is True:
            counts["feedback_useful"] += 1


def _slug(value: str, max_len: int = 28) -> str:
    import re
    text = re.sub(r"[^a-zA-Z0-9]+", "_", str(value).strip().lower()).strip("_")
    return text[:max_len].strip("_") or "unknown"


def _ga4_event_name(event_name: str, params: dict) -> str:
    """Create report-friendly event names so the Data API can report module/action/scenario usage
    without requiring custom dimensions to be registered first. The original event type is
    preserved in local analytics.
    """
    if event_name == "module_opened":
        return f"mod_{_slug(params.get('module', 'unknown'))}"[:40]
    if event_name == "action_used":
        return f"act_{_slug(params.get('action', 'unknown'))}"[:40]
    if event_name == "scenario_used":
        return f"scn_{_slug(params.get('scenario', 'unknown'))}"[:40]
    if event_name == "ai_request":
        return "ai_success" if params.get("status") == "success" else "ai_started"
    if event_name == "ai_error":
        return "ai_error"
    if event_name == "feedback_submitted":
        return "feedback_useful" if params.get("useful") is True else "feedback_submitted"
    return event_name[:40]


def _get_ga4_property_id() -> str | None:
    return _get_setting("GA4_PROPERTY_ID")


def _get_ga4_service_account_info() -> dict | None:
    # Preferred: GA4_SERVICE_ACCOUNT_JSON as a JSON string in Streamlit Secrets.
    raw = _get_setting("GA4_SERVICE_ACCOUNT_JSON")
    if raw:
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            pass

    # Support the existing TOML [gcp_service_account] block used by this app.
    for section_name in ("gcp_service_account", "ga4_service_account"):
        try:
            block = st.secrets.get(section_name)
            if block and hasattr(block, "items"):
                return dict(block)
        except Exception:
            pass
    return None


def ga4_reporting_configured() -> bool:
    return bool(BetaAnalyticsDataClient and _get_ga4_property_id() and _get_ga4_service_account_info())


def _ga4_reporting_client():
    if not ga4_reporting_configured():
        return None
    info = _get_ga4_service_account_info()
    credentials = service_account.Credentials.from_service_account_info(
        info, scopes=["https://www.googleapis.com/auth/analytics.readonly"]
    )
    return BetaAnalyticsDataClient(credentials=credentials)


def get_ga4_dashboard_data(days: int = 30) -> dict:
    """Read aggregated, non-HR product analytics from GA4. Returns empty data if reporting
    credentials are not configured or the API is unavailable.
    """
    empty = {
        "configured": ga4_reporting_configured(),
        "available": False,
        "days": days,
        "active_users": 0,
        "sessions": 0,
        "events": 0,
        "modules": {},
        "actions": {},
        "scenarios": {},
        "ai_started": 0,
        "ai_success": 0,
        "ai_errors": 0,
        "error": None,
        "trend": [],
    }
    if not ga4_reporting_configured():
        return empty
    try:
        client = _ga4_reporting_client()
        prop = f"properties/{_get_ga4_property_id()}"
        start = date.today() - timedelta(days=max(1, int(days)) - 1)
        date_range = DateRange(start_date=start.isoformat(), end_date="today")

        totals = client.run_report(RunReportRequest(
            property=prop,
            date_ranges=[date_range],
            metrics=[Metric(name="activeUsers"), Metric(name="sessions"), Metric(name="eventCount")],
        ))
        if totals.rows:
            vals = [int(float(v.value or 0)) for v in totals.rows[0].metric_values]
            empty["active_users"], empty["sessions"], empty["events"] = vals[:3]

        trend_report = client.run_report(RunReportRequest(
            property=prop,
            date_ranges=[date_range],
            dimensions=[Dimension(name="date")],
            metrics=[Metric(name="activeUsers"), Metric(name="sessions"), Metric(name="eventCount")],
            order_bys=[],
            limit=1000,
        ))
        for row in trend_report.rows:
            vals = [int(float(v.value or 0)) for v in row.metric_values]
            empty["trend"].append({
                "Date": row.dimension_values[0].value,
                "Active users": vals[0],
                "Sessions": vals[1],
                "Events": vals[2],
            })

        report = client.run_report(RunReportRequest(
            property=prop,
            date_ranges=[date_range],
            dimensions=[Dimension(name="eventName")],
            metrics=[Metric(name="eventCount")],
            limit=1000,
        ))
        for row in report.rows:
            name = row.dimension_values[0].value
            count = int(float(row.metric_values[0].value or 0))
            if name.startswith("mod_"):
                empty["modules"][name[4:].replace("_", " ").title()] = empty["modules"].get(name[4:].replace("_", " ").title(), 0) + count
            elif name.startswith("act_"):
                empty["actions"][name[4:].replace("_", " ").title()] = empty["actions"].get(name[4:].replace("_", " ").title(), 0) + count
            elif name.startswith("scn_"):
                empty["scenarios"][name[4:].replace("_", " ").title()] = empty["scenarios"].get(name[4:].replace("_", " ").title(), 0) + count
            elif name == "ai_started":
                empty["ai_started"] += count
            elif name == "ai_success":
                empty["ai_success"] += count
            elif name == "ai_error":
                empty["ai_errors"] += count
        empty["available"] = True
        return empty
    except Exception as exc:
        empty["error"] = type(exc).__name__
        return empty


def track_event(event_name: str, **params: Any) -> bool:
    """Record a local session metric and, when configured, send an anonymised GA4 event."""
    _update_local_counts(event_name, params)

    measurement_id = _get_setting("GA4_MEASUREMENT_ID")
    api_secret = _get_setting("GA4_API_SECRET")
    if not measurement_id or not api_secret:
        return False

    clean_params = {}
    for key, value in params.items():
        if value is None:
            continue
        if isinstance(value, bool):
            clean_params[key] = value
        elif isinstance(value, (int, float)):
            clean_params[key] = value
        else:
            clean_params[key] = str(value)[:100]

    clean_params.setdefault("session_id", _get_session_id())
    clean_params.setdefault("engagement_time_msec", 100)
    payload = {
        "client_id": _get_client_id(),
        "events": [{"name": _ga4_event_name(event_name, params), "params": clean_params}],
    }
    query = urllib.parse.urlencode(
        {"measurement_id": measurement_id, "api_secret": api_secret}
    )
    request = urllib.request.Request(
        f"{GA4_ENDPOINT}?{query}",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            ok = 200 <= response.status < 300
            st.session_state["ga4_last_status"] = "sent" if ok else f"HTTP {response.status}"
            st.session_state["ga4_last_error"] = None if ok else f"Google Analytics returned HTTP {response.status}"
            return ok
    except Exception as exc:
        # GA4 is fail-safe: never break the HRBP tool because analytics failed.
        st.session_state["ga4_last_status"] = "failed"
        st.session_state["ga4_last_error"] = type(exc).__name__
        return False


def track_once(event_name: str, once_key: str, **params: Any) -> bool:
    state_key = f"ga4_once_{once_key}"
    if st.session_state.get(state_key):
        return False
    st.session_state[state_key] = True
    return track_event(event_name, **params)


def get_local_analytics() -> dict:
    """Return current-session analytics for the Product Analytics screen."""
    return _local_counts()


def ga4_configured() -> bool:
    return bool(_get_setting("GA4_MEASUREMENT_ID") and _get_setting("GA4_API_SECRET"))


def get_ga4_status() -> dict:
    """Return safe GA4 connection status without exposing credentials."""
    return {
        "configured": ga4_configured(),
        "last_status": st.session_state.get("ga4_last_status"),
        "last_error": st.session_state.get("ga4_last_error"),
    }
