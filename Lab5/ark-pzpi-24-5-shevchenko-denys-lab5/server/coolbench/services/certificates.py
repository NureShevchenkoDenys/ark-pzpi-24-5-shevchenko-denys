"""Керування сертифікатом TLS серверної частини."""

from __future__ import annotations

import ipaddress
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

VALIDITY_DAYS = 365


def key_path_for(certificate_path: Path) -> Path:
    return certificate_path.with_suffix(".key")


def issue_self_signed(certificate_path: Path, host: str = "localhost") -> None:
    """Випускає самопідписаний сертифікат для локального розгортання."""
    private_key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, host)])
    now = datetime.now(timezone.utc)
    alternative_names = x509.SubjectAlternativeName(
        [x509.DNSName(host), x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]
    )
    certificate = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(private_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=5))
        .not_valid_after(now + timedelta(days=VALIDITY_DAYS))
        .add_extension(alternative_names, critical=False)
        .sign(private_key, hashes.SHA256())
    )
    key_path_for(certificate_path).write_bytes(
        private_key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )
    certificate_path.write_bytes(
        certificate.public_bytes(serialization.Encoding.PEM)
    )


def describe_certificate(certificate_path: Path) -> dict:
    """Повертає відомості про чинний сертифікат або про його відсутність."""
    if not certificate_path.is_file():
        return {"installed": False}
    certificate = x509.load_pem_x509_certificate(certificate_path.read_bytes())
    expires = certificate.not_valid_after_utc
    return {
        "installed": True,
        "subject": certificate.subject.rfc4514_string(),
        "issuer": certificate.issuer.rfc4514_string(),
        "valid_from": certificate.not_valid_before_utc.isoformat(),
        "valid_to": expires.isoformat(),
        "days_left": (expires - datetime.now(timezone.utc)).days,
        "sha256": certificate.fingerprint(hashes.SHA256()).hex(),
    }
