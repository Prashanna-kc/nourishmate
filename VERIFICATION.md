# Delivery verification

## Passed
- Django 5.2.20 system check: no issues.
- `python manage.py test care --parallel 1`: 33 tests passed on the Gemini revision.
- Clean source copy migrated into a new empty SQLite database.
- `makemigrations --check --dry-run`: no model/migration differences.
- Previous Gateway helper has been replaced by the official Google Gemini Python SDK; no JavaScript helper is required.
- Source staging inspected for unwanted files: no real `.env`, keys, local secret, SQLite patient/test data, dependencies, build output, caches or `.git` metadata.

- Browser checks passed: signup, personalised dashboard, reminder creation/completion, journal creation/editing, appointment save, local chatbot reply, permanent garden flower, saved dark-mode preferences, and 390px phone layout without horizontal overflow.
- Desktop, phone, dark-mode, companion and garden screenshots were visually inspected. No browser page or console errors remained.

## Automated coverage
Account signup and private-page protection; all main page templates; reminder/appointment/journal ownership; journal create/edit/delete; reminder timezone conversion; appointment create/edit/history/delete; invalid timezone rejection; permanent flowers and one reward per activity per day; no missed-reminder penalties or nourishment conditions; POST-only completion; private opted-in notifications and appointment notification window; external AI opt-in; explicitly labelled local help and unknown answers; no saved chat without consent; no automatic journal sharing; scoped consented history; history deletion and clear; draft-preserving AI failures with no automatic retry; refusal of diagnosis/calorie/weight-loss/meal/exercise requests; urgent local help for crisis phrases; CSRF protection; token-authenticated robot requests, minimal non-private responses, allowed event validation and token revocation.

## Not verified / not release-ready
- Paid live model output or the user's external API key. AI success/failure paths were mocked; the helper was type-checked, not live clinically evaluated.
- Physical robot hardware, firmware, TLS connectivity or the incomplete communication specification.
- Actual browser notification delivery across operating systems or notifications when the app is closed; closed-app delivery is not implemented.
- Production hosting, SMTP mail delivery, backup policies, compliance or clinical safety. This is local-development source; obtain professional review before use with real patient data.

## Gemini revision checks
- Official SDK client configuration, fixed product-question payloads, synthetic key isolation, 30-second timeout and retries disabled: tested with mocks.
- Consent and owner scoping, no private database records or raw personal prose in requests, product follow-up topic context, missing key, blank/blocked replies, provider errors and secondary response safeguard: passed.
- Browser: enabled Gemini consent; checked loading and response rendering with a stubbed success response; exercised the actual Django missing-key failure and verified draft preservation and restored Send button. Phone layout at 390px has no horizontal overflow. Chat screenshot inspected.
- Existing CSS, layout templates (apart from chat status/privacy words), hardware documentation, models and migrations remain byte-identical to the original archive. Chat JavaScript changes only normalize non-JSON network errors.
- No live Gemini key was supplied or tested. The real Gemini output, account model access, billing, full clinical safety and deployment remain unverified.
- Gemini intentionally receives approved fixed product questions and topic markers only; personal/recovery free text gets local support rather than unrestricted external AI replies.
