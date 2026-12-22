# Contributing

Open an issue with the expected outcome, actual outcome, reproducible steps and a minimal synthetic fixture. Contributions involving business operations must default to read-only, fail safely on ambiguous evidence and include tests for replay and tenant scoping.

Run `python -m unittest discover -s tests -v` before submitting a change. Do not include secrets, live customer data or third-party code without a compatible license and attribution.

We especially welcome provider adapters, independent evidence definitions and reproducible tests of delayed or failed commitments.
