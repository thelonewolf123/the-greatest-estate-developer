#!/usr/bin/env python3
"""Download the first 56 public chapters to a private, resumable local library."""
import hashlib
import json
import re
import subprocess
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin

ROOT = "https://webnoveltranslations.com/novel/the-greatest-estate-developer/"
START = ROOT + "part-1/chapter-1-becoming-the-scoundrel-of-a-novel/"
OUT = Path(__file__).resolve().parents[1] / "source-library" / "the-greatest-estate-developer"
COUNT = 56


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title = ""
        self.next_url = ""
        self.paragraphs = []
        self.mode = ""
        self.depth = 0
        self.buf = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "title":
            self.mode = "title"
        if "nav-next" in a.get("class", "").split():
            self.mode = "next"
        if tag == "a" and self.mode == "next":
            self.next_url = a.get("href", "")
            self.mode = ""
        if tag == "div":
            if self.depth:
                self.depth += 1
            elif a.get("id") == "novel-chapter-container":
                self.depth = 1
        if self.depth and tag in ("div", "p", "br", "hr"):
            self.flush()

    def flush(self):
        text = " ".join("".join(self.buf).split())
        if text:
            self.paragraphs.append(text)
        self.buf = []

    def handle_data(self, data):
        if self.mode == "title":
            self.title += data
        elif self.depth:
            self.buf.append(data)

    def handle_endtag(self, tag):
        if self.depth and tag in ("p", "div"):
            self.flush()
        if tag == "div" and self.depth:
            self.depth -= 1
        if tag == "title":
            self.mode = ""


def digest(data):
    return hashlib.sha256(data).hexdigest()


def write(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(data)
    tmp.replace(path)


def fetch(number, url):
    if not url.startswith(ROOT) or not re.search(r"/chapter-?0*%d(?![0-9])" % number, url, re.I):
        raise ValueError(f"Unexpected navigation for chapter {number}: {url}")
    result = subprocess.run(["curl", "-fsS", "--compressed", "--max-time", "40",
                             "--retry", "2", "--retry-delay", "5", url], check=True, stdout=subprocess.PIPE)
    page = Page()
    page.feed(result.stdout.decode("utf-8"))
    page.close()
    title = re.split(r"\s+[–—-]\s+Web Novel Translations", page.title)[0]
    title = re.sub(r"^The Greatest Estate Developer\s*[–—-]\s*", "", title).strip()
    body = "\n\n".join(page.paragraphs)
    words = len(body.split())
    if not re.search(r"\bChapter\s*0*%d(?![0-9])" % number, title, re.I) or words < 500:
        raise ValueError(f"Check chapter {number}: {title!r}, {words} words")
    text = (title + "\n" + url + "\n\n" + body + "\n").encode()
    return text, dict(number=number, title=title, url=url, next=urljoin(url,page.next_url),
                      words=words, sha256=digest(text), body_sha256=digest(body.encode()))


def ebook(records):
    """Build EPUB 3 from the verified local copies, including an offline chapter index."""
    from datetime import datetime, timezone
    from html import escape
    from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED

    title = f"The Greatest Estate Developer — Chapters 1–{len(records)}"
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    path = OUT / "chapters-01-56.epub"
    tmp = path.with_suffix(".tmp")
    items, spine, links = [], [], []

    def page(label, content):
        return ('<html xmlns="http://www.w3.org/1999/xhtml" xml:lang="en">'
                f'<head><title>{label}</title><style>body{{line-height:1.5}}'
                'h1{font-size:1.45em}p{margin:.65em 0}li{padding:.25em}</style></head>'
                f'<body><h1>{label}</h1>{content}</body></html>')

    with ZipFile(tmp, "w", compression=ZIP_DEFLATED) as book:
        book.writestr("mimetype", "application/epub+zip", compress_type=ZIP_STORED)
        book.writestr("META-INF/container.xml", """<container version="1.0"
            xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles>
            <rootfile full-path="book.opf" media-type="application/oebps-package+xml"/>
            </rootfiles></container>""")
        for row in records:
            name = f'{row["number"]:03}'
            label = escape(row["title"])
            body = (OUT / f"{name}.txt").read_text(encoding="utf-8").split("\n\n", 1)[1]
            paragraphs = "".join(f"<p>{escape(p.strip())}</p>" for p in body.split("\n\n") if p.strip())
            source = f'<p><a href="{escape(row["url"])}">Web Novel Translations</a></p>'
            book.writestr(name + ".xhtml", page(label, paragraphs + source))
            links.append(f'<li><a href="{name}.xhtml">{label}</a></li>')
            items.append(f'<item id="c{name}" href="{name}.xhtml" media-type="application/xhtml+xml"/>')
            spine.append(f'<itemref idref="c{name}"/>')
        nav = '<nav xmlns:epub="http://www.idpf.org/2007/ops" epub:type="toc"><ol>'
        book.writestr("contents.xhtml", page(title, nav + "".join(links) + "</ol></nav>"))
        book.writestr("book.opf", f"""<package xmlns="http://www.idpf.org/2007/opf"
            version="3.0" unique-identifier="id"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
            <dc:identifier id="id">{ROOT}#1-{len(records)}</dc:identifier><dc:title>{title}</dc:title>
            <dc:language>en</dc:language><meta property="dcterms:modified">{stamp}</meta>
            </metadata><manifest><item id="toc" properties="nav" href="contents.xhtml"
            media-type="application/xhtml+xml"/>{"".join(items)}</manifest>
            <spine><itemref idref="toc"/>{"".join(spine)}</spine></package>""")
    tmp.replace(path)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    index = OUT / "manifest.json"
    saved = json.loads(index.read_text()) if index.exists() else []
    url = START
    records = []
    seen = set()
    for n in range(1, COUNT+1):
        path = OUT / f"{n:03}.txt"
        record = saved[n-1] if n <= len(saved) else {}
        if record.get("url") != url or not path.exists() or digest(path.read_bytes()) != record.get("sha256"):
            time.sleep(1)
            data, record = fetch(n, url)
            if record["body_sha256"] in seen:
                raise ValueError(f"Duplicate chapter at {url}")
            write(path, data)
            print(n, record["words"], "words", flush=True)
        seen.add(record["body_sha256"])
        records.append(record)
        write(index, json.dumps(records+saved[n:], ensure_ascii=False, indent=2).encode())
        url = record["next"]
    if len(seen) != COUNT:
        raise ValueError("Duplicate content in library")
    write(OUT / "chapters-01-56.txt", b"\n\n".join((OUT / f"{n:03}.txt").read_bytes() for n in range(1,COUNT+1)))
    ebook(records)
    print(f"Verified {COUNT} chapters in {OUT}")


if __name__ == "__main__":
    main()
