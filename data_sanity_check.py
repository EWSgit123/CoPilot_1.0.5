"""
Data sanity check for hr_data.xlsx.

Run this before every user-testing round (and after any data edit) to catch
issues that would silently break a module or produce a misleading number
in front of a user. Exits with a non-zero status if any FAIL is found.

Usage:
    python data_sanity_check.py
"""
import sys
import pandas as pd

FILE = "hr_data.xlsx"
issues = []
warnings = []


def fail(msg):
    issues.append(msg)


def warn(msg):
    warnings.append(msg)


def load(sheet):
    try:
        return pd.read_excel(FILE, sheet_name=sheet)
    except Exception as e:
        fail(f"Could not read sheet '{sheet}': {e}")
        return None


xl = pd.ExcelFile(FILE)
sheets = set(xl.sheet_names)

REQUIRED_SHEETS = {
    "Employees", "Benchmarks", "AttritionHistory", "EngagementSurveys",
    "CaseLog", "Competencies", "RoleRequirements", "EmployeeScores",
    "Courses", "WorkforceDrivers", "WorkforceScenarios",
}
missing_sheets = REQUIRED_SHEETS - sheets
if missing_sheets:
    fail(f"Missing required sheet(s): {sorted(missing_sheets)}")

COMPETENCY_COLS = [
    "Stakeholder Management", "People Leadership", "Strategic Thinking",
    "Execution & Delivery", "Data & Analytics", "Communication",
    "Domain Expertise", "Customer Focus",
]

emp = load("Employees")
scores = load("EmployeeScores")
req = load("RoleRequirements")
survey = load("EngagementSurveys")
caselog = load("CaseLog")
attrition = load("AttritionHistory")
benchmarks = load("Benchmarks")
courses = load("Courses")
drivers = load("WorkforceDrivers")
scenarios = load("WorkforceScenarios")
competencies = load("Competencies")

# --- Employees ---------------------------------------------------------
if emp is not None:
    dupes = emp["EmployeeID"][emp["EmployeeID"].duplicated()].tolist()
    if dupes:
        fail(f"Employees: duplicate EmployeeID values: {dupes}")
    if emp["EmployeeID"].isna().any():
        fail("Employees: blank EmployeeID in one or more rows")
    for col in ["Name", "Department", "Role", "Status"]:
        if col not in emp.columns:
            fail(f"Employees: missing required column '{col}'")
        elif emp[col].isna().any():
            warn(f"Employees: {emp[col].isna().sum()} row(s) have blank {col}")
    RATING_ORDER = ["Below Expectations", "Meets", "Exceeds", "Outstanding"]
    for col in ["Rating_Cycle1", "Rating_Cycle2", "Rating_Cycle3"]:
        if col in emp.columns:
            bad = emp[emp[col].notna() & ~emp[col].isin(RATING_ORDER)]
            if not bad.empty:
                fail(f"Employees: {col} has value(s) outside {RATING_ORDER} for {bad['EmployeeID'].tolist()} (app.py does RATING_ORDER.index(...) and will crash on an unrecognized value)")
    if "TenureYears" in emp.columns and (emp["TenureYears"] < 0).any():
        fail("Employees: negative TenureYears found")
    if "CurrentCTC_INR" in emp.columns and (emp["CurrentCTC_INR"] <= 0).any():
        fail("Employees: non-positive CurrentCTC_INR found")
    valid_status = {"Active", "Exited", "On Leave"}
    if "Status" in emp.columns:
        bad_status = set(emp["Status"].dropna().unique()) - valid_status
        if bad_status:
            warn(f"Employees: unexpected Status value(s) {bad_status} (expected {valid_status})")
    active_ids = set(emp.loc[emp["Status"].fillna("Active") == "Active", "EmployeeID"]) if "Status" in emp.columns else set(emp["EmployeeID"])
    all_emp_ids = set(emp["EmployeeID"])

# --- EmployeeScores <-> Employees / RoleRequirements columns -----------
if scores is not None and emp is not None:
    missing_score_cols = [c for c in COMPETENCY_COLS if c not in scores.columns]
    if missing_score_cols:
        fail(f"EmployeeScores: missing competency column(s) {missing_score_cols}")
    orphan_scores = set(scores["EmployeeID"]) - all_emp_ids
    if orphan_scores:
        fail(f"EmployeeScores: EmployeeID(s) not found in Employees: {sorted(orphan_scores)}")
    no_score = all_emp_ids - set(scores["EmployeeID"])
    if no_score:
        fail(f"EmployeeScores: {len(no_score)} employee(s) have no competency scores row: {sorted(no_score)[:10]}{'...' if len(no_score) > 10 else ''}")
    for c in COMPETENCY_COLS:
        if c in scores.columns:
            bad = scores[~scores[c].between(1, 5) & scores[c].notna()]
            if not bad.empty:
                fail(f"EmployeeScores: '{c}' out of 1-5 range for {bad['EmployeeID'].tolist()}")

if req is not None and emp is not None:
    missing_req_cols = [c for c in COMPETENCY_COLS if c not in req.columns]
    if missing_req_cols:
        fail(f"RoleRequirements: missing competency column(s) {missing_req_cols}")
    role_pairs_req = set(zip(req["Department"], req["Role"]))
    role_pairs_emp = set(zip(emp["Department"], emp["Role"]))
    missing_roles = role_pairs_emp - role_pairs_req
    if missing_roles:
        warn(f"RoleRequirements: {len(missing_roles)} (Department, Role) combo(s) from Employees have no requirements row — Promotion Check/Career Pathing/Staffing will skip these employees: {sorted(missing_roles)[:10]}")
    for c in COMPETENCY_COLS:
        if c in req.columns:
            bad = req[~req[c].between(1, 5) & req[c].notna()]
            if not bad.empty:
                fail(f"RoleRequirements: '{c}' out of 1-5 range for rows {bad[['Department','Role']].values.tolist()}")

