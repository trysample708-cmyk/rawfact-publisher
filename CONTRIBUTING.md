# Contributing

Try the Hindi example before connecting a Google account. Report problems with the operating system, Python version, steps to reproduce, expected result and observed result. For scheduling issues, include a sample local time and the UTC time you expected.

Use invented filenames and mock channel IDs. Remove personal data, keys, OAuth files, tokens, logs, browser cookies and video links before posting. If a credential was exposed, revoke it with its provider.

For a change, keep the patch focused and add a test that reproduces the issue. Run the following in a virtual environment with Python 3.12.

```sh
python -m pip install -r requirements.txt
python -m unittest discover -v
```

Do not make real uploads from tests. Keep private drafts as the default, ensure changing a target cancels confirmation, and never mark an upload as scheduled without checking its timestamp.
