"""ЭЦП signing: the sign flow (fake verifier) and real CMS verification (needs asn1crypto)."""

from __future__ import annotations

import base64
from datetime import UTC, datetime, timedelta

import pytest

from backend.database import ApprovalSignature, Meeting, MeetingStatus, Organization
from backend.meetings import approvals, signing

WHO = signing.SignerInfo(
    "900101300123", None, "ИВАНОВ ИВАН", "ab12", datetime(2026, 1, 1, tzinfo=UTC), datetime(2030, 1, 1, tzinfo=UTC)
)


@pytest.fixture
def approved(db):
    org = Organization(name="KZ", slug="kz", settings={signing.FLAG: True})
    db.add(org)
    db.flush()
    meeting = Meeting(org_id=org.id, title="Board", status=MeetingStatus.COMPLETED.value)
    db.add(meeting)
    db.commit()
    draft = approvals.save_draft(db, org.id, meeting.id, "Протокол заседания")
    approvals.submit_for_review(db, draft.id, ["Dana"])
    return approvals.approve(db, draft.id, approver_name="Dana")


def _b64(data: bytes = b"cms") -> str:
    return base64.b64encode(data).decode()


def test_org_with_ecp_refuses_a_signature_less_sign(db, approved):
    with pytest.raises(approvals.ApprovalError, match="NCALayer"):
        approvals.sign(db, approved.id)
    assert approved.state == "approved"


def test_valid_signature_is_stored_and_state_becomes_signed(db, approved):
    seen = []

    def verifier(content, der, now):
        seen.append((content, der))
        return WHO

    row = approvals.sign(db, approved.id, cms_base64=_b64(), signed_by="u1", verifier=verifier)
    assert row.state == "signed" and seen == [("Протокол заседания".encode(), b"cms")]
    stored = db.get(ApprovalSignature, approved.id)
    assert (stored.signer_iin, stored.signed_by_user_id, stored.cert_serial) == ("900101300123", "u1", "ab12")


def test_bad_signature_leaves_the_minutes_approved(db, approved):
    def reject(content, der, now):
        raise signing.SignatureError("The signature does not match the approved text.")

    with pytest.raises(approvals.ApprovalError, match="does not match"):
        approvals.sign(db, approved.id, cms_base64=_b64(), verifier=reject)
    assert approved.state == "approved" and db.query(ApprovalSignature).count() == 0


def test_text_edited_after_approval_cannot_be_signed(db, approved):
    approved.text = "quietly changed"
    with pytest.raises(approvals.ApprovalError, match="changed after approval"):
        approvals.sign(db, approved.id, cms_base64=_b64(), verifier=lambda *_: WHO)


def test_garbage_base64_is_a_clean_error(db, approved):
    with pytest.raises(approvals.ApprovalError, match="base64"):
        approvals.sign(db, approved.id, cms_base64="***not base64***")


def test_org_without_the_flag_keeps_the_plain_state_change(db):
    org = Organization(name="Plain", slug="plain")
    db.add(org)
    db.flush()
    meeting = Meeting(org_id=org.id, title="m", status=MeetingStatus.COMPLETED.value)
    db.add(meeting)
    db.commit()
    draft = approvals.save_draft(db, org.id, meeting.id, "Text")
    approvals.submit_for_review(db, draft.id, ["Dana"])
    approvals.approve(db, draft.id, approver_name="Dana")
    assert approvals.sign(db, draft.id).state == "signed"


# --- real CMS verification: a self-signed RSA certificate stands in for a NUC KZ test certificate ---


