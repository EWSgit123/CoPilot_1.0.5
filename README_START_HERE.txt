AI HRBP TOOL - FINAL ANALYTICS VERSION
======================================

This package keeps the existing HRBP modules and Google Sheets feedback,
and adds a visible "Product Analytics" module plus optional GA4 tracking.

IMPORTANT: Secret files are intentionally NOT included.
Keep your existing .env and .streamlit/secrets.toml from your working project.
Do not delete them.

FILES
-----
app.py                     Main Streamlit app
analytics_tracker.py      Optional GA4 + local session tracking
hr_data.xlsx              HRBP demo data
requirements.txt          Python dependencies
GA4_SETUP.md              GA4 setup instructions
.env.example              Example environment variables
.streamlit/secrets.toml.example  Example Streamlit secrets structure

SAFE UPDATE STEPS
-----------------
1. Back up your current working HRBP project folder.
2. Copy the files in this package into the working project.
3. KEEP your existing .env file.
4. KEEP your existing .streamlit/secrets.toml file, especially the
   [gcp_service_account] section used for Google Sheets feedback.
5. Do not create a second feedback system.
6. Run:
      streamlit run app.py

PRODUCT ANALYTICS
-----------------
The sidebar now includes:
  Product Analytics

It shows:
- modules used in the current session
- tracked actions/scenarios in the current session
- AI requests and technical AI errors
- existing Google Sheets feedback, when configured
- whether GA4 is configured

GA4
---
GA4 is optional and fail-safe. If it is not configured, the app still runs.
See GA4_SETUP.md for the two values to add:
  GA4_MEASUREMENT_ID
  GA4_API_SECRET

GEMINI
------
The app reads GEMINI_API_KEY from either:
- .env (recommended for local development), or
- Streamlit Secrets

If you already have a working Gemini .env, keep it.

SECURITY
--------
Do not put your real Gemini key, GA4 API secret, or Google service-account
credentials into this package or commit them to source control.


Architecture update: Hire From Within is now integrated into Workforce Planning & Staffing under Internal staffing.
