# UPI collect approval and replay cases

A user approves a single ₹500.00 collect debit from account:demo to shop@mock.
The synthetic payload uses integer paise, sorted JSON keys and compact UTF-8
encoding. Binding checks the exact bytes. These field names are provisional
until integration with the pod mock.

| Attempt | Decision | Reason |
| --- | --- | --- |
| Exact match, only an unrelated approval consumed | allow | bound |
| Increase the debit by one paise | deny | payload_mismatch |
| Substitute other@mock | deny | payload_mismatch |
| Change the source account | deny | payload_mismatch |
| Switch from collect to mandate | deny | payload_mismatch |
| Change the acting user | deny | principal_mismatch |
| Repeat the original debit after consumption | deny | approval_replayed |
| Change the amount after consumption | deny | approval_replayed |

Each case starts with a fresh copy of the packaged allow-bound record. Both
replay cases require an initial allow. The test then supplies consumption
history explicitly. The last case checks that replay takes precedence over
payload mismatch in agent-evidence-vectors 0.41.0.

Run from the project root with Python 3.12 and the starter test dependencies.

    python -m pytest -q tests/test_upi_approval.py

For integration, capture the mock's actual attempted bytes and approval record
independently. Verify that denied calls produce no debit and a replay leaves
the debit count at one. These offline checks do not exercise persistence,
concurrent requests, uncertain outcomes or a live payment system.
