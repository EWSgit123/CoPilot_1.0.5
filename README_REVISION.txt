AI HRBP — Compact Product UI & Module Revision

This revision applies a compact, decision-oriented UI across the tool.

Major changes
- Overview removed.
- Product Usage / Product Admin removed from navigation.
- Global typography, cards, spacing, tabs and metrics reduced to avoid oversized/manual-like pages.
- Employee Database now keeps the employee profile compact and uses tabs for detail.
- Workforce Planning is a compact dashboard with dynamic demand/supply, staffing gaps and action views.
- Promotion Check now clearly shows both available next career roles when the role architecture supports them.
- Hire From Within is now a ranked internal-candidate table; employee details appear only after selecting a candidate.
- Removed repeated candidate-by-candidate accordions and technical “weighted readiness” labels.
- Engagement Pulse now calculates the lowest scored dimension from the selected data scope, so the priority area changes with the data/filters.
- Case Handling no longer uses the three large introductory explanation cards. Policy, precedent, investigation and closure are contained in a compact workflow.
- Case activity trail is generated from completed actions in the current case session rather than a hardcoded sequence.
- Career Pathing uses compact next-role cards with competency detail behind drill-downs.
- L&D Catalog is compact and remains available as the development-course reference.
- Explanatory/model details are kept behind tooltips or compact expanders rather than displayed as long manual text.

Data / logic notes
- Role ladder fallback continues to use RoleRequirements row order when a RoleLadders sheet is absent.
- Case policy fallback continues to use CaseLog.PolicyApplied when CaseLibrary is absent.
- Hire From Within uses RoleRequirements competency requirements and role weights for screening.
- Promotion Check and Career Pathing share the same role architecture logic.
- No employee workbook data is overwritten by the app.

Validation performed
- app.py compiles successfully with Python bytecode compilation.
- hr_data.xlsx contains 160 employees and 160 EmployeeScores records.
- RoleRequirements currently contains the Retail Operations ladder: Store Associate → Store Manager → Area Manager → Regional Manager.
- Streamlit was not available in the build environment, so a live browser rendering check must still be completed in the target Streamlit environment.
