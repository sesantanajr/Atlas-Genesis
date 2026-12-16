"""Select one local file for inspection. Never sends its text to the dialogue router."""
from __future__ import annotations

import argparse
from pathlib import Path


def inspect_file(path, ocr=None):
    path = Path(path).resolve(strict=True)
    if not path.is_file() or path.stat().st_size > 8 * 1024 * 1024:
        raise ValueError("Selecione um arquivo de até 8 MiB.")
    ext = path.suffix.lower()
    if ext in (".txt", ".md"):
        with path.open(encoding="utf-8-sig") as src:
            return [{"line": i, "text": line.strip()[:4000]} for i, line in zip(range(1, 501), src)]
    if ext not in (".png", ".jpg", ".jpeg", ".tiff", ".tif"):
        raise ValueError("Use TXT, Markdown, PNG, JPEG ou TIFF.")
    if ocr is None:
        ocr = _tesseract
    return list(ocr(path))


def _tesseract(path):
    from PIL import Image
    import pytesseract
    with Image.open(path) as image:
        for i in range(min(5, getattr(image, "n_frames", 1))):
            image.seek(i)
            if image.width * image.height > 12_000_000:
                raise ValueError("Limite de 12 MP por página.")
            rows = pytesseract.image_to_data(image, lang="por+eng",
                                             output_type=pytesseract.Output.DICT, timeout=20)
            for j, word in enumerate(rows["text"][:3000]):
                if word.strip():
                    yield {"page": i + 1, "region": tuple(rows[k][j] for k in ("left", "top", "width", "height")),
                           "text": word[:300], "uncertain": float(rows["conf"][j]) < 70}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("file", nargs="?")
    args = parser.parse_args()
    if not args.file:
        from tkinter import Tk, filedialog
        root = Tk()
        root.withdraw()
        args.file = filedialog.askopenfilename(title="Atlas · Selecionar arquivo local")
        root.destroy()
    if args.file:
        try:
            for row in inspect_file(args.file):
                print("?" if row.get("uncertain") else " ", row)
        except (ImportError, OSError, RuntimeError, ValueError) as exc:
            parser.error("Leitura indisponível. Imagens exigem OCR local. " + str(exc))


if __name__ == "__main__":
    main()
