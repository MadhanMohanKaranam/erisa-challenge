from pathlib import Path

def main(pdf_path: str = "req.pdf", out_path: str = "requirements_extracted.txt") -> None:
    try:
        from pypdf import PdfReader
    except Exception as e:
        raise SystemExit(f"Failed to import pypdf: {e}")

    pdf = Path(pdf_path)
    out = Path(out_path)
    if not pdf.exists():
        raise SystemExit(f"PDF not found: {pdf}")

    reader = PdfReader(str(pdf))
    parts = []
    for page in reader.pages:
        text = page.extract_text() or ""
        parts.append(text)
    combined = "\n\n".join(parts)
    out.write_text(combined, encoding="utf-8")
    print(f"Wrote {out.resolve()} | chars={len(combined)} | pages={len(reader.pages)}")


if __name__ == "__main__":
    main()

