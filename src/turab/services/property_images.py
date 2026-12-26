"""The images a property was seen with: their digests, never the images.

Ref: `docs/gate/SLICE_9_PLAN.md` §11.3; the Contract Delta
`docs/gate/drafts/CONTRACT_DELTA_SLICE9_deferred_rows.md` §1; migration
`0011`; Developer Reference Spec v0.1 §8.2.

The digest is computed here, from the bytes: two equal digests are strong
evidence that two records are one property, so nobody may state one. Equal
means the same bytes; a copy compressed again is another file.

Runs inside the caller's transaction.
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from . import audit_rows, truth

MAX_BYTES = 5 * 1024 * 1024
MAX_ENCODED = 4 * ((MAX_BYTES + 2) // 3)


class ImageError(Exception):
    def __init__(self, code: str, detail: str) -> None:
        self.code, self.detail = code, detail
        super().__init__(detail)


def _media_type(content: bytes) -> str | None:
    """By the first bytes; a name or a declared type is not asked for."""
    if content.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return "image/webp"
    return None


def record(session: Session, *, property_id: uuid.UUID, content_base64: str,
           observed_at: datetime | None, created_by_account_id: uuid.UUID) -> dict[str, Any]:
    """The record of this image for this property, written now or before."""
    try:
        content = base64.b64decode(content_base64, validate=True)
    except (binascii.Error, ValueError):
        raise ImageError("VALIDATION_FAILED", "content_base64 is not base64") from None
    if len(content) > MAX_BYTES:
        raise ImageError("VALIDATION_FAILED", f"the image is over {MAX_BYTES} bytes")
    media_type = _media_type(content)
    if media_type is None:
        raise ImageError("VALIDATION_FAILED", "the content is not a JPEG, a PNG or a WebP image")
    digest = hashlib.sha256(content).hexdigest()

    try:
        # Locked until the commit: a second caller with the same image waits
        # here and then reads the first one's record, and the property cannot
        # become an alias meanwhile.
        truth._subject(session, "PROPERTY", property_id, lock=True)
    except truth.NotFound:
        raise ImageError("OBJECT_NOT_AUTHORIZED", "not an available property") from None
    except truth.TruthError as exc:
        raise ImageError(exc.code, exc.detail) from exc

    known = {"p": property_id, "h": digest}
    if _read(session, known) is None:
        evidence = session.execute(
            text("""INSERT INTO turab.evidence_artifacts (kind, content_hash, captured_at)
                    VALUES ('IMAGE_FILE', :h, :at) RETURNING evidence_id"""),
            {"h": digest, "at": observed_at}).scalar_one()
        audit_rows.write(session, "evidence_artifacts", evidence, "INSERT", None,
                         audit_rows.row_json(session, "evidence_artifacts", evidence))
        session.execute(
            text("""INSERT INTO turab.property_images (property_id, evidence_id, content_hash,
                                                      media_type, byte_size, created_by_account_id)
                    VALUES (:p, :e, :h, :type, :size, :a)"""),
            {**known, "e": evidence, "type": media_type, "size": len(content),
             "a": created_by_account_id})
    return _read(session, known)


def _read(session: Session, known: dict) -> dict[str, Any] | None:
    row = session.execute(
        text("""SELECT property_image_id, property_id, content_hash, media_type, byte_size,
                       created_at
                  FROM turab.property_images WHERE property_id = :p AND content_hash = :h"""),
        known).mappings().first()
    if row is None:
        return None
    return {**row, "property_image_id": str(row["property_image_id"]),
            "property_id": str(row["property_id"]), "created_at": row["created_at"].isoformat()}
