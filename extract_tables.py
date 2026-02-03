#!/usr/bin/env python3
import argparse
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Optional

import pandas as pd
import pdfplumber


RD_PATTERN = re.compile(r"\bRD\s*\d+\s*\+\s*\d+\b", re.IGNORECASE)
NUMBER_PATTERN = re.compile(r"(?<!\d)(\d{1,3}(?:,\d{3})*(?:\.\d+)?|\d+\.\d+)(?!\d)")


@dataclass
class ExtractionResult:
    pdf_path: str
    rd: Optional[str]
    excavation_area: Optional[float]
    clearing_grubbing_area: Optional[float]


def _clean_number(value: str) -> Optional[float]:
    if not value:
        return None
    try:
        return float(value.replace(",", ""))
    except ValueError:
        return None


def _find_rd(text: str) -> Optional[str]:
    match = RD_PATTERN.search(text)
    if not match:
        return None
    return re.sub(r"\s+", "", match.group(0).replace("RD", "RD "))


def _line_contains_keywords(line: str, keywords: Iterable[str]) -> bool:
    lower = line.lower()
    return all(keyword in lower for keyword in keywords)


def _extract_area_from_line(line: str) -> Optional[float]:
    numbers = NUMBER_PATTERN.findall(line.replace("Sq.m", "").replace("Sq.m.", ""))
    if not numbers:
        return None
    return _clean_number(numbers[-1])


def _extract_from_tables(tables: List[List[List[Optional[str]]]]) -> dict:
    data = {"excavation": None, "clearing": None}
    for table in tables:
        for row in table:
            if not row:
                continue
            row_text = " ".join([cell or "" for cell in row])
            if data["excavation"] is None and _line_contains_keywords(row_text, ["excavation"]):
                data["excavation"] = _extract_area_from_line(row_text)
            if data["clearing"] is None and _line_contains_keywords(
                row_text, ["clearing", "grubbing"]
            ):
                data["clearing"] = _extract_area_from_line(row_text)
    return data


def extract_from_pdf(pdf_path: Path) -> ExtractionResult:
    text_parts: List[str] = []
    excavation_area = None
    clearing_area = None

    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            text_parts.append(text)

            if excavation_area is None or clearing_area is None:
                tables = page.extract_tables() or []
                table_data = _extract_from_tables(tables)
                excavation_area = excavation_area or table_data["excavation"]
                clearing_area = clearing_area or table_data["clearing"]

    full_text = "\n".join(text_parts)
    rd = _find_rd(full_text)

    if excavation_area is None or clearing_area is None:
        for line in full_text.splitlines():
            if excavation_area is None and _line_contains_keywords(line, ["excavation"]):
                excavation_area = _extract_area_from_line(line)
            if clearing_area is None and _line_contains_keywords(line, ["clearing", "grubbing"]):
                clearing_area = _extract_area_from_line(line)

    return ExtractionResult(
        pdf_path=str(pdf_path),
        rd=rd,
        excavation_area=excavation_area,
        clearing_grubbing_area=clearing_area,
    )


def build_dataframe(results: List[ExtractionResult]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "PDF Path": result.pdf_path,
                "RD": result.rd,
                "Excavation Area": result.excavation_area,
                "Clearing & Grubbing Area": result.clearing_grubbing_area,
            }
            for result in results
        ]
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Extract RD, Excavation, and Clearing & Grubbing areas from PDF drawings."
    )
    parser.add_argument("pdfs", nargs="+", type=Path, help="PDF file paths to process.")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path("extracted_areas.xlsx"),
        help="Output Excel file path.",
    )
    args = parser.parse_args()

    results = [extract_from_pdf(pdf_path) for pdf_path in args.pdfs]
    dataframe = build_dataframe(results)
    dataframe.to_excel(args.output, index=False)
    print(f"Wrote {len(results)} rows to {args.output}")


if __name__ == "__main__":
    main()
