# Verification • 23 December 2026

Python 3.12.16 on Linux with Streamlit 1.69.0. Run the suite again on your computer with TEST_WINDOWS.bat after setup.

| Check | Result |
| --- | --- |
| Original package | All 5 original tests passed before edits |
| Metadata, timing, receipts and upload body | 5 tests passed |
| Additional safety and API response checks | 9 tests passed |
| Streamlit interaction tests with simulated services | 5 tests passed |
| Local browser smoke check | Opened the app in headless Chromium, loaded the Hindi sample, observed 100/100 on the example and a disabled upload button |
| Python dependencies | pip check passed |

The suite covers same-channel duplicate attempts, concurrent reservations, confirmation after edits, clearing previous metadata, unverified status, failed or mismatched schedules, midnight conversion and malformed metadata. It uses temporary files and simulated service calls.

Windows launch scripts, live Google authentication, Gemini output quality, upload processing and actual publication have not been tested on a live account. No keys, tokens, personal media or upload database are included.
