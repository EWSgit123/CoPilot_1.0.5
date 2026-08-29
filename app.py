import streamlit as st
import pandas as pd
import os
import json
import uuid
import math
import re
from datetime import datetime
from dotenv import load_dotenv
from google import genai
import gspread

from analytics_tracker import (track_event, track_once, get_local_analytics, ga4_configured, get_ga4_status, get_ga4_dashboard_data, ga4_reporting_configured)

load_dotenv(dotenv_path=os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

st.set_page_config(page_title="HRBP Decision Intelligence", page_icon="🤖", layout="wide", initial_sidebar_state="expanded")

# ---------------------------------------------------------------------------
# Clean, consistent UI styling
# ---------------------------------------------------------------------------
st.markdown("""
<style>
    /* App canvas */
    .stApp { background: #f7f8fa; }
    .block-container { padding-top: 1rem; padding-bottom: 1.5rem; max-width: 1500px; }

    /* Sidebar */
    section[data-testid="stSidebar"] {
        background: #ffffff;
        border-right: 1px solid #e6e8ec;
    }
    section[data-testid="stSidebar"] .block-container { padding: 1.4rem 1rem; }
    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { color: #667085; }

    /* Typography */
    h1 { font-size: 1.72rem !important; letter-spacing: -0.02em; color: #101828; margin-bottom: .15rem !important; }
    h2 { font-size: 1.28rem !important; color: #101828; letter-spacing: -0.015em; margin-top: .7rem !important; margin-bottom: .45rem !important; }
    h3 { font-size: 1.05rem !important; color: #1d2939; margin-top: .55rem !important; margin-bottom: .35rem !important; }
    .page-kicker { color:#667085; font-size:.82rem; font-weight:700; text-transform:uppercase; letter-spacing:.08em; margin-bottom:.25rem; }
    .page-subtitle { color:#667085; font-size:.88rem; margin-bottom:.8rem; }

    /* Streamlit metric cards */
    [data-testid="stMetric"] {
        background:#ffffff; border:1px solid #e6e8ec; border-radius:14px;
        padding: .58rem .72rem; box-shadow:0 1px 2px rgba(16,24,40,.03);
    }
    [data-testid="stMetricLabel"] { color:#667085; font-size:.72rem !important; }
    [data-testid="stMetricValue"] { font-size:1.28rem !important; line-height:1.1 !important; }
    [data-testid="stMetricDelta"] { font-size:.72rem !important; }

    /* Buttons */
    .stButton > button {
        border-radius: 9px; border: 1px solid #d0d5dd; font-weight:600;
        min-height: 2.55rem;
    }
    .stButton > button:hover { border-color:#98a2b3; }

    /* Inputs */
    div[data-baseweb="select"] > div, input, textarea { border-radius:9px !important; }

    /* Dataframes */
    [data-testid="stDataFrame"] { border:1px solid #e6e8ec; border-radius:12px; overflow:hidden; }

    /* Alerts */
    div[data-testid="stAlert"] { border-radius:10px; }

    /* Section divider */
    .section-label { margin:.9rem 0 .45rem; font-size:.86rem; font-weight:750; color:#344054; text-transform:uppercase; letter-spacing:.06em; }

    /* Sidebar module radio */
    section[data-testid="stSidebar"] label[data-baseweb="radio"] { border-radius:8px; padding: .15rem .2rem; }

    /* Compact employee profile */
    .profile-title { font-size:1.55rem; font-weight:750; line-height:1.15; color:#101828; margin:.15rem 0 .08rem; letter-spacing:-.02em; }
    .profile-title span { color:#98a2b3; font-weight:500; font-size:1rem; }
    .profile-meta { color:#667085; font-size:.82rem; margin-bottom:.65rem; }
    [data-testid="stTabs"] button { font-weight:600; }
    [data-testid="stTabsContent"] { padding-top:.8rem; }

    /* Promotion Check */
    .promo-title { font-size: 1.65rem; font-weight: 750; line-height: 1.15; color:#101828; margin: .1rem 0 .2rem; letter-spacing:-.02em; }
    .promo-title span { color:#98a2b3; font-weight:500; }
    .promo-meta { color:#667085; font-size: .84rem; margin-bottom: .7rem; }

    .case-header { background:#fff; border:1px solid #e4e7ec; border-radius:12px; padding:8px 10px 2px; margin:.65rem 0 .35rem; box-shadow:0 1px 2px rgba(16,24,40,.03); }
    .case-stat { min-height:66px; padding:5px 8px 10px; border-right:1px solid #eef0f3; }
    .case-stat span { display:block; color:#667085; font-size:.68rem; font-weight:750; letter-spacing:.08em; margin-bottom:6px; }
    .case-stat strong { display:block; color:#101828; font-size:1.05rem; line-height:1.25; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
    .workflow-note { display:flex; align-items:center; gap:12px; padding:8px 11px; margin:.55rem 0 .2rem; background:#f9fafb; border:1px solid #eaecf0; border-radius:10px; color:#667085; font-size:.84rem; }
    .workflow-note b { color:#344054; white-space:nowrap; }
    .evidence-card { background:#fff; border:1px solid #e4e7ec; border-radius:12px; padding:14px 16px; min-height:0; }
    .evidence-card h3 { margin:.35rem 0 .7rem; font-size:1.25rem; }
    .evidence-card p { color:#475467; line-height:1.65; margin-bottom:1rem; }
    .eyebrow { color:#667085; font-size:.68rem; font-weight:800; letter-spacing:.09em; text-transform:uppercase; }
    .muted { color:#98a2b3; font-size:.8rem; }
    .process-step { display:flex; align-items:flex-start; gap:8px; margin:0 0 6px; padding:8px 10px; background:#fff; border:1px solid #eaecf0; border-radius:10px; color:#344054; line-height:1.4; }
    .process-step span { flex:0 0 24px; height:24px; border-radius:50%; background:#f2f4f7; display:flex; align-items:center; justify-content:center; font-size:.72rem; font-weight:800; color:#475467; }
    .evidence-mini { background:#f9fafb; border:1px solid #eaecf0; border-radius:10px; padding:11px 12px; color:#475467; font-size:.84rem; line-height:1.5; }
    .similar-card { background:#fff; border:1px solid #e4e7ec; border-radius:12px; padding:15px 16px; margin:0 0 10px; }
    .similar-top { display:flex; justify-content:space-between; align-items:center; margin-bottom:12px; color:#344054; }
    .similar-top span { background:#f2f4f7; color:#475467; padding:4px 8px; border-radius:999px; font-size:.72rem; font-weight:700; }
    .similar-grid { display:grid; grid-template-columns:1fr 1.4fr 1.2fr; gap:14px; }
    .similar-grid small { display:block; color:#98a2b3; font-size:.68rem; text-transform:uppercase; letter-spacing:.06em; margin-bottom:4px; }
    .similar-grid b { display:block; color:#344054; font-size:.85rem; line-height:1.35; }
    .similar-why { margin-top:12px; padding-top:10px; border-top:1px solid #f0f2f5; color:#667085; font-size:.78rem; }
    .consistency-callout { background:#f8f9fb; border:1px solid #e4e7ec; border-radius:12px; padding:18px; margin-bottom:16px; }
    .consistency-callout strong { display:block; font-size:1.15rem; color:#101828; margin:5px 0; }
    .consistency-callout span { color:#667085; font-size:.8rem; }
    .decision-strip { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:8px; margin:.6rem 0 .8rem; }
    .decision-item { background:#fff; border:1px solid #e4e7ec; border-radius:10px; padding:9px 11px; }
    .decision-item .label { color:#667085; font-size:.66rem; font-weight:750; text-transform:uppercase; letter-spacing:.07em; }
    .decision-item .value { color:#101828; font-size:1.08rem; font-weight:750; margin-top:2px; }
    .attention-grid { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:10px; margin:.55rem 0 .8rem; }
    .attention-card { background:#fff; border:1px solid #e4e7ec; border-radius:11px; padding:11px 12px; }
    .attention-card .tag { color:#b42318; font-size:.64rem; font-weight:800; text-transform:uppercase; letter-spacing:.06em; }
    .attention-card strong { display:block; font-size:.98rem; margin:.22rem 0; }
    .attention-card span { color:#667085; font-size:.78rem; }
    .audit-row { display:grid; grid-template-columns:145px 190px 1fr; gap:12px; padding:7px 0; border-bottom:1px solid #eef0f3; font-size:.78rem; }
    .audit-row:last-child { border-bottom:0; }
    .audit-time { color:#98a2b3; font-variant-numeric:tabular-nums; }
    .audit-event { font-weight:750; color:#344054; }
    .audit-detail { color:#667085; }
    @media (max-width: 900px) { .similar-grid { grid-template-columns:1fr; } .workflow-note { flex-direction:column; align-items:flex-start; gap:4px; } }


    /* Final compact product UI overrides */
    .block-container { padding-top: .65rem !important; padding-bottom: .9rem !important; max-width: 1420px !important; }
    h1 { font-size: 1.42rem !important; margin-bottom: .12rem !important; }
    h2 { font-size: 1.08rem !important; margin-top: .45rem !important; margin-bottom: .3rem !important; }
    h3 { font-size: .94rem !important; margin-top: .35rem !important; margin-bottom: .25rem !important; }
    p, label, .stMarkdown, .stCaption { font-size: .82rem; }
    .page-kicker { font-size: .7rem; margin-bottom: .1rem; }
    .page-subtitle { font-size: .78rem; margin-bottom: .55rem; }
    [data-testid="stMetric"] { padding: .42rem .55rem; border-radius: 10px; }
    [data-testid="stMetricLabel"] { font-size: .65rem !important; }
    [data-testid="stMetricValue"] { font-size: 1.08rem !important; }
    .stButton > button { min-height: 2.05rem; font-size: .78rem; padding: .25rem .65rem; }
    .section-label { margin: .55rem 0 .3rem; font-size: .72rem; }
    .profile-title { font-size: 1.25rem; }
    .profile-title span { font-size: .8rem; }
    .profile-meta { font-size: .72rem; margin-bottom: .4rem; }
    .promo-title { font-size: 1.35rem; }
    .promo-meta { font-size: .74rem; margin-bottom: .45rem; }
    .decision-strip { gap: 6px; margin: .4rem 0 .55rem; }
    .decision-item { padding: 7px 9px; border-radius: 8px; }
    .decision-item .label { font-size: .58rem; }
    .decision-item .value { font-size: .92rem; }
    .case-header { padding: 6px 8px 1px; margin: .45rem 0 .25rem; }
    .case-stat { min-height: 52px; padding: 4px 6px 7px; }
    .case-stat span { font-size: .58rem; margin-bottom: 3px; }
    .case-stat strong { font-size: .82rem; }
    .audit-row { grid-template-columns: 125px 165px 1fr; gap: 8px; padding: 5px 0; font-size: .7rem; }
    section[data-testid="stSidebar"] .block-container { padding: 1rem .8rem; }
    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { font-size: .75rem; }
    section[data-testid="stSidebar"] label { font-size: .78rem !important; }
    div[data-testid="stDataFrame"] { font-size: .76rem; }
    [data-testid="stTabs"] button { font-size: .76rem; padding: .25rem .45rem; }
    [data-testid="stTabsContent"] { padding-top: .45rem; }
    .compact-note { color:#667085; font-size:.72rem; }
    .candidate-detail { background:#fff; border:1px solid #e6e8ec; border-radius:10px; padding:.65rem .75rem; margin:.45rem 0; }
    .fit-badge { display:inline-block; padding:.18rem .45rem; border-radius:999px; background:#edf7f2; color:#146c4e; font-size:.66rem; font-weight:750; }

</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Password gate — required before this tool is opened up to testers.
# Set APP_PASSWORD in .env (local) or Streamlit secrets (deployed). If it
# isn't configured, the app refuses to render rather than falling open.
# ---------------------------------------------------------------------------
def get_app_password():
    pwd = os.getenv("APP_PASSWORD")
    if pwd:
        return pwd.strip()
    try:
        secret = st.secrets.get("APP_PASSWORD")
        if secret:
            return str(secret).strip()
    except Exception:
        pass
    return None


def check_password():
    if st.session_state.get("password_ok"):
        return True
    required = get_app_password()
    if not required:
        st.error("This app isn't configured for testing yet. Set APP_PASSWORD in .env (local) or in Streamlit secrets (deployed), then reload.")
        return False
    st.markdown(
        "<div style=\"font-size:1.25rem;font-weight:800;color:#101828;margin-bottom:.15rem;\">HRBP Decision Intelligence</div>"
        "<div style=\"font-size:.85rem;color:#667085;margin-bottom:1.2rem;\">Enter the access password to continue.</div>",
        unsafe_allow_html=True,
    )
    with st.form("password_form"):
        entered = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Enter")
    if submitted:
        if entered == required:
            st.session_state["password_ok"] = True
            st.rerun()
        else:
            st.error("Incorrect password.")
    return False


if not check_password():
    st.stop()


DATA_FILE = "hr_data.xlsx"

RATING_ORDER = ["Below Expectations", "Meets", "Exceeds", "Outstanding"]


@st.cache_data
def load_role_ladders():
    """Load explicit role ladders; otherwise infer ladder order from RoleRequirements row order.

    The current workbook does not have a RoleLadders sheet or Level column, so the
    fallback deliberately preserves the RoleRequirements order as the career path.
    """
    try:
        d = pd.read_excel(DATA_FILE, sheet_name="RoleLadders")
        if {"Department", "RoleTitle"}.issubset(d.columns):
            if "Level" in d.columns:
                d = d.sort_values(["Department", "Level"])
            ladders = {}
            for dept, grp in d.groupby("Department", sort=False):
                ladders[dept] = grp["RoleTitle"].dropna().drop_duplicates().tolist()
            return ladders
    except (ValueError, FileNotFoundError, KeyError):
        pass

    try:
        d = pd.read_excel(DATA_FILE, sheet_name="RoleRequirements")
        if not {"Department", "Role"}.issubset(d.columns):
            return {}
        return {
            dept: grp["Role"].dropna().drop_duplicates().tolist()
            for dept, grp in d.groupby("Department", sort=False)
        }
    except (ValueError, FileNotFoundError, KeyError):
        return {}

@st.cache_data
def load_case_policies():
    try:
        return pd.read_excel(DATA_FILE,sheet_name="CaseLibrary").fillna("")
    except (ValueError,FileNotFoundError):
        try:
            d=pd.read_excel(DATA_FILE,sheet_name="CaseLog").fillna("")
            if not {"Category","PolicyApplied"}.issubset(d.columns): return None
            policies=d[["Category","PolicyApplied"]].rename(columns={"PolicyApplied":"PolicyText"}).drop_duplicates("Category").reset_index(drop=True)
            policies["PolicyID"]=policies["Category"].map(lambda x:"POL-"+re.sub(r"[^A-Z0-9]+","-",str(x).upper()).strip("-"))
            policies["RequiredSteps"]=""; policies["ClosureEvidence"]=""; return policies
        except (ValueError,FileNotFoundError): return None

ROLE_LADDERS=load_role_ladders()

def prev_role(dept,role):
    ladder=ROLE_LADDERS.get(dept,[]); return ladder[ladder.index(role)-1] if role in ladder and ladder.index(role)-1>=0 else None

def log_case_event(event,detail=""):
    if "case_activity" not in st.session_state: st.session_state.case_activity=[]
    case_key=st.session_state.get("active_case",{}).get("created_at",""); sig=(case_key,event,detail)
    if not any(x.get("_signature")==sig for x in st.session_state.case_activity):
        st.session_state.case_activity.append({"Timestamp":pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S"),"Event":event,"Detail":detail,"_signature":sig})

def format_inr_compact(value):
    value=float(value or 0)
    if value>=10_000_000: return f"₹{value/10_000_000:.2f}Cr"
    if value>=100_000: return f"₹{value/100_000:.2f}L"
    return f"₹{value:,.0f}"


COMPETENCY_COLS = [
    "Stakeholder Management", "People Leadership", "Strategic Thinking",
    "Execution & Delivery", "Data & Analytics", "Communication",
    "Domain Expertise", "Customer Focus",
]


@st.cache_data
def load_role_requirements():
    try:
        return pd.read_excel(DATA_FILE, sheet_name="RoleRequirements")
    except (ValueError, FileNotFoundError):
        return None


@st.cache_data
def load_employee_scores():
    try:
        return pd.read_excel(DATA_FILE, sheet_name="EmployeeScores")
    except (ValueError, FileNotFoundError):
        return None


@st.cache_data
def load_courses():
    try:
        return pd.read_excel(DATA_FILE, sheet_name="Courses")
    except (ValueError, FileNotFoundError):
        return None


@st.cache_data
def load_workforce_drivers():
    try:
        return pd.read_excel(DATA_FILE, sheet_name="WorkforceDrivers")
    except (ValueError, FileNotFoundError):
        return None


@st.cache_data
def load_workforce_scenarios():
    try:
        return pd.read_excel(DATA_FILE, sheet_name="WorkforceScenarios")
    except (ValueError, FileNotFoundError):
        return None


LEVEL_FOR_SCORE = {1: "Foundational", 2: "Foundational", 3: "Intermediate", 4: "Advanced", 5: "Advanced"}
LEVEL_ORDER = ["Foundational", "Intermediate", "Advanced"]


def match_courses_for_gap(courses_df, competency, current_score, required_score, n=1):
    """Rank courses for a competency gap: exact competency match first, then the course
    level closest to the employee's current level (so a 2/5 gets a Foundational course,
    not an Advanced one), then shorter duration as a tiebreaker."""
    if courses_df is None:
        return []
    pool = courses_df[courses_df["Competency"] == competency].copy()
    if pool.empty:
        return []
    target_level = LEVEL_FOR_SCORE.get(int(round(current_score)), "Foundational")
    target_idx = LEVEL_ORDER.index(target_level)
    pool["level_distance"] = pool["Level"].apply(lambda lv: abs(LEVEL_ORDER.index(lv) - target_idx) if lv in LEVEL_ORDER else 9)
    pool = pool.sort_values(["level_distance", "DurationWeeks"])
    results = []
    for _, row in pool.head(n).iterrows():
        if row["level_distance"] == 0:
            reason = f"Matched on competency ({competency}) and level ({target_level}, fits a current score of {current_score:.0f}/5)."
        else:
            reason = f"Matched on competency ({competency}); closest available level is {row['Level']} (current score {current_score:.0f}/5, target {required_score:.0f}/5)."
        results.append({**row.to_dict(), "match_reason": reason})
    return results


def top_career_matches(emp_scores, req_df, exclude_dept, exclude_role, n=2):
    """Return the most relevant future roles, prioritising the employee's own ladder.

    The first two roles in the same department ladder are treated as the primary
    progression path (e.g. Store Manager, then Area Manager). Cross-department
    matches are only used when fewer than n same-ladder options exist.
    """
    if emp_scores is None or req_df is None or req_df.empty:
        return []
    ladder = ROLE_LADDERS.get(exclude_dept, [])
    if exclude_role not in ladder:
        return []
    current_idx = ladder.index(exclude_role)
    same_ladder = []
    for offset, target_role in enumerate(ladder[current_idx + 1: current_idx + 1 + n], start=1):
        rows = req_df[(req_df["Department"] == exclude_dept) & (req_df["Role"] == target_role)]
        if rows.empty:
            continue
        r = rows.iloc[0]
        role_reqs = get_role_requirements(req_df, exclude_dept, target_role)
        role_weights = get_role_weights(req_df, exclude_dept, target_role)
        match_pct, gaps = compute_match(emp_scores, role_reqs, role_weights)
        same_ladder.append({
            "Department": exclude_dept, "Role": target_role, "match_pct": match_pct,
            "gaps": gaps, "level": current_idx + offset, "path_rank": offset,
            "path_type": "Immediate next role" if offset == 1 else "Next progression role",
        })
    if len(same_ladder) >= n:
        return same_ladder[:n]

    cross = []
    for _, r in req_df.iterrows():
        dept, role = r["Department"], r["Role"]
        if dept == exclude_dept or (dept == exclude_dept and role == exclude_role):
            continue
        cand_ladder = ROLE_LADDERS.get(dept, [])
        if role not in cand_ladder:
            continue
        role_reqs = get_role_requirements(req_df, dept, role)
        role_weights = get_role_weights(req_df, dept, role)
        match_pct, gaps = compute_match(emp_scores, role_reqs, role_weights)
        cross.append({"Department": dept, "Role": role, "match_pct": match_pct, "gaps": gaps,
                      "level": cand_ladder.index(role), "path_rank": 99, "path_type": "Cross-department option"})
    cross.sort(key=lambda x: (-x["match_pct"], x["level"]))
    return (same_ladder + cross)[:n]


def get_role_requirements(req_df, dept, role):
    if req_df is None: return None
    match=req_df[(req_df["Department"]==dept)&(req_df["Role"]==role)]
    if len(match)==0: return None
    row=match.iloc[0]; result={}
    for c in COMPETENCY_COLS:
        key=f"{c} - Required"
        if key in row.index: result[c]=row[key]
        elif c in row.index: result[c]=row[c]
    return result or None

def get_role_weights(req_df, dept, role):
    if req_df is None: return None
    match=req_df[(req_df["Department"]==dept)&(req_df["Role"]==role)]
    if len(match)==0: return None
    row=match.iloc[0]; result={}
    for c in COMPETENCY_COLS:
        key=f"{c} - Weightage %"
        if key in row.index: result[c]=float(row[key])
    return result if result else {c:100/len(COMPETENCY_COLS) for c in COMPETENCY_COLS}

def get_employee_scores(scores_df, emp_id):
    if scores_df is None:
        return None
    match = scores_df[scores_df["EmployeeID"] == emp_id]
    if len(match) == 0:
        return None
    row = match.iloc[0]
    return {c: row[c] for c in COMPETENCY_COLS}


def compute_match(emp_scores, role_requirements, role_weights=None):
    """Return weighted role readiness and competency gaps.

    Readiness gives full credit when current proficiency meets the required level,
    and partial credit when the employee is below the requirement. Weightage controls
    how much each competency contributes to the overall score.
    """
    if emp_scores is None or role_requirements is None:
        return None, []

    if role_weights is None:
        role_weights = {c: 100 / len(COMPETENCY_COLS) for c in COMPETENCY_COLS}

    weight_total = sum(float(role_weights.get(c, 0)) for c in COMPETENCY_COLS)
    if weight_total <= 0:
        return None, []

    readiness = 0.0
    gaps = []

    for comp in COMPETENCY_COLS:
        have = float(emp_scores[comp])
        need = float(role_requirements[comp])
        weight = float(role_weights.get(comp, 0)) / weight_total

        if need <= 0:
            contribution = weight
        else:
            contribution = min(have / need, 1.0) * weight

        readiness += contribution

        if have < need:
            gap_size = need - have
            weighted_gap = gap_size * weight
            gaps.append((comp, int(have), int(need), int(gap_size), weighted_gap))

    gaps.sort(key=lambda x: (-x[4], -x[3], x[0]))
    return round(readiness * 100), gaps


def render_employee_profile(emp_id, expanded_by_default=False):
    """Compact drill-down profile (performance, competencies, engagement, cases),
    reused from any module wherever an HRBP is already looking at one employee."""
    emp = df[df["EmployeeID"] == emp_id].iloc[0]
    with st.expander(f"View full profile — {emp['Name']}", expanded=expanded_by_default):
        st.markdown(f"<div class='profile-title'>{emp['Name']} <span>· {emp['EmployeeID']}</span></div>", unsafe_allow_html=True)
        st.markdown(f"<div class='profile-meta'><b>{emp['Role']}</b> · {emp['Department']} · {emp['Status']} · {emp['Location']}</div>", unsafe_allow_html=True)
        st.markdown(f"""<div class="decision-strip">
          <div class="decision-item"><div class="label">Tenure</div><div class="value">{emp['TenureYears']:.1f} yrs</div></div>
          <div class="decision-item"><div class="label">Last promotion</div><div class="value">{pd.to_datetime(emp['LastPromotionDate']).strftime('%b %Y')}</div></div>
          <div class="decision-item"><div class="label">Current CTC</div><div class="value">{format_inr_compact(emp['CurrentCTC_INR'])}</div></div>
          <div class="decision-item"><div class="label">Latest rating</div><div class="value">{emp['Rating_Cycle3']}</div></div>
        </div>""", unsafe_allow_html=True)
        p1, p2, p3, p4 = st.tabs(["Performance", "Competencies", "Engagement", "Cases"])
        with p1:
            a, b, c = st.columns(3)
            a.metric("Cycle 1", emp["Rating_Cycle1"])
            b.metric("Cycle 2", emp["Rating_Cycle2"])
            c.metric("Latest", emp["Rating_Cycle3"])
        with p2:
            scores_df = load_employee_scores(); req_df = load_role_requirements()
            emp_scores = get_employee_scores(scores_df, emp_id); role_reqs = get_role_requirements(req_df, emp["Department"], emp["Role"])
            if emp_scores is None:
                st.caption("No competency scores on record.")
            else:
                rows = []
                for comp in COMPETENCY_COLS:
                    cur = float(emp_scores[comp]); req = float(role_reqs[comp]) if role_reqs else None
                    rows.append({"Competency": comp, "Current": int(cur), "Required": int(req) if req is not None else "—",
                                 "Gap": int(max(req - cur, 0)) if req is not None else "—",
                                 "Status": "Met" if req is not None and cur >= req else ("Gap" if req is not None else "—")})
                st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        with p3:
            survey_df = load_engagement_surveys()
            history = survey_df[survey_df["EmployeeID"] == emp_id].sort_values("Quarter") if survey_df is not None else pd.DataFrame()
            if history.empty:
                st.caption("No engagement survey data on record.")
            else:
                latest = history.iloc[-1]
                dims = {"Manager relationship": float(latest["ManagerRelationshipScore"]), "Career growth": float(latest["CareerGrowthScore"])}
                lowest = min(dims, key=dims.get)
                a, b, c = st.columns(3)
                a.metric("Engagement", f"{float(latest['EngagementScore']):.1f}/5")
                b.metric("Manager relationship", f"{float(latest['ManagerRelationshipScore']):.1f}/5")
                c.metric("Career growth", f"{float(latest['CareerGrowthScore']):.1f}/5")
                st.caption(f"Lowest scored dimension: {lowest}")
                st.line_chart(history.set_index("Quarter")[["EngagementScore", "ManagerRelationshipScore", "CareerGrowthScore"]], height=180)
        with p4:
            case_log = load_case_log()
            emp_cases = case_log[case_log["EmployeeID"] == emp_id].sort_values("DateOpened", ascending=False) if case_log is not None and "EmployeeID" in case_log.columns else pd.DataFrame()
            if emp_cases.empty:
                st.caption("No cases on record.")
            else:
                st.dataframe(emp_cases[["CaseID", "DateOpened", "Category", "Summary", "Outcome", "DaysToResolve"]], use_container_width=True, hide_index=True)


@st.cache_data
def load_benchmarks():
    try:
        return pd.read_excel(DATA_FILE, sheet_name="Benchmarks")
    except (ValueError, FileNotFoundError):
        return None


@st.cache_data
def load_attrition_history():
    try:
        d = pd.read_excel(DATA_FILE, sheet_name="AttritionHistory")
    except (ValueError, FileNotFoundError):
        return None
    d["ExitDate"] = pd.to_datetime(d["ExitDate"])
    return d


@st.cache_data
def load_engagement_surveys():
    try:
        return pd.read_excel(DATA_FILE, sheet_name="EngagementSurveys")
    except (ValueError, FileNotFoundError):
        return None


@st.cache_data
def load_case_log():
    try:
        d = pd.read_excel(DATA_FILE, sheet_name="CaseLog")
    except (ValueError, FileNotFoundError):
        return None
    d["DateOpened"] = pd.to_datetime(d["DateOpened"])
    return d


def get_benchmark(benchmarks_df, dept, role):
    """Looks up the external-hiring benchmark for this exact dept+role.
    Falls back to a department-level average if the exact role isn't tracked."""
    if benchmarks_df is None:
        return None, "none"
    exact = benchmarks_df[(benchmarks_df["Department"] == dept) & (benchmarks_df["Role"] == role)]
    if len(exact) > 0:
        row = exact.iloc[0]
        return {
            "time_to_hire": row["AvgTimeToHireWeeks"],
            "ctc_premium": row["AvgExternalCTCPremiumPct"],
            "sample_size": row["SampleSizeLast12Months"],
        }, "exact"

    dept_rows = benchmarks_df[benchmarks_df["Department"] == dept]
    if len(dept_rows) > 0:
        return {
            "time_to_hire": round(dept_rows["AvgTimeToHireWeeks"].mean(), 1),
            "ctc_premium": round(dept_rows["AvgExternalCTCPremiumPct"].mean(), 1),
            "sample_size": int(dept_rows["SampleSizeLast12Months"].sum()),
        }, "department_average"

    return None, "none"


# ---------------------------------------------------------------------------
# AI layer — Google Gemini (free tier). Reads GEMINI_API_KEY from a local
# .env file, never hardcoded, never shown in the UI.
# ---------------------------------------------------------------------------
def get_gemini_api_key():
    """Find Gemini key reliably for both local Streamlit and Streamlit Cloud."""
    candidates = []
    app_dir = os.path.dirname(os.path.abspath(__file__))
    candidates.append(os.path.join(app_dir, ".env"))
    candidates.append(os.path.join(os.getcwd(), ".env"))
    parent = os.path.dirname(app_dir)
    candidates.append(os.path.join(parent, ".env"))

    # Load every plausible local .env without overwriting an existing value.
    for path in candidates:
        if os.path.exists(path):
            load_dotenv(path, override=False)

    api_key = os.getenv("GEMINI_API_KEY")
    if api_key:
        return api_key.strip().strip('"').strip("'")

    try:
        secret = st.secrets.get("GEMINI_API_KEY")
        if secret:
            return str(secret).strip().strip('"').strip("'")
    except Exception:
        pass

    return None


@st.cache_resource
def get_ai_client(api_key):
    if not api_key:
        return None
    return genai.Client(api_key=api_key)


JSON_INSTRUCTION = """
Respond with ONLY a raw JSON object, no markdown fences, no preamble, in this exact shape:
{"flag": true or false, "headline": "one short phrase, under 8 words", "reasoning": "2-3 sentences, specific to the facts given, no generic filler", "suggested_step": "one concrete, actionable sentence"}
"""


def call_ai(prompt, skip_default_instruction=False):
    module_name = st.session_state.get("current_module", "Unknown")
    track_event("ai_request", module=module_name, status="started")
    try:
        api_key = get_gemini_api_key()
        client = get_ai_client(api_key)
        if client is None:
            raise RuntimeError(
                "No GEMINI_API_KEY found. Create a .env file in this folder with:\nGEMINI_API_KEY=your_key_here"
            )
        full_prompt = prompt if skip_default_instruction else prompt + JSON_INSTRUCTION
        response = client.models.generate_content(
            model="gemini-3.6-flash",
            contents=full_prompt,
        )
        text = response.text.replace("```json", "").replace("```", "").strip()
        result = json.loads(text)
        track_event("ai_request", module=module_name, status="success")
        return result
    except Exception as exc:
        track_event("ai_error", module=module_name, error_type=type(exc).__name__)
        raise



# ---------------------------------------------------------------------------
# AI feedback layer — writes post-AI feedback to Google Sheets.
# Credentials come from Streamlit secrets; no service-account JSON is stored
# in the source code.
# ---------------------------------------------------------------------------
FEEDBACK_SPREADSHEET = "AI HRBP Feedback"
FEEDBACK_WORKSHEET = "Sheet1"
FEEDBACK_COLUMNS = [
    "Timestamp", "Module", "Feedback", "Reason", "Comment", "User ID"
]


def get_feedback_user_id():
    """Create an anonymous ID for the current app session."""
    if "feedback_user_id" not in st.session_state:
        st.session_state["feedback_user_id"] = f"user_{uuid.uuid4().hex[:10]}"
    return st.session_state["feedback_user_id"]


@st.cache_resource
def get_feedback_sheet():
    """Connect to the feedback Google Sheet using Streamlit secrets."""
    if "gcp_service_account" not in st.secrets:
        raise RuntimeError(
            "Google Sheets feedback is not configured. Add the "
            "[gcp_service_account] section to Streamlit Secrets."
        )

    credentials = dict(st.secrets["gcp_service_account"])
    gc = gspread.service_account_from_dict(credentials)
    spreadsheet = gc.open(FEEDBACK_SPREADSHEET)
    return spreadsheet.worksheet(FEEDBACK_WORKSHEET)


def save_feedback_to_sheet(module, usefulness, reason, comment):
    """Append one feedback response to the Google Sheet."""
    worksheet = get_feedback_sheet()

    existing_headers = worksheet.row_values(1)
    if existing_headers != FEEDBACK_COLUMNS:
        worksheet.update("A1:F1", [FEEDBACK_COLUMNS])

    worksheet.append_row(
        [
            datetime.now().astimezone().isoformat(timespec="seconds"),
            module,
            "Yes" if usefulness else "No",
            reason,
            comment,
            get_feedback_user_id(),
        ],
        value_input_option="USER_ENTERED",
    )


def feedback_module_from_session_key(session_key):
    """Turn an internal AI session key into a human-readable module name."""
    prefixes = {
        "ai_promo_": "Promotion Check",
        "ai_offer_": "Pay Equity Check",
        "ai_staffing_": "Workforce Planning & Staffing",
        "ai_pulse_": "Engagement Pulse",
        "ai_checklist_": "Case Handling",
        "ai_case_": "Case Handling",
        "ai_pathing_": "Career Pathing",
    }
    for prefix, module_name in prefixes.items():
        if session_key.startswith(prefix):
            return module_name
    return session_key


def render_feedback(session_key, context=None):
    """Collect post-AI feedback and persist it to Google Sheets."""
    feedback_key = f"feedback_{session_key}"
    if feedback_key not in st.session_state:
        st.session_state[feedback_key] = None

    if st.session_state[feedback_key] is None:
        st.markdown("**Was this AI recommendation useful?**")
        with st.form(f"feedback_form_{session_key}"):
            usefulness = st.radio(
                "", ["👍 Yes", "👎 No"], horizontal=True, label_visibility="collapsed",
            )
            reason = st.selectbox(
                "What best describes your feedback?",
                [
                    "Accurate and actionable",
                    "Useful but needs more context",
                    "Too generic",
                    "Incorrect diagnosis",
                    "Recommendation not actionable",
                    "Missing important information",
                ],
            )
            comment = st.text_input("Optional comment")
            submitted = st.form_submit_button("Submit feedback")

        if submitted:
            useful = usefulness == "👍 Yes"
            cleaned_comment = comment.strip()
            module = feedback_module_from_session_key(session_key)

            st.session_state[feedback_key] = {
                "useful": useful,
                "reason": reason,
                "comment": cleaned_comment,
                "context": context,
            }

            track_event(
                "feedback_submitted",
                module=module,
                useful=useful,
                reason=reason,
            )

            try:
                save_feedback_to_sheet(
                    module=module,
                    usefulness=useful,
                    reason=reason,
                    comment=cleaned_comment,
                )
                st.session_state[f"feedback_saved_{session_key}"] = True
            except Exception as e:
                st.session_state[f"feedback_saved_{session_key}"] = False
                st.session_state[f"feedback_error_{session_key}"] = str(e)

            st.rerun()
    else:
        fb = st.session_state[feedback_key]
        if fb["useful"]:
            st.success("Thanks — feedback captured as useful.")
        else:
            st.info("Thanks — feedback captured for improvement.")

        if st.session_state.get(f"feedback_saved_{session_key}") is False:
            st.warning(
                "Your feedback was captured in this session, but it could not be "
                "saved to Google Sheets. Please check the Google Sheets setup."
            )


def render_ai_note(prompt, session_key, button_label="Run AI review"):
    """Renders a button that calls Gemini and displays the structured result.
    session_key keeps each screen/employee's result separate in session_state."""
    if session_key not in st.session_state:
        st.session_state[session_key] = None

    if st.button(button_label, key=f"btn_{session_key}"):
        track_event("action_used", module=feedback_module_from_session_key(session_key), action=button_label)
        with st.spinner("Reading the record..."):
            try:
                st.session_state[session_key] = call_ai(prompt)
            except Exception as e:
                st.session_state[session_key] = {"error": str(e)}

    result = st.session_state[session_key]
    if result is None:
        st.caption("Click above to get an AI-generated read on this record.")
    elif "error" in result:
        st.error(f"Couldn't complete the AI review: {result['error']}")
    else:
        if result.get("flag"):
            st.warning(f"**{result['headline']}**")
        else:
            st.success(f"**{result['headline']}**")
        st.write(result.get("reasoning", ""))
        st.markdown(f"**Suggested next step:** {result.get('suggested_step', '')}")
        st.markdown("---")
        render_feedback(session_key, context=session_key)


def render_checklist(prompt, session_key, button_label="Generate investigation checklist"):
    """AI call that returns a checklist + interview questions instead of the flag/headline shape."""
    if session_key not in st.session_state:
        st.session_state[session_key] = None
    if st.button(button_label, key=f"btn_{session_key}"):
        track_event("action_used", module=feedback_module_from_session_key(session_key), action=button_label)
        with st.spinner("Building the checklist..."):
            try:
                st.session_state[session_key] = call_ai(prompt, skip_default_instruction=True)
            except Exception as e:
                st.session_state[session_key] = {"error": str(e)}
    result = st.session_state[session_key]
    if result is None:
        st.caption("Click above to generate a case-specific investigation checklist.")
    elif "error" in result:
        st.error(f"Couldn't generate the checklist: {result['error']}")
    else:
        st.markdown("**Steps**")
        for step in result.get("checklist", []):
            st.checkbox(step, key=f"{session_key}_step_{hash(step)}")
        st.markdown("**Interview questions**")
        for q in result.get("interview_questions", []):
            st.write(f"- {q}")
        st.markdown("---")
        render_feedback(session_key, context=session_key)


# ---------------------------------------------------------------------------
# Data helpers
# ---------------------------------------------------------------------------
@st.cache_data
def load_data():
    return pd.read_excel(DATA_FILE, sheet_name="Employees")


if not os.path.exists(DATA_FILE):
    st.error(f"Couldn't find {DATA_FILE}. Make sure it's in the same folder as app.py.")
    st.stop()

df = load_data()


# ---------------------------------------------------------------------------
# Sidebar navigation (more modules get added here later — Promotion Check,
# Pay Equity Check, etc.)
# ---------------------------------------------------------------------------
st.sidebar.markdown("<div style=\"font-size:1.25rem;font-weight:800;color:#101828;margin-bottom:.15rem;\">HRBP Decision Intelligence</div><div style=\"font-size:.78rem;color:#667085;margin-bottom:1rem;\">AI-powered HR decision support</div>", unsafe_allow_html=True)

# Sidebar tells one story: Strategy (plan capacity) -> Talent (progress people) ->
# Culture (listen, develop, and handle issues) -> Admin (product usage, not HR data).
MODULE_GROUPS = [
    ("Strategy", ["Workforce Planning & Staffing"]),
    ("Talent", ["Promotion Check", "Career Pathing", "Pay Equity Check"]),
    ("Culture", ["Engagement Pulse", "Case Handling"]),
    ("Admin", ["Product Analytics"]),
]
MODULE_ORDER = [m for _, mods in MODULE_GROUPS for m in mods]
MODULE_LABELS = {m: f"{group} · {m}" for group, mods in MODULE_GROUPS for m in mods}

module = st.sidebar.radio(
    "Module",
    MODULE_ORDER,
    format_func=lambda m: MODULE_LABELS[m],
)

st.session_state["current_module"] = module
track_once("module_opened", module, module=module)

st.sidebar.markdown("---")
if st.sidebar.button("🔄 Refresh from Excel"):
    st.cache_data.clear()
    st.rerun()
st.sidebar.caption(
    f"{len(df)} employees loaded from {DATA_FILE}. "
    "This is a read-only view — edit the Employees tab in hr_data.xlsx directly, then hit Refresh."
)


# MODULE: Workforce Planning & Staffing
# ---------------------------------------------------------------------------
if module == "Workforce Planning & Staffing":
    st.markdown('<div class="page-kicker">Workforce Management</div>',unsafe_allow_html=True)
    st.title("Workforce Planning & Staffing")
    st.caption("Plan capacity first, then identify the best internal talent to close priority gaps.")
    drivers_df=load_workforce_drivers(); scenarios_df=load_workforce_scenarios(); attrition_df=load_attrition_history()
    if drivers_df is None or scenarios_df is None: st.error("WorkforceDrivers and WorkforceScenarios are required."); st.stop()
    active_df=df[df["Status"].fillna("Active").eq("Active")].copy()
    scenario_names=scenarios_df["Scenario"].dropna().tolist(); default_idx=scenario_names.index("Base") if "Base" in scenario_names else 0
    scenario_name=st.selectbox("Scenario",scenario_names,index=default_idx,help="Scenario assumptions come from WorkforceScenarios in the workbook.")
    scenario=scenarios_df[scenarios_df["Scenario"]==scenario_name].iloc[0]
    if st.session_state.get("last_combined_wp_scenario")!=scenario_name:
        track_event("scenario_used",module="Workforce Planning & Staffing",scenario=scenario_name); st.session_state["last_combined_wp_scenario"]=scenario_name
    demand_growth=float(scenario["DemandGrowthPct"]); productivity_improvement=float(scenario["ProductivityImprovementPct"]); attrition_default_adj=float(scenario.get("AttritionAdjustmentPct",0))
    st.caption(f"Demand growth {demand_growth:.0f}% · productivity improvement {productivity_improvement:.0f}%")
    attrition_adj=st.slider("Attrition adjustment",-10.0,10.0,attrition_default_adj,0.5,help="Applied on top of each department's historical exit rate (last 12 months). Positive raises expected attrition, negative lowers it. Starts at this scenario's assumption.",key=f"attrition_adj_{scenario_name}")
    if attrition_df is not None and not attrition_df.empty:
        hist=attrition_df.copy(); hist["ExitDate"]=pd.to_datetime(hist["ExitDate"],errors="coerce"); cutoff=pd.Timestamp.today().normalize()-pd.Timedelta(days=365); hist=hist[hist["ExitDate"]>=cutoff]; exits_by_dept=hist.groupby("Department").size().to_dict()
    else: exits_by_dept={}
    rows=[]
    for _,r in drivers_df.iterrows():
        dept=r["Department"]; current_hc=int((active_df["Department"]==dept).sum()); exits=int(exits_by_dept.get(dept,0)); avg_hc=current_hc+exits/2; base_attr=(exits/avg_hc*100) if avg_hc else 0; attr=max(0.0,base_attr+attrition_adj); expected_exits=round(current_hc*attr/100,1)
        future_volume=float(r["CurrentVolume"])*(1+demand_growth/100); future_productivity=float(r["CurrentProductivityPerFTE"])*(1+productivity_improvement/100); demand=math.ceil(future_volume/future_productivity) if future_productivity else 0; supply=max(0,current_hc-expected_exits); gap=demand-supply
        rows.append({"Department":dept,"Current HC":current_hc,"Future demand":demand,"Projected supply":supply,"Gap":gap,"Outlook":"Shortage" if gap>0 else ("Surplus" if gap<0 else "Balanced"),"Workload driver":r["PrimaryDriver"],"Historical attrition":round(base_attr,1),"Adjusted attrition":round(attr,1)})
    plan_df=pd.DataFrame(rows); total_current=int(plan_df["Current HC"].sum()); total_demand=int(plan_df["Future demand"].sum()); total_supply=float(plan_df["Projected supply"].sum()); total_gap=int(plan_df["Gap"].sum()); shortages=plan_df[plan_df.Gap>0].sort_values("Gap",ascending=False); surpluses=plan_df[plan_df.Gap<0].sort_values("Gap")
    a,b,c,d=st.columns(4); a.metric("Current HC",f"{total_current:,}"); b.metric("Future demand",f"{total_demand:,}"); c.metric("Projected supply",f"{total_supply:.1f}"); d.metric("Net gap",f"{total_gap:+,}",help="Positive = shortage; negative = surplus.")
    if total_gap>0: st.warning(f"Net planning gap: {total_gap} FTE shortage.")
    elif total_gap<0: st.success(f"Net planning headroom: {abs(total_gap)} FTE.")
    else: st.success("Projected demand and supply are balanced.")
    t_plan,t_staff=st.tabs(["Capacity outlook","Internal staffing"])
    with t_plan:
        left,right=st.columns([1.55,.9])
        with left:
            st.markdown("### Demand vs projected supply")
            st.bar_chart(plan_df.set_index("Department")[["Future demand","Projected supply"]],height=260)
        with right:
            st.markdown("### Priority gaps")
            if shortages.empty: st.success("No department-level shortage.")
            else: st.dataframe(shortages[["Department","Future demand","Projected supply","Gap"]].head(5),use_container_width=True,hide_index=True)
            if not surpluses.empty: st.caption(f"{len(surpluses)} departments show projected surplus capacity.")
        st.markdown("### Staffing outlook")
        st.dataframe(plan_df[["Department","Current HC","Future demand","Projected supply","Gap","Outlook","Historical attrition","Adjusted attrition","Workload driver"]].sort_values("Gap",ascending=False),use_container_width=True,hide_index=True)
        with st.expander("Planning assumptions"):
            st.caption("Expected exits use each department's observed exit rate over the last 12 months, plus the attrition adjustment above.")
            st.caption(f"Demand growth: {demand_growth:.0f}% · Productivity improvement: {productivity_improvement:.0f}% · Attrition adjustment: {attrition_adj:+.1f} pts")
        with st.expander("AI HRBP view"):
            shortage_text="; ".join(f"{r['Department']}: {int(r['Gap'])} FTE shortage" for _,r in shortages.iterrows()) or "no shortage"
            prompt=f"Interpret this workforce planning output using only these facts. Scenario: {scenario_name}; demand growth: {demand_growth}%; productivity improvement: {productivity_improvement}%; attrition adjustment: {attrition_adj:+.1f} points over historical rate; current HC: {total_current}; future demand: {total_demand}; projected supply: {total_supply:.1f}; net gap: {total_gap}; priority shortages: {shortage_text}. Summarize what this means for HR and give two concrete actions plus one assumption to validate."
            render_ai_note(prompt,session_key=f"ai_wp_{scenario_name}_{total_gap}",button_label="Generate insight")
    with t_staff:
        st.markdown("### Close a staffing gap with internal talent")
        st.caption("Select a priority department and role to see the strongest internal candidates. Candidate fit is a screening signal, not an automatic hiring decision.")
        role_req_df=load_role_requirements(); scores_df=load_employee_scores()
        if role_req_df is None or role_req_df.empty or scores_df is None:
            st.info("Internal staffing needs RoleRequirements and employee competency scores in the workbook.")
        else:
            shortage_depts=shortages["Department"].tolist()
            dept_options=shortage_depts if shortage_depts else sorted(role_req_df["Department"].dropna().unique().tolist())
            c1,c2=st.columns(2)
            with c1: staffing_dept=st.selectbox("Department",dept_options,key="staffing_dept",help="Priority shortage departments are shown first.")
            role_options=sorted(role_req_df.loc[role_req_df["Department"]==staffing_dept,"Role"].dropna().unique().tolist())
            with c2: staffing_role=st.selectbox("Target role",role_options,key="staffing_role")
            role_reqs=get_role_requirements(role_req_df,staffing_dept,staffing_role); role_weights=get_role_weights(role_req_df,staffing_dept,staffing_role)
            if role_reqs is None or role_weights is None:
                st.warning("Required proficiency or weightage is missing for this role.")
            else:
                feeder_role=prev_role(staffing_dept,staffing_role)
                scope=st.radio("Candidate pool",["Immediate feeder role","All active employees"],horizontal=True,key="staffing_pool",help="Use the feeder role for a focused succession pipeline, or broaden to all active employees for cross-functional mobility.")
                if scope=="Immediate feeder role" and feeder_role:
                    candidates=active_df[(active_df["Department"]==staffing_dept)&(active_df["Role"]==feeder_role)].copy()
                elif scope=="Immediate feeder role":
                    candidates=active_df.iloc[0:0].copy(); st.info("No feeder role exists for this target role. Switch to All active employees.")
                else:
                    candidates=active_df[~((active_df["Department"]==staffing_dept)&(active_df["Role"]==staffing_role))].copy()
                if not candidates.empty:
                    rows=[]; candidate_matches={}
                    for _,row in candidates.iterrows():
                        es=get_employee_scores(scores_df,row["EmployeeID"]); match,gaps=compute_match(es,role_reqs,role_weights); candidate_matches[row["EmployeeID"]]=(match,gaps,es)
                        top_gap=gaps[0][0] if gaps else "None"; fit="Strong fit" if match>=85 else ("Potential fit" if match>=70 else "Development needed")
                        rows.append({"Candidate":row["Name"],"Current role":row["Role"],"Location":row["Location"],"Fit":fit,"Key gap":top_gap,"Role fit":f"{match}%"})
                    match_table=pd.DataFrame(rows).sort_values("Role fit",ascending=False,key=lambda x:x.str.rstrip('%').astype(float)).reset_index(drop=True)
                    m1,m2,m3=st.columns(3); m1.metric("Target role",staffing_role); m2.metric("Current incumbents",int(((active_df["Department"]==staffing_dept)&(active_df["Role"]==staffing_role)).sum())); m3.metric("Candidates",len(match_table))
                    st.dataframe(match_table,use_container_width=True,hide_index=True)
                    selected=st.selectbox("Candidate detail",["Select a candidate"]+match_table["Candidate"].tolist(),key="staffing_candidate")
                    if selected!="Select a candidate":
                        row=candidates[candidates["Name"]==selected].iloc[0]; match,gaps,es=candidate_matches[row["EmployeeID"]]; fit="Strong fit" if match>=85 else ("Potential fit" if match>=70 else "Development needed")
                        x,y=st.columns(2)
                        with x:
                            st.markdown(f"**{row['Name']}** · {row['Role']} · {row['Location']}")
                            st.caption(f"{fit} · {match}% role fit · Rating {row['Rating_Cycle3']} · {row['TenureYears']:.1f} yrs")
                        with y:
                            st.markdown("**Development need**")
                            st.caption("; ".join(f"{g[0]} ({g[1]}/{g[2]})" for g in gaps[:3]) if gaps else "None recorded")
                        with st.expander("Competency detail"):
                            detail=[{"Competency":comp,"Current":f"{float(es[comp]):.0f}/5","Required":f"{float(role_reqs[comp]):.0f}/5","Gap":int(max(float(role_reqs[comp])-float(es[comp]),0))} for comp in COMPETENCY_COLS]
                            st.dataframe(pd.DataFrame(detail),use_container_width=True,hide_index=True)
                        with st.expander("AI candidate note"):
                            prompt=f"You are assisting an HRBP screening an internal candidate for {staffing_role}. Use only these facts. Candidate: {row['Name']}; current role: {row['Role']}; target role: {staffing_role}; role fit: {match}%; gaps: {', '.join(g[0] for g in gaps) if gaps else 'none'}; latest rating: {row['Rating_Cycle3']}; tenure: {row['TenureYears']} years. Give a concise reason to consider the candidate and one validation question. Do not make the hiring decision."
                            render_ai_note(prompt,session_key=f"ai_staffing_{row['EmployeeID']}_{staffing_dept}_{staffing_role}")
                        render_employee_profile(row["EmployeeID"])
                    benchmark,_=get_benchmark(load_benchmarks(),staffing_dept,staffing_role)
                    if benchmark is not None:
                        st.caption(f"External hiring benchmark for this role: {benchmark['time_to_hire']} weeks time to hire · {benchmark['ctc_premium']}% external CTC premium.")
                else:
                    st.info("No eligible internal candidates found for this pool.")


# MODULE: Promotion Check
# ---------------------------------------------------------------------------
elif module == "Promotion Check":
    st.markdown('<div class="page-kicker">Talent Decisions</div>',unsafe_allow_html=True)
    st.title("Promotion Check")
    st.caption("Check whether an employee is ready for the next roles in their career ladder.")
    scores_df=load_employee_scores(); req_df=load_role_requirements(); choices=[]
    for _,r in df.iterrows():
        es=get_employee_scores(scores_df,r["EmployeeID"])
        if es is not None and top_career_matches(es,req_df,r["Department"],r["Role"],n=2): choices.append(r["EmployeeID"])
    if not choices: st.info("No employees have promotion paths defined."); st.stop()
    emp_id=st.selectbox("Employee",sorted(choices,key=lambda x:str(df.loc[df["EmployeeID"]==x,"Name"].iloc[0])),format_func=lambda x:f"{df.loc[df['EmployeeID'].eq(x),'Name'].iloc[0]} ({x})")
    emp=df[df["EmployeeID"]==emp_id].iloc[0]; emp_scores=get_employee_scores(scores_df,emp_id); options=top_career_matches(emp_scores,req_df,emp["Department"],emp["Role"],n=2)
    st.markdown(f"<div class='promo-title'>{emp['Name']} <span>—</span> {emp['Role']}</div>",unsafe_allow_html=True)
    st.markdown(f"<div class='promo-meta'>{emp['Department']} · {emp['Location']} · {emp['TenureYears']:.1f} yrs</div>",unsafe_allow_html=True)
    a,b,c=st.columns(3); a.metric("Latest rating",emp["Rating_Cycle3"]); b.metric("Tenure",f"{emp['TenureYears']:.1f} yrs"); c.metric("Career options",len(options),help="Roles available from the career architecture. They are not an automatic promotion recommendation.")
    st.markdown("### Next possible roles")
    st.caption("Both roles are shown when the career ladder supports them; the first is the immediate next role.")
    for i,opt in enumerate(options,1):
        with st.container(border=True):
            a,b,c=st.columns([2.5,1,1]); a.markdown(f"**{i}. {opt['Role']}**"); a.caption(f"{opt['Department']} · {opt.get('path_type','Career path')}"); b.metric("Role fit",f"{opt['match_pct']}%",help="How closely the employee's recorded competency levels match the target role requirements."); c.metric("Gaps",len(opt['gaps']))
            if opt['gaps']: st.caption("Priority gaps: "+" · ".join(f"{g[0]} ({g[1]}/{g[2]})" for g in opt['gaps'][:3]))
            else: st.caption("Meets all recorded competency requirements.")
    c1=RATING_ORDER.index(emp["Rating_Cycle1"]); c3=RATING_ORDER.index(emp["Rating_Cycle3"])
    st.caption(f"Performance: {emp['Rating_Cycle1']} → {emp['Rating_Cycle2']} → {emp['Rating_Cycle3']}")
    if c3>c1: st.success("Performance trend is improving.")
    elif c3<c1: st.warning("Performance trend is declining and should be validated.")
    with st.expander("HR validation prompts"):
        qs=["What evidence shows sustained performance at the target-role level?","Which target-role responsibilities has the employee already demonstrated?"]
        if any(o["gaps"] for o in options): qs.append("What evidence or development plan addresses the remaining competency gaps?")
        for q in qs: st.markdown(f"• {q}")
    with st.expander("AI HRBP note"):
        prompt=f"""You are assisting an HR Business Partner reviewing a promotion case. Use only the supplied facts. Employee: {emp['Name']}; current role: {emp['Role']}; possible next roles: {', '.join(o['Role']+' ('+str(o['match_pct'])+'% fit)' for o in options)}; ratings: {emp['Rating_Cycle1']}, {emp['Rating_Cycle2']}, {emp['Rating_Cycle3']}; tenure: {emp['TenureYears']} years. Give a concise evidence summary and what HR should validate. Do not make an automatic promotion decision."""
        render_ai_note(prompt,session_key=f"ai_promo_{emp_id}")
    render_employee_profile(emp_id)


# MODULE: Pay Equity Check
# ---------------------------------------------------------------------------
elif module == "Pay Equity Check":
    st.markdown('<div class="page-kicker">Talent Decisions</div>',unsafe_allow_html=True)
    st.title("Pay Equity Check")
    st.caption("Compare a proposed offer with employees already in the same role.")
    with st.form("offer_form"):
        c1,c2,c3=st.columns(3)
        with c1: candidate_name=st.text_input("Candidate name",value="New Candidate")
        with c2: dept=st.selectbox("Department",sorted(df["Department"].dropna().unique()))
        with c3:
            role_options=ROLE_LADDERS.get(dept,sorted(df[df["Department"]==dept]["Role"].dropna().unique())); role=st.selectbox("Role",role_options)
        proposed_ctc=st.number_input("Proposed CTC (INR)",min_value=0,value=1000000,step=50000)
        check=st.form_submit_button("Check offer")
        if check:
            track_event("action_used",module="Pay Equity Check",action="Check this offer")
            st.session_state["active_offer"]={"candidate_name":candidate_name,"dept":dept,"role":role,"proposed_ctc":proposed_ctc}
    active_offer=st.session_state.get("active_offer")
    if active_offer:
        candidate_name,dept,role,proposed_ctc=active_offer["candidate_name"],active_offer["dept"],active_offer["role"],active_offer["proposed_ctc"]
        comparable=df[(df["Department"]==dept)&(df["Role"]==role)].copy()
        st.markdown(f"### {candidate_name} · {role}")
        if comparable.empty:
            st.info("No internal comparators are recorded for this role.")
        else:
            avg=float(comparable["CurrentCTC_INR"].mean()); med=float(comparable["CurrentCTC_INR"].median()); mn=float(comparable["CurrentCTC_INR"].min()); mx=float(comparable["CurrentCTC_INR"].max()); delta=(proposed_ctc/avg-1)*100 if avg else 0
            a,b,c,d=st.columns(4); a.metric("Proposed",format_inr_compact(proposed_ctc)); b.metric("Team average",format_inr_compact(avg)); c.metric("Team median",format_inr_compact(med)); d.metric("Vs average",f"{delta:+.1f}%",help="Difference between proposed CTC and average current CTC for the same role.")
            if proposed_ctc<mn: st.warning("Offer is below the current team range for this role.")
            elif proposed_ctc>mx: st.warning("Offer is above the current team range for this role.")
            else: st.success("Offer sits within the current team range.")
            st.dataframe(comparable[["Name","TenureYears","Rating_Cycle3","CurrentCTC_INR"]].sort_values("CurrentCTC_INR",ascending=False).rename(columns={"TenureYears":"Tenure","Rating_Cycle3":"Latest rating","CurrentCTC_INR":"Current CTC"}),use_container_width=True,hide_index=True)
            with st.expander("AI review"):
                prompt=f"Review this proposed internal pay comparison using only these facts. Role: {role}; department: {dept}; proposed CTC: ₹{proposed_ctc:,.0f}; team average: ₹{avg:,.0f}; median: ₹{med:,.0f}; range: ₹{mn:,.0f}-₹{mx:,.0f}. Give 3 concise observations and 2 checks HR should make. Do not make an automatic pay decision."
                render_ai_note(prompt,session_key=f"ai_offer_{dept}_{role}_{proposed_ctc}")
            comparator=st.selectbox("View a comparator's profile",["Select an employee"]+comparable["Name"].tolist(),key="offer_comparator")
            if comparator!="Select an employee":
                render_employee_profile(comparable[comparable["Name"]==comparator].iloc[0]["EmployeeID"])

# MODULE: Engagement Pulse
# ---------------------------------------------------------------------------
elif module == "Engagement Pulse":
    st.markdown('<div class="page-kicker">Employee Experience</div>',unsafe_allow_html=True)
    st.title("Engagement Pulse")
    st.caption("See where engagement is strongest or weakest, then drill into employees only when needed.")
    survey_df=load_engagement_surveys()
    if survey_df is None: st.warning("EngagementSurveys is not available."); st.stop()
    pulse=survey_df.merge(df[["EmployeeID","Name","Department","Role","Location","TenureYears","Status"]],on="EmployeeID",how="left")
    f1,f2,f3=st.columns(3)
    with f1: quarter=st.selectbox("Quarter",["All Quarters"]+sorted(pulse["Quarter"].dropna().unique(),reverse=True),key="pulse_q")
    with f2: dept_choice=st.selectbox("Department",["All Departments"]+sorted(pulse["Department"].dropna().unique()),key="pulse_dept")
    with f3: score_band=st.selectbox("Engagement",["All ratings","Very low (<2.5)","Low (2.5–2.99)","Moderate (3.0–3.49)","High (3.5–4.24)","Very high (≥4.25)"],key="pulse_band")
    scoped=pulse.copy()
    if quarter!="All Quarters": scoped=scoped[scoped["Quarter"]==quarter]
    if dept_choice!="All Departments": scoped=scoped[scoped["Department"]==dept_choice]
    if score_band!="All ratings":
        if score_band.startswith("Very low"): scoped=scoped[scoped.EngagementScore<2.5]
        elif score_band.startswith("Low"): scoped=scoped[scoped.EngagementScore.between(2.5,2.99)]
        elif score_band.startswith("Moderate"): scoped=scoped[scoped.EngagementScore.between(3,3.49)]
        elif score_band.startswith("High"): scoped=scoped[scoped.EngagementScore.between(3.5,4.24)]
        else: scoped=scoped[scoped.EngagementScore>=4.25]
    if scoped.empty: st.info("No survey records match the selected filters."); st.stop()
    dims={"Manager relationship":scoped["ManagerRelationshipScore"].mean(),"Career growth":scoped["CareerGrowthScore"].mean()}; priority=min(dims,key=dims.get)
    a,b,c,d=st.columns(4); a.metric("Engagement",f"{scoped.EngagementScore.mean():.2f}/5"); b.metric("Manager relationship",f"{dims['Manager relationship']:.2f}/5"); c.metric("Career growth",f"{dims['Career growth']:.2f}/5"); d.metric("Responses",len(scoped))
    st.markdown(f"### Priority area: {priority}")
    st.caption(f"Lowest scored dimension in the selected scope: {dims[priority]:.2f}/5. This is calculated from the stored score fields.")
    st.markdown("#### By department")
    dept_view=scoped.groupby("Department",dropna=False).agg(Responses=("EmployeeID","count"),Engagement=("EngagementScore","mean"),Manager=("ManagerRelationshipScore","mean"),Career=("CareerGrowthScore","mean")).reset_index().sort_values("Engagement")
    st.dataframe(dept_view,use_container_width=True,hide_index=True)
    at_risk=scoped[scoped.EngagementScore<=2.5].sort_values("EngagementScore")
    st.markdown("### Low-engagement responses")
    if at_risk.empty: st.success("No responses at or below 2.5/5 in this scope.")
    else: st.dataframe(at_risk[["EmployeeID","Name","Department","Role","Location","EngagementScore","ManagerRelationshipScore","CareerGrowthScore","TopTheme"]],use_container_width=True,hide_index=True)
    with st.expander("AI HRBP view"):
        theme_text=", ".join(f"{t}: {c}" for t,c in scoped["TopTheme"].dropna().value_counts().head(3).items()) or "no theme data"
        scope_desc=f"{quarter}, {dept_choice}, {score_band}"
        prompt=f"Interpret this engagement pulse data for an HRBP using only these facts. Scope: {scope_desc}. Responses: {len(scoped)}. Overall engagement: {scoped.EngagementScore.mean():.2f}/5. Manager relationship: {dims['Manager relationship']:.2f}/5. Career growth: {dims['Career growth']:.2f}/5. Lowest dimension: {priority}. At-risk responses (<=2.5): {len(at_risk)}. Top recurring themes: {theme_text}. Give a concise read of what this means and one concrete HR action."
        render_ai_note(prompt,session_key=f"ai_pulse_{quarter}_{dept_choice}_{score_band}",button_label="Generate insight")
    employee_options=sorted((scoped["Name"].fillna("Unknown")+" ("+scoped["EmployeeID"]+")").unique())
    selected=st.selectbox("Employee drill-down",["Select an employee"]+employee_options,key="pulse_employee")
    if selected!="Select an employee":
        emp_id=selected.rsplit("(",1)[-1].rstrip(")"); history=pulse[pulse["EmployeeID"]==emp_id].sort_values("Quarter")
        latest=history.iloc[-1]; vals={"Manager relationship":float(latest["ManagerRelationshipScore"]),"Career growth":float(latest["CareerGrowthScore"])}; low=min(vals,key=vals.get)
        x,y,z=st.columns(3); x.metric("Engagement",f"{latest.EngagementScore:.1f}/5"); y.metric("Manager relationship",f"{latest.ManagerRelationshipScore:.1f}/5"); z.metric("Career growth",f"{latest.CareerGrowthScore:.1f}/5")
        st.caption(f"Employee priority: {low}")
        st.line_chart(history.set_index("Quarter")[["EngagementScore","ManagerRelationshipScore","CareerGrowthScore"]],height=180)
        with st.expander("AI candidate note"):
            trend=" → ".join(f"{v:.1f}" for v in history["EngagementScore"].tolist())
            prompt=f"You are assisting an HRBP reviewing one employee's engagement history. Use only these facts. Employee: {latest['Name']}; role: {latest['Role']} ({latest['Department']}); tenure: {latest['TenureYears']:.1f} years. Engagement score trend across quarters: {trend}. Latest manager relationship: {latest.ManagerRelationshipScore:.1f}/5; latest career growth: {latest.CareerGrowthScore:.1f}/5; lowest dimension: {low}; latest top theme: {latest.get('TopTheme','not recorded')}. Give a concise read and one concrete check-in action for the manager. Do not diagnose or speculate beyond these facts."
            render_ai_note(prompt,session_key=f"ai_pulse_emp_{emp_id}")
        render_employee_profile(emp_id)


# MODULE: Case Handling
# ---------------------------------------------------------------------------
elif module == "Case Handling":
    st.markdown('<div class="page-kicker">Employee Relations · Decision Support</div>',unsafe_allow_html=True)
    st.title("Case Handling")
    st.caption("Policy, precedent, investigation and closure in one workspace.")
    case_log=load_case_log(); policies_df=load_case_policies()
    if case_log is None: case_log=pd.DataFrame()
    if policies_df is None or policies_df.empty: st.error("No case policy guidance is available in the workbook."); st.stop()
    if not case_log.empty and "EmployeeID" in case_log.columns:
        case_log=case_log.merge(df[["EmployeeID","Role"]].drop_duplicates("EmployeeID"),on="EmployeeID",how="left"); case_log["Role"]=case_log["Role"].fillna("Not recorded")
    if "case_activity" not in st.session_state: st.session_state.case_activity=[]
    with st.container(border=True):
        a,b=st.columns([1.1,1]);
        with a: emp_choice=st.selectbox("Employee",["Not specified"]+sorted(df.Name.tolist()),key="case_employee")
        with b: category=st.selectbox("Case category",policies_df.Category.tolist(),key="case_category")
        description=st.text_area("Incident facts",height=70,placeholder="Observable facts, dates, people and known evidence only.",key="case_description",help="Keep this factual. Avoid conclusions about guilt or intent.")
        submitted=st.button("Open case",use_container_width=True,key="case_open")
    if submitted:
        created=pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S")
        st.session_state.active_case={"category":category,"description":description.strip(),"emp_choice":emp_choice,"created_at":created}; st.session_state.case_activity=[]
        log_case_event("Case opened",f"{category} · {emp_choice}"); log_case_event("Policy reviewed",str(policies_df.loc[policies_df.Category.eq(category),"PolicyID"].iloc[0])); track_event("action_used",module="Case Handling",action="Open case workspace")
    active=st.session_state.get("active_case")
    if not active: st.info("Open a case to activate the workspace."); st.stop()
    category=active["category"]; description=active["description"]; emp_choice=active["emp_choice"]; prow=policies_df[policies_df.Category==category].iloc[0]; emp=None if emp_choice=="Not specified" else df[df.Name==emp_choice].iloc[0]
    st.markdown('<div class="case-header">',unsafe_allow_html=True); h1,h2,h3,h4=st.columns([1.2,.9,1.2,.8]); h1.markdown(f'<div class="case-stat"><span>CASE</span><strong>{category}</strong></div>',unsafe_allow_html=True); h2.markdown(f'<div class="case-stat"><span>POLICY</span><strong>{prow.get("PolicyID","—")}</strong></div>',unsafe_allow_html=True); h3.markdown(f'<div class="case-stat"><span>EMPLOYEE</span><strong>{emp.Name if emp is not None else "Not specified"}</strong></div>',unsafe_allow_html=True); h4.markdown('<div class="case-stat"><span>STATUS</span><strong>In review</strong></div>',unsafe_allow_html=True); st.markdown('</div>',unsafe_allow_html=True)
    if emp is not None:
        st.caption(f"{emp.Role} · {emp.Department} · {emp.Location}")
        render_employee_profile(emp.EmployeeID)
    def case_tokens(v):
        stop={"the","and","for","with","that","this","from","into","was","were","has","have","had","case","raised","employee","manager","about","after","before","their","they","then","not"}; return {x for x in re.findall(r"[a-z0-9]+",str(v).lower()) if len(x)>3 and x not in stop}
    def case_similarity(row):
        score=0; why=[]
        if row.Category==category: score+=50
        if emp is not None and row.Department==emp.Department: score+=20
        if emp is not None and row.Location==emp.Location: score+=15
        if emp is not None and row.Role==emp.Role: score+=10
        overlap=len(case_tokens(description)&case_tokens(row.Summary)); score+=min(15,overlap*3) if overlap else 0
        return score
    if case_log.empty: similar=pd.DataFrame()
    else:
        ss=case_log.copy(); ss["SimilarityScore"]=ss.apply(case_similarity,axis=1); similar=ss.sort_values(["SimilarityScore","DateOpened"],ascending=[False,False]); similar=similar[similar.SimilarityScore>0].head(8)
    t1,t2,t3,t4=st.tabs(["Policy","Precedent","Investigation","Closure"])
    with t1:
        st.write(prow.PolicyText)
    with t2:
        if similar.empty: st.info("No comparable historical precedent found.")
        else:
            counts=similar.Outcome.value_counts(); a,b,c=st.columns(3); a.metric("Comparable cases",len(similar)); b.metric("Most common outcome",counts.index[0]); c.metric("Share",f"{counts.iloc[0]/len(similar)*100:.0f}%")
            st.dataframe(similar[["CaseID","Category","Department","Location","Outcome","SimilarityScore"]],use_container_width=True,hide_index=True)
            if st.button("Mark precedent reviewed",key=f"review_similar_{active['created_at']}"): log_case_event("Comparable cases reviewed",f"{len(similar)} cases"); st.rerun()
    context=f"Employee: {emp.Name}, {emp.Role} ({emp.Department}), {emp.Location}." if emp is not None else "Employee not specified."
    with t3:
        prompt=f"""You are assisting an HRBP with an employee-relations investigation. Do not decide guilt or recommend a predetermined penalty. Use only supplied facts and policy. Produce 5 neutral investigation steps and 4 neutral interview questions. Case: {category}. {context} Incident note: {description or 'No note provided.'} Policy: {prow.PolicyText}. Return ONLY JSON with checklist and interview_questions."""
        key=f"ai_case_checklist_{active['created_at']}"; before=st.session_state.get(key); render_checklist(prompt,session_key=key); after=st.session_state.get(key)
        if after is not None and before is None and "error" not in after: log_case_event("Investigation support generated","Neutral checklist and interview questions")
    with t4:
        items=["Policy confirmed","Facts documented","Evidence reviewed","Employee response completed where applicable","Precedent reviewed","Final rationale documented"]
        checks=[st.checkbox(x,key=f"close_{active['created_at']}_{i}") for i,x in enumerate(items)]
        st.caption(f"{sum(checks)}/{len(checks)} checks complete")
        if all(checks):
            opts=sorted(case_log.Outcome.dropna().unique().tolist()) if not case_log.empty else ["Resolved","No action - unsubstantiated","Other"]; outcome=st.selectbox("Final disposition",opts,key=f"final_outcome_{active['created_at']}"); rationale=st.text_area("Closure rationale",height=60,key=f"closure_rationale_{active['created_at']}")
            if st.button("Record closure",key=f"record_close_{active['created_at']}"):
                if rationale.strip(): log_case_event("Case closure recorded",f"{outcome} · rationale captured"); st.success("Closure recorded in the live activity trail.")
                else: st.error("Add a closure rationale first.")
    if st.session_state.case_activity:
        with st.expander(f"Live activity · {len(st.session_state.case_activity)} events",expanded=False):
            for e in reversed(st.session_state.case_activity[-12:]): st.markdown(f'<div class="audit-row"><div class="audit-time">{e["Timestamp"]}</div><div class="audit-event">{e["Event"]}</div><div class="audit-detail">{e["Detail"]}</div></div>',unsafe_allow_html=True)


# MODULE: Career Pathing
# ---------------------------------------------------------------------------
elif module == "Career Pathing":
    st.markdown('<div class="page-kicker">Talent Development</div>',unsafe_allow_html=True)
    st.title("Career Pathing")
    st.caption("See the next realistic roles for an employee and the few capabilities that matter most.")
    req_df=load_role_requirements(); scores_df=load_employee_scores(); courses_df=load_courses()
    if req_df is None or req_df.empty or scores_df is None or scores_df.empty: st.warning("Career Pathing needs RoleRequirements and EmployeeScores."); st.stop()
    name_to_id=dict(zip(df["Name"]+" ("+df["EmployeeID"]+")",df["EmployeeID"])); choice=st.selectbox("Employee",sorted(name_to_id.keys()),key="pathing_emp")
    emp_id=name_to_id[choice]; emp=df[df["EmployeeID"]==emp_id].iloc[0]; emp_scores=get_employee_scores(scores_df,emp_id)
    if emp_scores is None: st.info("No competency scores are available for this employee."); st.stop()
    st.markdown(f"<div class='profile-title'>{emp['Name']} <span>· {emp['EmployeeID']}</span></div>",unsafe_allow_html=True); st.markdown(f"<div class='profile-meta'><b>{emp['Role']}</b> · {emp['Department']} · {emp['TenureYears']:.1f} yrs</div>",unsafe_allow_html=True)
    options=top_career_matches(emp_scores,req_df,emp["Department"],emp["Role"],n=2)
    if not options: st.info("No next-role options are available in the current role architecture."); st.stop()
    st.markdown("### Recommended next roles")
    for i,opt in enumerate(options,1):
        same=opt["Department"]==emp["Department"]; role_reqs=get_role_requirements(req_df,opt["Department"],opt["Role"])
        with st.container(border=True):
            a,b,c=st.columns([2.5,1,1]); a.markdown(f"**{i}. {opt['Role']}**"); a.caption(f"{opt['Department']} · {('next role in current department' if same else 'cross-department option')}"); b.metric("Role fit",f"{opt['match_pct']}%",help="Screening signal from current competency levels vs target role requirements."); c.metric("Gaps",len(opt['gaps']))
            if opt['gaps']: st.caption("Priority: "+" · ".join(f"{g[0]} ({g[1]}/{g[2]})" for g in opt['gaps'][:3]))
            else: st.caption("Meets all recorded competency requirements.")
            with st.expander("Competency detail"):
                rows=[]
                for comp in COMPETENCY_COLS:
                    cur=float(emp_scores[comp]); req=float(role_reqs[comp]); rows.append({"Competency":comp,"Current":f"{cur:.0f}/5","Required":f"{req:.0f}/5","Gap":int(max(req-cur,0))})
                st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True)
            if opt['gaps'] and courses_df is not None:
                with st.expander("Recommended courses for these gaps"):
                    for comp,cur,req in opt['gaps'][:3]:
                        matched=match_courses_for_gap(courses_df,comp,float(cur),float(req),n=1)
                        if matched:
                            c=matched[0]
                            st.markdown(f"**{c['Title']}** · {c['Level']} · {c['DurationWeeks']}w · {c['Format']} ({c['Provider']})")
                            st.caption(c['match_reason'])
                        else:
                            st.caption(f"{comp}: no catalog course found for this competency.")

    st.markdown("### Development plan")
    all_gap_comps={g[0] for o in options for g in o['gaps']}
    plan_rows=[]
    if not all_gap_comps or courses_df is None:
        st.info("No competency gaps against the recommended next roles, so no course matching is needed right now.")
    else:
        for comp in sorted(all_gap_comps):
            cur=float(emp_scores[comp]); reqs=[get_role_requirements(req_df,o["Department"],o["Role"])[comp] for o in options]; req=float(max(reqs))
            matched=match_courses_for_gap(courses_df,comp,cur,req,n=1)
            if matched:
                c=matched[0]
                plan_rows.append({"Competency":comp,"Current":f"{cur:.0f}/5","Target":f"{req:.0f}/5","Recommended course":c['Title'],"Level":c['Level'],"Duration":f"{c['DurationWeeks']}w","Format":c['Format']})
        if plan_rows:
            st.dataframe(pd.DataFrame(plan_rows),use_container_width=True,hide_index=True)
    with st.expander("AI development guidance"):
        if all_gap_comps:
            prompt=f"Employee: {emp['Name']}; current role: {emp['Role']} ({emp['Department']}); next roles: {', '.join(o['Role']+' ('+str(o['match_pct'])+'% fit)' for o in options)}; gaps: {' | '.join(g[0] for o in options for g in o['gaps'][:2]) or 'none'}; matched courses: {', '.join(r['Recommended course'] for r in plan_rows) or 'none'}. Give 2 concise development options with different trade-offs. Use only these facts."
        else:
            prompt=f"Employee: {emp['Name']}; current role: {emp['Role']} ({emp['Department']}); tenure: {emp['TenureYears']:.1f} years. They already meet the recorded competency requirements for both recommended next roles: {', '.join(o['Role']+' ('+str(o['match_pct'])+'% fit)' for o in options)}. Use only these facts. Give a concise read on readiness and one concrete next step for the HRBP to discuss with the employee (e.g. stretch scope, timing, or which of the two roles to prioritize)."
        render_ai_note(prompt,session_key=f"ai_pathing_{emp_id}")

    with st.expander("Browse full course catalog"):
        if courses_df is None:
            st.warning(f"Couldn't find a Courses tab in {DATA_FILE}.")
        else:
            c1,c2=st.columns(2)
            with c1: comp_filter=st.multiselect("Competency",sorted(courses_df["Competency"].dropna().unique()),key="ld_comp_filter")
            with c2: level_filter=st.multiselect("Level",sorted(courses_df["Level"].dropna().unique()),key="ld_level_filter")
            filtered=courses_df.copy()
            if comp_filter: filtered=filtered[filtered["Competency"].isin(comp_filter)]
            if level_filter: filtered=filtered[filtered["Level"].isin(level_filter)]
            st.caption(f"{len(filtered):,} courses")
            st.dataframe(filtered[["CourseID","Title","Competency","Level","Format","DurationWeeks","Provider"]],use_container_width=True,hide_index=True)

    render_employee_profile(emp_id)


