# AI HRBP — Compact Decision Intelligence Revision

This package combines the latest UI and logic revision for the AI HRBP tool.

## Included
- `app.py` — Streamlit application
- `hr_data.xlsx` — current workbook used by this revision
- `analytics_tracker.py` — local/GA4 usage tracking helper
- `requirements.txt` — Python dependencies
- `.env.example` — environment-variable template (no secrets)
- `.streamlit/config.toml` — Streamlit theme/server defaults
- `GA4_SETUP.md` — optional GA4 setup
- `COMPETENCY_FRAMEWORK.md` — competency framework reference

## Key changes
- Overview removed from navigation.
- Product Usage & Experience / Product Admin removed.
- Global typography, spacing and metric sizing reduced.
- Employee profiles use a compact summary strip and tabs.
- Role fit is business-facing and methodology is kept in tooltips/expanders.
- Promotion Check and Career Pathing use the ordered career ladder: immediate next role first, then next progression role; cross-functional options are fallback only.
- RoleLadders gracefully falls back to RoleRequirements row order when RoleLadders/Level are absent.
- Engagement priority is calculated from the stored score dimensions; recorded `TopTheme` is shown separately.
- Workforce "Needs attention" is generated from the selected scenario's actual staffing gaps.
- Case Handling no longer uses the three introductory explanation cards.
- Case audit trail is generated from completed workspace actions and rendered after the workflow so new events appear immediately.
- Case policy fallback uses `CaseLog.PolicyApplied` only when a separate `CaseLibrary` is unavailable.

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

Add `GEMINI_API_KEY` to `.env` for AI features. Do not commit secrets.

## Password gating (user testing)
The app requires a password before it renders anything. Set `APP_PASSWORD` in `.env` (local) or in Streamlit secrets (deployed) — pick your own value, share it with testers separately, and rotate it whenever you start a new testing round. If `APP_PASSWORD` isn't set, the app shows a config error instead of opening.

## Data sanity check
Before opening any build to testers (or after editing `hr_data.xlsx`), run:
```bash
python data_sanity_check.py
```
It checks `hr_data.xlsx` for duplicate/missing IDs, out-of-range ratings and competency scores, orphaned foreign keys (e.g. a survey row for an employee that no longer exists), and other integrity issues, and exits non-zero if anything would break a module.
