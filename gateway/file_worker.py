import io
import json
import sys
from pathlib import Path


def main():
    # Hard address-space/CPU bounds on Linux; container limits remain the outer bound.
    if sys.platform == 'linux':
        import resource
        resource.setrlimit(resource.RLIMIT_AS, (768 * 1024**2, 768 * 1024**2))
        resource.setrlimit(resource.RLIMIT_CPU, (20, 20))
    import pymupdf
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = 8_000_000
    path, output = map(Path, sys.argv[1:])

    def ocr(image):
        # PyMuPDF uses Tesseract directly; no shell and no cloud API.
        if image.width * image.height > 8_000_000:
            raise ValueError('pixels')
        buf = io.BytesIO()
        image.convert('RGB').save(buf, format='PNG')
        pix = pymupdf.Pixmap(buf.getvalue())
        with pymupdf.open('pdf', pix.pdfocr_tobytes(language='chi_tra+eng')) as doc:
            return ''.join(p.get_text() for p in doc)

    if path.suffix == '.pdf':
        with pymupdf.open(path) as doc:
            if doc.is_encrypted or not 1 <= len(doc) <= 10 or doc.is_repaired:
                raise ValueError('pdf_structure')
            parts = []
            for page in doc:
                if page.rect.width * page.rect.height * 4 > 8_000_000:
                    raise ValueError('page_dimensions')
                text = page.get_text()
                if not text.strip():
                    pix = page.get_pixmap(matrix=pymupdf.Matrix(2, 2))
                    text = ocr(Image.open(io.BytesIO(pix.tobytes('png'))))
                parts.append(text)
                if sum(map(len, parts)) > 20000:
                    raise ValueError('text_limit')
            text = '\n'.join(parts)
    else:
        with Image.open(path) as img:
            # Pillow JPEG objects have no n_frames attribute; such formats are single-frame.
            if img.format not in ('PNG', 'JPEG') or getattr(img, 'n_frames', 1) != 1 or img.width * img.height > 8_000_000:
                raise ValueError('image_structure')
            img.verify()
        with Image.open(path) as img:
            text = ocr(img)
    output.write_text(json.dumps({'text': text}), encoding='utf-8')


if __name__ == '__main__':
    main()
