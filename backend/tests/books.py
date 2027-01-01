"""Small books built on the fly, so no copyrighted file is needed to test."""

import io
import zipfile

PNG = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00"
    b"\x1f\x15\xc4\x89\x00\x00\x00\rIDATx\x9cc\xf8\xff\xff?\x00\x05\xfe\x02\xfe\xa75\x81\x84"
    b"\x00\x00\x00\x00IEND\xaeB`\x82"
)

TEXT = """Title: The Last Ferry
Author: A. Writer
Language: English

Chapter 1

She left the letter on the table. The last ferry was gone.

* * *

Nobody had signed the harbor log.

Chapter 2

The watchman kept a 📚 notebook under the lamp.
"""


def epub(extra: dict[str, str | bytes] | None = None) -> bytes:
    files: dict[str, str | bytes] = {
        "META-INF/container.xml": """<container
            xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
            <rootfiles><rootfile full-path="OPS/book.opf"/></rootfiles></container>""",
        "OPS/book.opf": """<package xmlns="http://www.idpf.org/2007/opf"
              xmlns:dc="http://purl.org/dc/elements/1.1/">
            <metadata><dc:title>Le Dernier Bac</dc:title><dc:creator>Une Autrice</dc:creator>
              <dc:language>fr-FR</dc:language></metadata>
            <manifest>
              <item id="nav" href="nav.xhtml" properties="nav"/>
              <item id="one" href="text/one.xhtml"/>
              <item id="cover" href="images/cover.png" properties="cover-image"/>
            </manifest>
            <spine><itemref idref="one"/></spine></package>""",
        "OPS/nav.xhtml": """<html xmlns="http://www.w3.org/1999/xhtml"
              xmlns:epub="http://www.idpf.org/2007/ops"><body><nav epub:type="toc"><ol>
              <li><a href="text/one.xhtml">Le soir</a></li>
              <li><a href="text/one.xhtml#second">La nuit</a></li></ol></nav></body></html>""",
        "OPS/text/one.xhtml": """<html><head><title>x</title><style>p{}</style></head><body>
              <h1>Le soir</h1><p>Elle a <em>laissé</em> la lettre.</p>
              <script>alert(1)</script><p><img src="../images/cover.png" alt="Le quai"/></p>
              <img src="../images/missing.png"/>
              <h1 id="second">La nuit</h1><blockquote><p>Le bac est parti.</p></blockquote>
              </body></html>""",
        "OPS/images/cover.png": PNG,
        **(extra or {}),
    }
    content = io.BytesIO()
    with zipfile.ZipFile(content, "w") as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    return content.getvalue()


def pdf(pages: list[list[str]]) -> bytes:
    """A minimal PDF with one Helvetica text layer per page."""
    objects = ["<< /Type /Catalog /Pages 2 0 R >>", ""]
    objects.append("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    kids = []
    for lines in pages:
        drawn = " ".join(f"({line}) Tj T*" for line in lines)
        stream = f"BT /F1 12 Tf 14 TL 50 700 Td {drawn} ET"
        objects.append(f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream")
        objects.append(
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Contents {len(objects)} 0 R /Resources << /Font << /F1 3 0 R >> >> >>"
        )
        kids.append(f"{len(objects)} 0 R")
    objects[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(kids)} >>"
    body = "%PDF-1.4\n"
    offsets = []
    for number, content in enumerate(objects, start=1):
        offsets.append(len(body))
        body += f"{number} 0 obj\n{content}\nendobj\n"
    table = "".join(f"{offset:010} 00000 n \n" for offset in offsets)
    size = len(objects) + 1
    return (
        f"{body}xref\n0 {size}\n0000000000 65535 f \n{table}"
        f"trailer << /Size {size} /Root 1 0 R >>\nstartxref\n{len(body)}\n%%EOF"
    ).encode("latin-1")