# MODULE: Product Analytics
# ---------------------------------------------------------------------------
elif module == "Product Analytics":
    st.markdown('<div class="page-kicker">Product Intelligence</div>',unsafe_allow_html=True)
    st.title("Product Analytics")
    st.caption("Monitor adoption, AI usage and user feedback. HR data is not exposed in product analytics.")

    ga4_data = get_ga4_dashboard_data(days=30)
    local = get_local_analytics()
    use_ga4 = bool(ga4_data.get("available"))

    # Prefer GA4 when the reporting connection is working; otherwise show only this-session data.
    if use_ga4:
        active_users = ga4_data.get("active_users", 0)
        sessions = ga4_data.get("sessions", 0)
        events = ga4_data.get("events", 0)
        modules = ga4_data.get("modules", {})
        ai_started = ga4_data.get("ai_started", 0)
        ai_success = ga4_data.get("ai_success", 0)
        ai_errors = ga4_data.get("ai_errors", 0)
        period_label = "Last 30 days · GA4"
    else:
        active_users = 1 if local.get("module_usage") else 0
        sessions = 1 if local.get("module_usage") else 0
        events = sum(local.get("actions", {}).values()) + sum(local.get("scenarios", {}).values())
        modules = local.get("module_usage", {})
        ai_started = local.get("ai_started", 0)
        ai_success = local.get("ai_success", 0)
        ai_errors = local.get("ai_errors", 0)
        period_label = "Current session"

    feedback_count = local.get("feedback_submitted", 0)
    useful_count = local.get("feedback_useful", 0)
    useful_rate = (useful_count / feedback_count * 100) if feedback_count else None
    success_rate = (ai_success / ai_started * 100) if ai_started else None

    st.caption(period_label)
    a,b,c,d,e = st.columns(5)
    a.metric("Active users", f"{active_users:,}", help="Unique active users reported by GA4 when historical reporting is connected. Otherwise this shows whether the current session has recorded module activity.")
    b.metric("Sessions", f"{sessions:,}")
    c.metric("AI analyses", f"{ai_success:,}", help="Successful AI review/insight completions recorded by the product. It is not a manually entered number.")
    d.metric("AI errors", f"{ai_errors:,}", help="AI requests that returned an error during the reporting period.")
    e.metric("Feedback", f"{feedback_count:,}", help="Feedback submissions captured by the product in the current session. Historical feedback counts are not inferred when unavailable.")

    left,right=st.columns([1.15,.85])
    with left:
        st.markdown("### Module usage")
        if modules:
            mod_df=pd.DataFrame([{"Module":k,"Uses":v} for k,v in sorted(modules.items(), key=lambda x:x[1], reverse=True)])
            st.dataframe(mod_df,use_container_width=True,hide_index=True)
        else:
            st.info("No module activity has been recorded yet.")
    with right:
        st.markdown("### Experience signals")
        st.metric("AI success rate", f"{success_rate:.0f}%" if success_rate is not None else "—", help="Successful AI requests divided by AI requests started.")
        st.metric("Helpful feedback", f"{useful_rate:.0f}%" if useful_rate is not None else "—", help="Share of submitted feedback marked useful. Calculated only from captured feedback.")
        st.metric("Tracked events", f"{events:,}")

    if not use_ga4:
        st.info("Historical GA4 reporting is not currently available, so this view is showing only data recorded in the current session. No historical numbers are invented.")
    else:
        st.success("GA4 historical reporting is connected. Metrics above are read from GA4 for the last 30 days.")

    with st.expander("GA4 connection status"):
        status=get_ga4_status()
        if ga4_reporting_configured():
            st.write("Reporting connection: configured")
            if status.get("last_error"):
                st.caption(f"Last collection status: {status['last_status']}; error type: {status['last_error']}")
            else:
                st.caption("Credentials and reporting property are configured.")
        else:
            st.write("Reporting connection: not configured")
            st.caption("Add GA4_PROPERTY_ID and the existing service-account credentials in Streamlit Secrets to enable historical reporting.")

    if ga4_data.get("trend"):
        st.markdown("### Usage trend")
        trend=pd.DataFrame(ga4_data["trend"])
        if not trend.empty:
            trend["Date"]=pd.to_datetime(trend["Date"],format="%Y%m%d",errors="coerce")
            st.line_chart(trend.set_index("Date")[["Active users","Sessions","Events"]],height=230)