# --- EngagementSurveys ---------------------------------------------------
if survey is not None and emp is not None:
    orphan_survey = set(survey["EmployeeID"]) - all_emp_ids
    if orphan_survey:
        fail(f"EngagementSurveys: EmployeeID(s) not found in Employees: {sorted(orphan_survey)[:10]}")
    for col in ["EngagementScore", "ManagerRelationshipScore", "CareerGrowthScore"]:
        if col in survey.columns:
            bad = survey[~survey[col].between(1, 5) & survey[col].notna()]
            if not bad.empty:
                fail(f"EngagementSurveys: '{col}' out of 1-5 range in {len(bad)} row(s)")
    if survey.duplicated(subset=["EmployeeID", "Quarter"]).any():
        warn("EngagementSurveys: duplicate (EmployeeID, Quarter) rows found — averages/trends may double-count")

# --- CaseLog ---------------------------------------------------------
if caselog is not None:
    if caselog["CaseID"].duplicated().any():
        fail("CaseLog: duplicate CaseID values found")
    if "PolicyApplied" in caselog.columns and caselog["PolicyApplied"].isna().any():
        warn(f"CaseLog: {caselog['PolicyApplied'].isna().sum()} row(s) missing PolicyApplied — policy fallback lookup may fail for those categories")
    if "Outcome" in caselog.columns and caselog["Outcome"].isna().any():
        warn("CaseLog: some rows missing Outcome")

# --- AttritionHistory ---------------------------------------------------
if attrition is not None and emp is not None:
    dept_set_emp = set(emp["Department"].dropna())
    dept_set_att = set(attrition["Department"].dropna())
    unknown_depts = dept_set_att - dept_set_emp
    if unknown_depts:
        warn(f"AttritionHistory: department(s) not present in current Employees: {sorted(unknown_depts)} — Workforce Planning attrition calc will ignore these")

# --- Benchmarks ---------------------------------------------------------
if benchmarks is not None and emp is not None:
    role_pairs_bm = set(zip(benchmarks["Department"], benchmarks["Role"]))
    missing_bm = role_pairs_emp - role_pairs_bm if req is not None else set()
    if missing_bm:
        warn(f"Benchmarks: {len(missing_bm)} (Department, Role) combo(s) have no external hiring benchmark row")

# --- WorkforceDrivers / WorkforceScenarios ------------------------------
if drivers is not None and emp is not None:
    driver_depts = set(drivers["Department"].dropna())
    emp_depts = set(emp["Department"].dropna())
    missing_driver_depts = emp_depts - driver_depts
    if missing_driver_depts:
        fail(f"WorkforceDrivers: missing driver row for department(s) present in Employees: {sorted(missing_driver_depts)} — Workforce Planning requires drivers.dropna() and will st.stop() if drivers_df is None, and silently omit these departments from the plan otherwise")
    if (drivers["CurrentProductivityPerFTE"] <= 0).any():
        fail("WorkforceDrivers: non-positive CurrentProductivityPerFTE found (causes division/ceil issues)")

if scenarios is not None:
    if "Base" not in scenarios["Scenario"].values:
        warn("WorkforceScenarios: no 'Base' scenario found — app falls back to the first row as default")
    for col in ["DemandGrowthPct", "ProductivityImprovementPct", "AttritionAdjustmentPct"]:
        if col not in scenarios.columns:
            fail(f"WorkforceScenarios: missing column '{col}'")

# --- Courses / Competencies ---------------------------------------------
if courses is not None and competencies is not None:
    course_comps = set(courses["Competency"].dropna())
    known_comps = set(competencies["Competency"].dropna())
    unknown_course_comps = course_comps - known_comps
    if unknown_course_comps:
        warn(f"Courses: competency label(s) not in Competencies sheet: {sorted(unknown_course_comps)}")
    uncovered_comps = known_comps - course_comps
    if uncovered_comps:
        warn(f"Courses: competency/competencies with no course mapped to them (gap coaching will show 'no catalog course found'): {sorted(uncovered_comps)}")

# --- Cross-cutting: every Employee has a competency row for their OWN role requirement (used everywhere) ---
if emp is not None and req is not None and scores is not None:
    have_req = set(zip(req["Department"], req["Role"]))
    have_scores = set(scores["EmployeeID"])
    both_missing = 0
    for _, r in emp.iterrows():
        if (r["Department"], r["Role"]) not in have_req and r["EmployeeID"] not in have_scores:
            both_missing += 1
    if both_missing:
        warn(f"{both_missing} employee(s) are missing BOTH a role-requirements row and a scores row — they will be silently excluded from every fit calculation")

# --- Report --------------------------------------------------------------
print(f"Checked {FILE}: {len(sheets)} sheet(s) found.\n")

if issues:
    print(f"FAIL ({len(issues)}):")
    for i in issues:
        print(f"  - {i}")
else:
    print("FAIL: none")

print()
if warnings:
    print(f"WARN ({len(warnings)}):")
    for w in warnings:
        print(f"  - {w}")
else:
    print("WARN: none")

print()
if issues:
    print("Result: FAILED — fix the FAIL items above before user testing.")
    sys.exit(1)
else:
    print("Result: PASSED (warnings, if any, are non-blocking but worth reviewing).")
    sys.exit(0)