def _signed(content: bytes, *, not_before=None, not_after=None, detached=True):
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.hazmat.primitives.serialization import pkcs7
    from cryptography.x509.oid import NameOID

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name(
        [
            x509.NameAttribute(NameOID.COMMON_NAME, "TEST SIGNER"),
            x509.NameAttribute(NameOID.SERIAL_NUMBER, "IIN900101300123"),
            x509.NameAttribute(NameOID.ORGANIZATIONAL_UNIT_NAME, "BIN123456789012"),
        ]
    )
    now = datetime.now(UTC)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(not_before or now - timedelta(days=1))
        .not_valid_after(not_after or now + timedelta(days=30))
        .sign(key, hashes.SHA256())
    )
    options = [pkcs7.PKCS7Options.DetachedSignature] if detached else []
    der = (
        pkcs7.PKCS7SignatureBuilder()
        .set_data(content)
        .add_signer(cert, key, hashes.SHA256())
        .sign(serialization.Encoding.DER, options)
    )
    return der


def test_real_cms_verifies_and_yields_iin_and_bin():
    pytest.importorskip("asn1crypto")
    who = signing.verify_cms(b"minutes", _signed(b"minutes"))
    assert (who.iin, who.bin, who.name) == ("900101300123", "123456789012", "TEST SIGNER")


def test_real_cms_rejects_other_text_and_expired_certificates():
    pytest.importorskip("asn1crypto")
    with pytest.raises(signing.SignatureError, match="does not match"):
        signing.verify_cms(b"other text", _signed(b"minutes"))
    expired = _signed(
        b"minutes", not_before=datetime(2020, 1, 1, tzinfo=UTC), not_after=datetime(2021, 1, 1, tzinfo=UTC)
    )
    with pytest.raises(signing.SignatureError, match="not valid now"):
        signing.verify_cms(b"minutes", expired)
    with pytest.raises(signing.SignatureError):
        signing.verify_cms(b"minutes", b"garbage")


def test_signature_endpoints_return_metadata_and_cms(db, approved):
    from fastapi.testclient import TestClient

    from backend.main import app

    approvals.sign(db, approved.id, cms_base64=_b64(b"cms-bytes"), verifier=lambda *_: WHO)
    client = TestClient(app)
    info = client.get(f"/api/approvals/{approved.id}/signature")
    assert info.status_code == 200 and info.json()["signer_iin"] == "900101300123"
    file = client.get(f"/api/approvals/{approved.id}/signature.cms")
    assert file.content == b"cms-bytes" and "attachment" in file.headers["content-disposition"]


def test_real_cms_rejects_tampered_signed_attributes():
    pytest.importorskip("asn1crypto")
    der = bytearray(_signed(b"minutes"))
    marker = der.rfind(b"minutes")  # detached: absent, so flip a byte inside the signature instead
    index = len(der) - 20 if marker < 0 else marker
    der[index] ^= 0x01
    with pytest.raises(signing.SignatureError):
        signing.verify_cms(b"minutes", bytes(der))


def test_retention_purge_removes_signed_approvals(db):
    from backend.database import Approval
    from backend.meetings import retention

    org = Organization(name="KZ2", slug="kz2", retention_days=30)
    db.add(org)
    db.flush()
    old = Meeting(org_id=org.id, title="old", status="completed", created_at=datetime.now(UTC) - timedelta(days=90))
    keep = Meeting(org_id=org.id, title="new", status="completed")
    db.add_all([old, keep])
    db.commit()
    ids = {}
    for key, meeting, artifact in (
        ("minutes", old, old.id),
        ("followup", old, f"{old.id}:followup:x"),
        ("other", keep, keep.id),
    ):
        row = approvals.save_draft(db, org.id, artifact, "Text")
        ids[key] = row.id
        db.add(
            ApprovalSignature(
                approval_id=row.id, org_id=org.id, cms="Y21z", content_sha256="0", cert_serial="ab",
                cert_not_after=datetime(2030, 1, 1, tzinfo=UTC),
            )
        )
    db.commit()

    retention.purge_expired(db, commit=True)

    assert db.query(Approval).filter(Approval.id.in_([ids["minutes"], ids["followup"]])).count() == 0
    assert db.query(ApprovalSignature).filter_by(approval_id=ids["minutes"]).count() == 0
    assert db.query(ApprovalSignature).filter_by(approval_id=ids["followup"]).count() == 0
    assert db.get(Approval, ids["other"]) and db.get(ApprovalSignature, ids["other"])
