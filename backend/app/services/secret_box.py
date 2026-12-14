from __future__ import annotations

import base64
import hashlib
import hmac
import secrets

_PREFIX = "enc:v1:"
_NONCE_LEN = 16
_TAG_LEN = 32


def _derive_subkeys(master_key: bytes) -> tuple[bytes, bytes]:
    enc_key = hmac.new(master_key, b"forge-byok-v1-enc", hashlib.sha256).digest()
    mac_key = hmac.new(master_key, b"forge-byok-v1-mac", hashlib.sha256).digest()
    return enc_key, mac_key


def _keystream(enc_key: bytes, nonce: bytes, length: int) -> bytes:
    # shortcut: stdlib SHA-256 CTR + HMAC-SHA256 Encrypt-then-MAC avoids adding cryptography C-ext; upgrade to AES-GCM if cryptography is added in multi-node prod
    out = bytearray()
    counter = 0
    while len(out) < length:
        block = hashlib.sha256(enc_key + nonce + counter.to_bytes(4, "big")).digest()
        out.extend(block)
        counter += 1
    return bytes(out[:length])


def encrypt_secret(master_key: bytes, plaintext: str) -> str:
    clean = (plaintext or "").strip()
    if not clean:
        return ""
    if clean.startswith(_PREFIX):
        return clean

    enc_key, mac_key = _derive_subkeys(master_key)
    nonce = secrets.token_bytes(_NONCE_LEN)
    raw = clean.encode("utf-8")
    stream = _keystream(enc_key, nonce, len(raw))
    ciphertext = bytes(a ^ b for a, b in zip(raw, stream))
    tag = hmac.new(mac_key, b"v1|" + nonce + ciphertext, hashlib.sha256).digest()
    blob = base64.urlsafe_b64encode(nonce + tag + ciphertext).decode("ascii")
    return f"{_PREFIX}{blob}"


def decrypt_secret(master_key: bytes, stored: str) -> str:
    raw_stored = (stored or "").strip()
    if not raw_stored:
        return ""
    if not raw_stored.startswith(_PREFIX):
        # Legacy plaintext value stored prior to Phase 2 encryption
        return raw_stored

    blob = base64.urlsafe_b64decode(raw_stored[len(_PREFIX) :].encode("ascii"))
    if len(blob) < _NONCE_LEN + _TAG_LEN:
        raise ValueError("Corrupted encrypted secret blob")

    nonce = blob[:_NONCE_LEN]
    tag = blob[_NONCE_LEN : _NONCE_LEN + _TAG_LEN]
    ciphertext = blob[_NONCE_LEN + _TAG_LEN :]
    enc_key, mac_key = _derive_subkeys(master_key)
    expected_tag = hmac.new(mac_key, b"v1|" + nonce + ciphertext, hashlib.sha256).digest()
    if not hmac.compare_digest(tag, expected_tag):
        raise ValueError("Encrypted secret authentication failed")

    stream = _keystream(enc_key, nonce, len(ciphertext))
    return bytes(a ^ b for a, b in zip(ciphertext, stream)).decode("utf-8")
