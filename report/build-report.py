#!/usr/bin/env python3
"""Render FINAL_REPORT.md as a print-ready HTML page and A4 PDF."""

from __future__ import annotations

import html
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import markdown
from pypdf import PdfReader


REPORT_DIR = Path(__file__).resolve().parent
SOURCE = REPORT_DIR / "FINAL_REPORT.md"
HTML_OUTPUT = REPORT_DIR / "FINAL_REPORT.html"
PDF_OUTPUT = REPORT_DIR / "FINAL_REPORT.pdf"
TITLE = "Digital Signature Algorithms and Their Resistance to Attacks in Banking"


def protect_math(source: str) -> tuple[str, list[str], list[str]]:
    blocks: list[str] = []
    inline: list[str] = []
    code_blocks: list[str] = []
    inline_code: list[str] = []

    text = re.sub(r"```[\s\S]*?```", lambda m: _stash(code_blocks, m.group(), "CODEBLOCK"), source)
    text = re.sub(r"`[^`\n]+`", lambda m: _stash(inline_code, m.group(), "INLINECODE"), text)
    text = re.sub(r"\$\$([\s\S]*?)\$\$", lambda m: _stash(blocks, m.group(1).strip(), "MATHBLOCK"), text)
    text = re.sub(
        r"(?<!\\)\$((?:\\\$|[^\n$])+?)(?<!\\)\$",
        lambda m: _stash(inline, m.group(1).strip(), "MATHINLINE"),
        text,
    )

    for index, value in enumerate(inline_code):
        text = text.replace(f"INLINECODE{index}END", value)
    for index, value in enumerate(code_blocks):
        text = text.replace(f"CODEBLOCK{index}END", value)
    return text, blocks, inline


def _stash(values: list[str], value: str, prefix: str = "CODEBLOCK") -> str:
    index = len(values)
    values.append(value)
    return f"{prefix}{index}END"


def restore_math(rendered: str, blocks: list[str], inline: list[str]) -> str:
    for index, expression in enumerate(blocks):
        marker = f"MATHBLOCK{index}END"
        formula = f'<div class="math-display">\\[{html.escape(expression)}\\]</div>'
        rendered = rendered.replace(f"<p>{marker}</p>", formula).replace(marker, formula)
    for index, expression in enumerate(inline):
        rendered = rendered.replace(
            f"MATHINLINE{index}END",
            f'<span class="math-inline">\\({html.escape(expression)}\\)</span>',
        )
    return rendered


def render_body(page_numbers: dict[str, int] | None = None) -> str:
    source = SOURCE.read_text(encoding="utf-8")
    protected, blocks, inline = protect_math(source)
    parser = markdown.Markdown(extensions=["tables", "fenced_code", "toc", "sane_lists"])
    rendered = restore_math(parser.convert(protected), blocks, inline)

    toc_start = rendered.index('<h2 id="table-of-contents">')
    chapter_start = rendered.index('<h1 id="1-introduction">', toc_start)
    cover = rendered[:toc_start]
    toc = rendered[toc_start:chapter_start]
    chapters = rendered[chapter_start:]

    def add_page_slots(match: re.Match[str]) -> str:
        link, target = match.group(1), match.group(2)
        page = (page_numbers or {}).get(target)
        page_attr = f' data-page="{page}"' if page is not None else ""
        return f'{link}<span class="toc-leader" aria-hidden="true"></span><span class="toc-page-number" data-target="{target}"{page_attr}></span>'

    toc = re.sub(r'(<a href="#([^"]+)">.*?</a>)', add_page_slots, toc, flags=re.DOTALL)
    return (
        f'<section class="cover-page">{cover}</section>'
        f'<section class="toc-page">{toc}</section>'
        f'<section class="report-body">{chapters}</section>'
    )


