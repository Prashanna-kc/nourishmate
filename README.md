# NourishMate — Django download
Small steps. Gentle reminders. A little support every day.

This is a standalone Django application for your own computer, not an application running inside Lovable's preview. Python 3.11+ is required. Internet is needed once to install dependencies. Data is saved locally in SQLite; no demo patient data or default accounts are included.

## Start on macOS / Linux
1. Extract this ZIP and open a terminal inside the `nourishmate` folder.
2. Run:
```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py runserver 127.0.0.1:8000
```
3. Visit http://127.0.0.1:8000 and choose **Create an account**.

## Start on Windows PowerShell
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py migrate
python manage.py runserver 127.0.0.1:8000
```
If PowerShell does not permit activation, use `.\.venv\Scripts\python.exe` instead of `python` in the remaining commands.

## What is included
- Private accounts, sign-in, sign-out, password reset (links print in your local server terminal by default).
- Personal dashboard; reminders with create/edit/delete/complete; appointments with upcoming/history sections; private journal with create/edit/delete and a generic reflection prompt.
- Persistent timezone, light/dark, garden and consent preferences.
- Optional in-app and browser notifications while a page is open. No email reminders, background push, offline mode or scheduled notification worker is included. You must keep the app open; this is not a clinically dependable reminder service.
- Bloom & Grow: three flower styles, permanent optional daily activity flowers, butterfly unlock and meadow/moonlight styling. No body measurements, calories, reward removal, streaks, penalties or food conditions.
- Built-in companion with local product documentation help, conservative safety responses and optional real AI integration. Local help is explicitly labelled and is **not** an LLM.
- Authenticated prototype robot REST API, token registration/revocation and ping/touch event recording. No firmware, motor/speaker control, pulse collection or tested physical robot connection.

## Enable Google Gemini (optional)
The existing Django POST `/companion/send/` endpoint is the secure backend. It requires sign-in and CSRF protection; the browser calls only Django. Google’s official `google-genai` Python SDK calls the Gemini Developer API server-side. No Bun, Gateway, Supabase or separate frontend API key is needed.

1. Create a Gemini API key in [Google AI Studio](https://aistudio.google.com/apikey). Review [Gemini API terms](https://ai.google.dev/gemini-api/terms) and usage charges before enabling it.
2. Store it on **your Django server** in a private environment variable named `GEMINI_API_KEY`. For local development only, you may place it in your ignored `.env`. Never commit it, paste it into browser code, or put it in a public environment variable. No key is bundled or saved for you in this download.
3. Set `AI_ENABLED=true` and restart Django. The default is `GEMINI_MODEL=gemini-3.8-flash`, listed as stable on Google's [model catalogue](https://ai.google.dev/gemini-api/docs/models). You can change this server-only variable if availability changes. Actual access for your key is unverified.
4. Sign in and enable Gemini consent in **Settings**. Saved chat consent is separate and off by default; enable it for follow-up topic context across requests. Turning history off or choosing Clear conversation deletes saved messages. Without Gemini consent, local documentation help remains available and clearly labelled.

### Strict personal-data boundary
Gemini receives fixed questions selected from a local set of NourishMate topics/actions, plus approved documentation. **No raw user prose is forwarded**, even when it contains a product keyword. Recent consented user messages are converted to fixed product questions; previous assistant answers are replaced with fixed topic markers. This preserves product topic follow-ups (e.g. “How do I create a reminder?” then “How do I change it?”) without sending personal information. Journals, reminders, appointments, profile/account data, device data and browser transcripts are not queried for Gemini. An unrestricted personal/support message receives a local privacy explanation rather than being sent out. This intentionally does not provide unrestricted Gemini therapy or personal chat.

Product facts include purpose, dashboard, reminders and notification limits, appointments, journal privacy, settings, Bloom & Grow and prototype hardware. It cannot operate features or claim a physical robot connection. Safety checks run before external calls and the system instructions prohibit diagnosis, treatment, calorie/weight targets, independent meal/exercise plans and replacement of professionals. These measures are not comprehensive clinical safeguards; professional review is required before patient use.

Google's processing, retention and compliance practices have not been independently verified here. Consult Google's own terms and documentation before enabling external requests. This app cannot establish clinical or regulatory readiness.

Requests have a 30-second SDK timeout and automatic retries disabled. Blank/blocked responses, missing keys, authentication failures, quota errors, network errors and timeouts return a friendly error without exposing provider details or saving the failed exchange. Drafts remain in the chat box; success is rendered as text, never executable HTML. No live paid model request was tested.

## Update an existing installation
Back up your existing source, private `.env` and database first. Replace the source files with this version but retain your own `.env`, database and server secret; no model changes or data migration are required. Install `requirements.txt`, configure Gemini as above and restart Django. The obsolete `ai/` Gateway helper is no longer used. All website styling, layout, animations and non-chat features are preserved.

## Tests
```sh
python manage.py check
python manage.py test care
```
See `VERIFICATION.md` for the checks performed on this delivery.

## Robot protocol prototype
Read `docs/robot-api.md`. The original robot brief was cut off mid-sentence. The version-1 protocol is a proposed scaffold, not a claim about existing firmware. Provide the remaining communication requirements before integrating real hardware.

## Privacy and deployment
This download is for local development. Use synthetic data until a qualified team reviews it. Owners are isolated at the application level; operators with filesystem/database/backup access can read underlying data. There is no application-level database encryption, clinical audit logging, encryption-key management, or compliance certification. Protect your computer, SQLite database, private `.env` and backups. Deleting journal/appointment/reminder records removes them from the active database, not previously copied backups.

Do not expose `runserver` to the internet. Production needs a proper HTTPS WSGI server, protected database/backups, production static serving, SMTP for password resets, monitoring and privacy/security/clinical review. Set `DJANGO_DEBUG=false`, a strong `DJANGO_SECRET_KEY` and exact `DJANGO_ALLOWED_HOSTS`; secure cookies and HTTPS redirection then become mandatory. Do not disable secure settings to work around a deployment error. PostgreSQL and a dependable scheduling system are future deployment work, not included configuration. Run `python manage.py check --deploy` with production settings and address warnings. There is no clinician/admin interface or cross-account access role in this download.
