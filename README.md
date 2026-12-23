# RawFact Publisher

A local Streamlit dashboard for Hindi video creators. Prepare a YouTube draft, review metadata, and schedule a single upload in India Standard Time.

[Windows setup in Hinglish](README_HINGLISH.md) · [Checks performed](TEST_REPORT.md) · [Contributing](CONTRIBUTING.md) · [MIT license](LICENSE)

## Try it without an account

On Windows, extract the ZIP and open **START_WINDOWS.bat** with Python 3.12 installed. For Linux or macOS, run these commands from this directory.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py --server.address 127.0.0.1
```

Click **Try a Hindi example**, edit the copper pipe experiment title and download the metadata as JSON. No API credentials are needed for the example or manual editing. Selecting a file replaces the example. The score measures seven editorial checks. Review relevance and scientific accuracy yourself.

## Data and controls

| Action | Where the data goes |
| --- | --- |
| Manual editing and validation | Browser and local Streamlit process |
| Generate with Gemini | Selected video and prompt go to Google. Remote deletion is attempted after analysis. |
| Connect YouTube | Google OAuth. The local token can authorize uploads. Protect it like a password. |
| Upload | Video and reviewed metadata go to YouTube. The app checks the returned video ID via a separate lookup. |
| Upload history | Local SQLite database with filenames, digests, channel IDs, timestamps and outcomes |

Keep the app on loopback. Use a trusted machine. Keep credentials, media, and local_data private. Removing the local token does not revoke Google access. Review [account permissions](https://myaccount.google.com/permissions) separately. Never distribute the working directory after setup.

## Scope

The app expects Hindi audio, handles one video at a time and accepts files up to 500 MB. The Shorts setting guides metadata generation. YouTube determines classification. This build does not post to Instagram, watch folders or automatically retry ambiguous uploads. A scheduled receipt is a point-in-time observation. Confirm processing and visibility in Studio.

## Development

Use Python 3.11 or 3.12. After installing requirements, run `python -m unittest discover -v` in the activated environment. Run `python -m unittest test_core test_safety` for standard-library checks only. The UI suite uses an isolated folder and simulated provider responses. Use synthetic fixtures for bug reports.

- **app.py** handles draft editing, confirmations and local receipts.
- **core.py** validates metadata, converts times, classifies status and reserves uploads transactionally.
- **services.py** isolates optional Google services.
- **test_app.py**, **test_core.py** and **test_safety.py** cover UI interactions and safety checks.

[YouTube upload](https://developers.google.com/youtube/data/reference/rest/v3/videos/insert) · [Video status fields](https://developers.google.com/youtube/data/reference/rest/v3/videos) · [Gemini video input](https://ai.google.dev/gemini-api/docs/video-understanding) · [Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing)
