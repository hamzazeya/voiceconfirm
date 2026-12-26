# Contributing

Contributions are welcome under the MIT licence. Open an issue for a reproducible bug or proposed change before submitting a substantial pull request. For local changes:

1. Explain the behavior change or reproducible defect.
2. Add a regression test using fictional phone numbers or synthetic transcripts.
3. Run `PYTHONPATH=src python -m unittest discover -s tests -v`.
4. Keep the public API and README consistent. Avoid new runtime dependencies without a clear need.

Do not include real caller details, call recordings, transcripts, access tokens or credentials in code, tests, screenshots or reports. Document any new limitations and preserve attribution for reused work.
