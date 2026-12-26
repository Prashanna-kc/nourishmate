# Proposed robot REST API, version 1
This scaffold is for future ESP32 work. Hardware in the brief: Quarky, ESP32, Arduino Uno, ultrasonic sensor, touch sensor, speaker, optional pulse sensor. The brief did not finish its communication requirements. No firmware is included and no hardware was tested. Do not use this for medical monitoring.

1. Sign in and open **Robot**; register a device. Copy the one-time token into private device configuration. Only its SHA-256 digest is stored by Django. Revoke it on the Robot page to invalidate it immediately.
2. Include `Authorization: Bearer YOUR_DEVICE_TOKEN` in every device request. Never put tokens in URLs.
3. `GET /api/robot/status/` returns only `status`, `protocol_version`, and a static encouragement. It exposes no journals, appointment data or reminder titles.
4. `POST /api/robot/event/`, JSON `{"event":"touch"}` or `{"event":"ping"}` records the event and updates last-seen time. Other fields and sensor/medical values are rejected with 400. Missing/invalid/revoked token yields 401. Only the token-authenticated POST endpoint is CSRF-exempt; account actions retain CSRF protection.

Example (replace the placeholder locally, never publish a real token):
```sh
curl -H 'Authorization: Bearer YOUR_DEVICE_TOKEN' http://127.0.0.1:8000/api/robot/status/
curl -X POST -H 'Authorization: Bearer YOUR_DEVICE_TOKEN' -H 'Content-Type: application/json' -d '{"event":"ping"}' http://127.0.0.1:8000/api/robot/event/
```
The ESP32 cannot reach your computer's 127.0.0.1. Real hardware requires a deliberately configured reachable HTTPS service and valid certificates, verified TLS on the ESP32, and firmware work. Never expose Django's development server or relax certificate verification. Firmware must never contain a Lovable AI key; this API does not proxy model calls.
