# ruff: noqa: RUF002
"""ЭЦП (Kazakh e-signature) support: verify a CAdES/CMS signature made through NCALayer.

The browser signs the approved text and posts the CMS (DER, base64). This module checks that the signature
matches that exact text, that the signer's certificate is valid now, and pulls out
the signer's IIN/BIN. shortcut: certificate chain to the НУЦ РК root and OCSP/CRL are not checked yet; add them
before relying on this for legal evidence (needs the НУЦ trust anchors and network access).
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime

from cryptography import x509
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.x509.oid import NameOID

FLAG = "ecp_signing"  # Organization.settings key; KZ organisations only
_HASHES = {"sha256": hashes.SHA256, "sha384": hashes.SHA384, "sha512": hashes.SHA512}
_ID = re.compile(r"(IIN|BIN)(\d{12})")


class SignatureError(ValueError):
    """The signature is missing, malformed, or does not match the approved text."""


@dataclass(frozen=True)
class SignerInfo:
    iin: str | None
    bin: str | None
    name: str
    cert_serial: str
    not_before: datetime
    not_after: datetime


Verifier = Callable[[bytes, bytes, datetime], SignerInfo]


def required(org_settings: dict | None) -> bool:
    return bool((org_settings or {}).get(FLAG))


def decode_cms(cms_base64: str) -> bytes:
    try:
        return base64.b64decode("".join(cms_base64.split()), validate=True)
    except (binascii.Error, ValueError) as exc:
        raise SignatureError("The signature is not valid base64.") from exc


def verify_cms(content: bytes, cms_der: bytes, now: datetime | None = None) -> SignerInfo:
    """Check one signer's CMS over ``content`` (attached or detached) and return who signed."""
    try:
        from asn1crypto import cms
    except ImportError as exc:  # declared in requirements.txt; absent only in a broken install
        raise SignatureError("Signature verification is not installed on this server.") from exc
    now = now or datetime.now(UTC)
    try:
        info = cms.ContentInfo.load(cms_der)
        if info["content_type"].native != "signed_data":
            raise SignatureError("The file is not a CMS signature.")
        data = info["content"]
        signers = data["signer_infos"]
        if len(signers) != 1:
            raise SignatureError("Exactly one signer is expected.")
        signer = signers[0]
        embedded = data["encap_content_info"]["content"].native
        if embedded is not None and embedded != content:
            raise SignatureError("The signature covers different text than the approved minutes.")
        hash_name = signer["digest_algorithm"]["algorithm"].native
        if hash_name not in _HASHES:
            raise SignatureError(f"Unsupported digest algorithm {hash_name}.")
        attrs = signer["signed_attrs"]
        if not attrs:
            raise SignatureError("The signature has no signed attributes.")
        content_type = next((a["values"][0].native for a in attrs if a["type"].native == "content_type"), None)
        if content_type != "data" or data["encap_content_info"]["content_type"].native != "data":
            raise SignatureError("The signature is not over plain data.")
        digest = next((a["values"][0].native for a in attrs if a["type"].native == "message_digest"), None)
        if digest != hashlib.new(hash_name, content).digest():
            raise SignatureError("The signature does not match the approved text.")
        cert = _signer_certificate(data, signer)
        public_key = x509.load_der_x509_certificate(cert.dump()).public_key()
        if not isinstance(public_key, rsa.RSAPublicKey):
            raise SignatureError("Only RSA ЭЦП certificates are supported.")
        signed = b"\x31" + attrs.dump()[1:]  # the attributes are signed as an explicit SET, not the [0] tag
        algo = signer["signature_algorithm"].signature_algo
        if algo != "rsassa_pkcs1v15":
            raise SignatureError(f"Unsupported signature algorithm {algo}.")
        public_key.verify(signer["signature"].native, signed, padding.PKCS1v15(), _HASHES[hash_name]())
        return _signer_info(x509.load_der_x509_certificate(cert.dump()), now)
    except SignatureError:
        raise
    except InvalidSignature as exc:
        raise SignatureError("The signature is cryptographically invalid.") from exc
    except (ValueError, TypeError, KeyError, IndexError, AttributeError) as exc:
        raise SignatureError("The signature file could not be read.") from exc


def _signer_certificate(data, signer):
    sid = signer["sid"]
    if sid.name != "issuer_and_serial_number":
        raise SignatureError("Unsupported signer identifier.")
    sid = sid.chosen
    for choice in data["certificates"]:
        cert = choice.chosen
        if (
            choice.name == "certificate"
            and cert.serial_number == sid["serial_number"].native
            and cert.issuer == sid["issuer"]
        ):
            return cert
    raise SignatureError("The signer's certificate is not in the signature.")


def _signer_info(cert: x509.Certificate, now: datetime) -> SignerInfo:
    if not cert.not_valid_before_utc <= now <= cert.not_valid_after_utc:
        raise SignatureError("The signer's certificate is not valid now.")
    values = [a.value for a in cert.subject if a.oid in (NameOID.SERIAL_NUMBER, NameOID.ORGANIZATIONAL_UNIT_NAME)]
    ids = dict(match.groups() for value in values if (match := _ID.search(str(value))))
    common = cert.subject.get_attributes_for_oid(NameOID.COMMON_NAME)
    return SignerInfo(
        iin=ids.get("IIN"),
        bin=ids.get("BIN"),
        name=str(common[0].value) if common else "",
        cert_serial=format(cert.serial_number, "x"),
        not_before=cert.not_valid_before_utc,
        not_after=cert.not_valid_after_utc,
    )
