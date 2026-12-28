"""OCR prototype adapter interface and heuristic label parser.

IMPORTANT: This module provides a discovery/prototype OCR adapter for human-in-the-loop
verification. Extracted values are suggestions only and MUST NOT be committed to
inventory without explicit staff confirmation.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from typing import Protocol

_BARCODE_RE = re.compile(r"\b(\d{8}|\d{12,14})\b")
_LOT_RE = re.compile(
    r"(?:LOT|PARTI|PARTİ|BATCH|L)\s*[:#-]?\s*([A-Z0-9][A-Z0-9\-_/]{1,30})",
    re.IGNORECASE,
)
_ISO_DATE_RE = re.compile(r"\b(20\d{2})[-./](0?[1-9]|1[0-2])[-./](0?[1-9]|[12]\d|3[01])\b")
_TR_DATE_RE = re.compile(r"\b(0?[1-9]|[12]\d|3[01])[./-](0?[1-9]|1[0-2])[./-](20\d{2})\b")


@dataclass(frozen=True)
class OCRCandidateResult:
    """Structured candidate output from an OCR prototype pass."""

    adapter_name: str
    is_prototype: bool
    requires_human_verification: bool
    extracted_barcode: str = ""
    extracted_lot_number: str = ""
    extracted_expiration_date: date | None = None
    confidence_score: float = 0.0
    warnings: list[str] = field(default_factory=list)


class BaseOCRAdapter(Protocol):
    """Protocol for OCR extraction adapters."""

    adapter_name: str

    def extract_candidates(self, *, raw_text: str, image_name: str = "") -> OCRCandidateResult:
        """Extract barcode, lot, and expiration date candidates from input."""
        ...


class HeuristicOCRPrototypeAdapter:
    """Rule-based prototype adapter simulating OCR text extraction for discovery.

    Does not invoke an external vision engine; parses supplied label text so the
    human-verification workflow and edge cases can be tested end-to-end.
    """

    adapter_name = "heuristic_prototype_v1"

    def extract_candidates(self, *, raw_text: str, image_name: str = "") -> OCRCandidateResult:
        text = (raw_text or "").strip()
        warnings: list[str] = [
            "OCR prototip çıktısıdır; insan doğrulaması olmadan stok/LOT kaydı oluşturulamaz."
        ]

        if not text:
            warnings.append("Metin içeriği boş; alanlar manuel girilmelidir.")
            return OCRCandidateResult(
                adapter_name=self.adapter_name,
                is_prototype=True,
                requires_human_verification=True,
                confidence_score=0.0,
                warnings=warnings,
            )

        barcode_match = _BARCODE_RE.search(text)
        extracted_barcode = barcode_match.group(1) if barcode_match else ""

        lot_match = _LOT_RE.search(text)
        extracted_lot = lot_match.group(1).strip().upper() if lot_match else ""

        extracted_date: date | None = None
        iso_match = _ISO_DATE_RE.search(text)
        tr_match = _TR_DATE_RE.search(text)
        if iso_match:
            year, month, day = map(int, iso_match.groups())
            extracted_date = _safe_date(year, month, day)
        elif tr_match:
            day, month, year = map(int, tr_match.groups())
            extracted_date = _safe_date(year, month, day)

        if iso_match and tr_match:
            warnings.append("Metinde birden fazla tarih formatı bulundu; SKT doğrulanmalıdır.")
        if not extracted_lot:
            warnings.append("LOT/Parti numarası tespit edilemedi.")
        if extracted_date is None:
            warnings.append("Geçerli SKT tespit edilemedi.")

        hits = sum(bool(x) for x in (extracted_barcode, extracted_lot, extracted_date))
        confidence = round(hits / 3.0, 2)

        return OCRCandidateResult(
            adapter_name=self.adapter_name,
            is_prototype=True,
            requires_human_verification=True,
            extracted_barcode=extracted_barcode,
            extracted_lot_number=extracted_lot,
            extracted_expiration_date=extracted_date,
            confidence_score=confidence,
            warnings=warnings,
        )


def _safe_date(year: int, month: int, day: int) -> date | None:
    try:
        return date(year, month, day)
    except ValueError:
        return None
