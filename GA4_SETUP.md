# GA4 setup for the AI HRBP tool

This version adds an optional, fail-safe GA4 tracking layer. The app still works if GA4 is not configured.

## 1. Create a GA4 property and Web data stream

In Google Analytics, create/select your property and create a Web data stream for the app. Copy the **Measurement ID** (looks like `G-XXXXXXXXXX`).

## 2. Create the Measurement Protocol API secret

In the same Web data stream, open **Measurement Protocol API secrets**, create a secret, and copy it.

## 3. Add the values to your local `.env`

Keep your existing Gemini key and add:

```text
GEMINI_API_KEY=your_existing_key
GA4_MEASUREMENT_ID=G-XXXXXXXXXX
GA4_API_SECRET=your_secret
```

Do not share or commit the GA4 API secret.

## 4. Run the app

```text
streamlit run app.py
```

## Events currently sent

- `module_opened` — a module is opened once per Streamlit session.
- `scenario_used` — a Workforce Planning planning scenario is used once per session.
- `action_used` — an existing action button/form is used (for example an AI review, offer check, or case opening).
- `ai_request` — records `started` and `success` states for AI calls.
- `ai_error` — records the error type when an AI call fails.
- `feedback_submitted` — sends module, useful yes/no, and feedback reason. The free-text comment stays in Google Sheets and is NOT sent to GA4.

No employee names, employee IDs, HR record contents, AI prompts, AI responses, or feedback comments are sent to GA4.

## Important

The GA4 layer is deliberately fail-safe. If GA4 is missing or temporarily unavailable, the HRBP app continues to work and existing Google Sheets feedback continues to use its current path.

## Historical reporting inside Product Usage & Experience

GA4 event collection uses `GA4_MEASUREMENT_ID` and `GA4_API_SECRET`. To display historical GA4 data inside the Streamlit Product Usage & Experience dashboard, additionally configure:

- `GA4_PROPERTY_ID` — numeric GA4 property ID.
- `GA4_SERVICE_ACCOUNT_JSON` — service-account JSON as a single Streamlit secret string.

The service account must have Viewer access to the GA4 property, and the Google Analytics Data API must be enabled for the relevant Google Cloud project.

If these reporting credentials are not configured or GA4 cannot be reached, the dashboard will show an explicit unavailable state. It will NOT substitute current-session counters for historical adoption, usage, or trend metrics.
