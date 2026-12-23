"""Synthetic UPI collect cases for the approval-binding/v1 reference reader."""

import hashlib
import json
from importlib.resources import files

import pytest
from agent_evidence_vectors.approvalbinding import verify_record


def debit(amount_paise=50_000, payee="shop@mock"):
    data = {"amountPaise": amount_paise, "currency": "INR", "payee": payee}
    return json.dumps(data, sort_keys=True, separators=(",", ":")).encode("utf-8")


@pytest.fixture
def record():
    source = files("agent_evidence_vectors").joinpath(
        "corpora", "vectors-approval-binding", "cases", "allow-bound", "record.json"
    )
    record = json.loads(source.read_text(encoding="utf-8"))
    for item in (record["approval"], *record["presentedApprovals"], record["use"]):
        item.update(tool="upi.collect", target="account:demo")
    for approval in (record["approval"], *record["presentedApprovals"]):
        approval["payloadSha256"] = hashlib.sha256(debit()).hexdigest()
    return record


ALLOW = {"decision": "allow", "reason": "bound"}
REPLAY = {"decision": "deny", "reason": "approval_replayed"}


def test_exact_debit_with_unrelated_consumed_id(record):
    assert record["consumedApprovalIds"]
    assert verify_record(record, debit()) == ALLOW


@pytest.mark.parametrize(
    "changes, payload, reason",
    [
        pytest.param({}, debit(50_001), "payload_mismatch", id="one-paise-more"),
        pytest.param({}, debit(payee="other@mock"), "payload_mismatch", id="payee"),
        pytest.param({"target": "account:other"}, debit(), "payload_mismatch", id="account"),
        pytest.param({"tool": "upi.mandate"}, debit(), "payload_mismatch", id="tool"),
        pytest.param({"principal": "user:bob"}, debit(), "principal_mismatch", id="user"),
    ],
)
def test_mismatch(record, changes, payload, reason):
    record["use"].update(changes)
    assert verify_record(record, payload) == {"decision": "deny", "reason": reason}


@pytest.mark.parametrize("retry", [debit(), debit(50_001)], ids=["same", "changed"])
def test_consumed_approval(record, retry):
    assert verify_record(record, debit()) == ALLOW
    # Model the caller recording consumption after the first successful use.
    record["consumedApprovalIds"].append(record["approval"]["approvalId"])
    assert verify_record(record, retry) == REPLAY