STYLES = r"""
    :root { color-scheme: light; }
    * { box-sizing: border-box; }
    html { scroll-behavior: smooth; }
    body {
      margin: 0;
      background: #eef1f5;
      color: #1c2430;
      font-family: Georgia, "Times New Roman", "Noto Serif", serif;
      font-size: 16px;
      line-height: 1.55;
    }
    main {
      width: min(1120px, calc(100% - 32px));
      margin: 32px auto;
      padding: 64px 72px;
      background: #fff;
      border: 1px solid #dfe3e8;
      border-radius: 10px;
      box-shadow: 0 12px 36px rgba(20, 30, 45, 0.09);
    }
    h1, h2, h3, h4 { color: #13243a; line-height: 1.25; scroll-margin-top: 18px; }
    h1 { margin-top: 2.2em; padding-bottom: .25em; border-bottom: 2px solid #244f7a; font-size: 1.9rem; }
    h2 { margin-top: 1.8em; font-size: 1.5rem; }
    h3 { margin-top: 1.4em; font-size: 1.2rem; }
    h4 { margin-top: 1.2em; font-size: 1.05rem; }
    p { text-align: justify; }
    a { color: #155a96; text-decoration-thickness: 1px; text-underline-offset: 2px; }
    blockquote { margin: 1em 0; padding: .6em 1em; border-left: 4px solid #4678a7; background: #f4f8fc; }
    table { width: 100%; margin: 1em 0 1.5em; border-collapse: collapse; font-family: Arial, "Noto Sans", sans-serif; font-size: .84rem; }
    th, td { padding: .48em .58em; border: 1px solid #aeb8c3; vertical-align: top; }
    th { background: #e9f0f7; color: #102a43; text-align: left; }
    tr:nth-child(even) td { background: #f8fafc; }
    code { padding: .12em .28em; border-radius: 4px; background: #eef2f6; font-family: Consolas, "Courier New", monospace; font-size: .9em; }
    pre { overflow-x: auto; padding: 1em; border: 1px solid #d5dce4; border-radius: 6px; background: #f7f9fb; }
    pre code { padding: 0; background: transparent; }
    img { display: block; max-width: 100%; height: auto; margin: 1.2em auto .45em; }
    .math-display { margin: 1em 0; overflow-x: auto; text-align: center; }
    .math-inline { white-space: nowrap; }
    .report-body p:has(> img[src*="workflow-summary.svg"]) { break-before: page; page-break-before: always; break-inside: avoid; page-break-inside: avoid; text-align: center; }
    .report-body img[src*="workflow-summary.svg"] { max-width: 100%; max-height: 165mm; object-fit: contain; }
    .report-body p:has(> img[src*="workflow-summary.svg"]) + p { margin-top: .4em; text-align: center; font-size: .9em; font-style: italic; break-inside: avoid; page-break-inside: avoid; }
    hr { margin: 2em 0; border: 0; border-top: 1px solid #cbd3dc; }
    .cover-page { min-height: 960px; text-align: center; }
    .cover-page > blockquote:first-child,
    .cover-page > blockquote:nth-of-type(2),
    .cover-page > blockquote:last-child { border: 0; background: transparent; text-align: center; }
    .cover-page > blockquote:first-child { margin: 0; padding: 0; font: 700 .92rem/1.55 Arial, sans-serif; letter-spacing: .055em; }
    .cover-page blockquote p { margin: 0; text-align: center; }
    .cover-page > h1 { margin: 32mm 0 1em; padding: 0; border: 0; text-align: center; font-size: 2.05rem; }
    .cover-page > blockquote:nth-of-type(2) { margin: 0; padding: 0; font-size: 1.1rem; }
    .cover-page > h2 { margin: 2em 0 .7em; text-align: center; font-size: 1.12rem; }
    .cover-page > table { width: min(660px, 100%); margin: .6em auto 1.5em; text-align: left; }
    .cover-page > blockquote:last-child { margin-top: 2em; padding: 0; font-style: italic; }
    .toc-page { min-height: 960px; }
    .toc-page > h2 { margin: 0 0 1.5em; text-align: center; }
    .toc-page ol { padding-left: 1.5em; }
    .toc-page li { padding: .18em 0; }
    .toc-page li > a { color: #1c2430; text-decoration: none; }
    .toc-page li > ul { margin-top: .2em; }
    .toc-leader { display: inline-block; min-width: 1em; flex: 1 1 auto; margin: 0 .5em .2em; border-bottom: 1px dotted #75808c; }
    .toc-page li { display: flex; flex-wrap: wrap; align-items: baseline; }
    .toc-page li > ul { flex-basis: 100%; }
    .toc-page-number { min-width: 1.5em; text-align: right; }
    .toc-page-number::after { content: attr(data-page); }
    .toc-page > ul { padding-left: 0; list-style: none; }
    .toc-page ul ul { list-style: none; }
    @media (max-width: 760px) {
      body { font-size: 15px; }
      main { width: 100%; margin: 0; padding: 24px 18px; border: 0; border-radius: 0; }
      table { display: block; overflow-x: auto; white-space: nowrap; }
      .cover-page { min-height: auto; }
    }
    @media print {
      @page {
        size: A4;
        margin: 17mm 16mm 19mm;
        @bottom-center { content: counter(page); font: 9pt Arial, sans-serif; color: #475569; }
      }
      @page :first { @bottom-center { content: none; } }
      body { background: #fff; font-size: 10.2pt; line-height: 1.42; }
      main { width: auto; margin: 0; padding: 0; border: 0; box-shadow: none; }
      .cover-page { min-height: 0; height: 257mm; break-after: page; page-break-after: always; }
      .cover-page > h1 { margin-top: 31mm; font-size: 24pt; }
      .cover-page > table { font-size: 9pt; }
      .toc-page { min-height: 0; height: 257mm; break-after: page; page-break-after: always; }
      .report-body > h1 { break-before: page; page-break-before: always; margin-top: 0; }
      .report-body > h1:first-child { break-before: page; }
      h1, h2, h3, h4 { break-after: avoid; page-break-after: avoid; }
      table, figure, img, pre, blockquote { break-inside: avoid; page-break-inside: avoid; }
      thead { display: table-header-group; }
      tr { break-inside: avoid; page-break-inside: avoid; }
      a { color: inherit; text-decoration: none; }
      .toc-page li { padding: .12em 0; }
      .toc-page ol { margin-top: 0; }
      .toc-page ul { margin-top: 0; }
      .toc-page li > ul { margin-bottom: .2em; }
    }
"""


def write_html(page_numbers: dict[str, int] | None = None) -> str:
    body = render_body(page_numbers)
    document = f'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(TITLE)}</title>
  <script>
    window.MathJax = {{
      tex: {{ inlineMath: [['\\\\(', '\\\\)']], displayMath: [['\\\\[', '\\\\]']], tags: 'ams' }},
      options: {{ skipHtmlTags: ['script', 'noscript', 'style', 'textarea', 'annotation', 'annotation-xml'] }}
    }};
  </script>
  <script defer src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-chtml.js"></script>
  <style>{STYLES}</style>
</head>
<body><main>{body}</main></body>
</html>
'''
    document = re.sub(r"[ \t]+$", "", document, flags=re.MULTILINE)
    HTML_OUTPUT.write_text(document, encoding="utf-8")
    return document


def print_pdf(destination: Path, user_data_dir: Path) -> None:
    chromium = subprocess.run(
        ["which", "chromium"], check=True, capture_output=True, text=True
    ).stdout.strip()
    uri = HTML_OUTPUT.as_uri()
    command = [
        chromium,
        "--headless",
        "--no-sandbox",
        "--disable-gpu",
        "--disable-dev-shm-usage",
        "--allow-file-access-from-files",
        "--run-all-compositor-stages-before-draw",
        "--virtual-time-budget=30000",
        "--no-pdf-header-footer",
        f"--user-data-dir={user_data_dir}",
        f"--print-to-pdf={destination}",
        uri,
    ]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "Chromium failed to print the report")
    if not destination.exists() or destination.stat().st_size == 0:
        raise RuntimeError("Chromium did not create the PDF")


def normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.casefold())


def page_numbers_from_pdf(path: Path, document: str) -> dict[str, int]:
    heading_matches = re.findall(r'<h[1-6] id="([^"]+)">(.*?)</h[1-6]>', document)
    heading_text = {
        target: html.unescape(re.sub(r"<[^>]+>", "", markup))
        for target, markup in heading_matches
    }
    targets = re.findall(r'<span class="toc-page-number" data-target="([^"]+)"', document)
    page_texts = [page.extract_text() or "" for page in PdfReader(path).pages]
    pages = [normalize(page) for page in page_texts]
    result: dict[str, int] = {}
    for target in targets:
        needle = normalize(heading_text.get(target, ""))
        if not needle:
            continue
        matches = [index + 1 for index, page in enumerate(pages) if needle in page]
        if matches:
            result[target] = matches[-1]
        else:
            print(f"Page lookup miss: {target} — {heading_text.get(target, '')}")
            words = [word for word in re.findall(r"[A-Za-z0-9]{4,}", heading_text.get(target, ""))]
            for index, page_text in enumerate(page_texts, start=1):
                if any(word.casefold() in page_text.casefold() for word in words):
                    print(f"  page {index}: {page_text[:220].replace(chr(10), ' ')}")
    return result


def main() -> None:
    html_only = "--html-only" in sys.argv
    if html_only:
        document = write_html()
        print(f"Wrote {HTML_OUTPUT.relative_to(REPORT_DIR.parent)} ({len(document)} bytes)")
        return

    initial_document = write_html()
    with tempfile.TemporaryDirectory(prefix="report-preview-") as temp_dir:
        preview = Path(temp_dir) / "preview.pdf"
        profile = Path(temp_dir) / "chrome-profile"
        print_pdf(preview, profile)
        page_numbers = page_numbers_from_pdf(preview, initial_document)

        expected = re.findall(r'<span class="toc-page-number" data-target="([^"]+)"', initial_document)
        missing = [target for target in expected if target not in page_numbers]
        if missing:
            raise RuntimeError(f"Could not resolve PDF page numbers for: {', '.join(missing)}")

        write_html(page_numbers)
        print_pdf(PDF_OUTPUT, profile)
    page_count = len(PdfReader(PDF_OUTPUT).pages)
    print(f"Wrote {HTML_OUTPUT.name} and {PDF_OUTPUT.name} ({page_count} A4 pages)")


if __name__ == "__main__":
    main()
