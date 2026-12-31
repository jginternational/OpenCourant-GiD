#!/usr/bin/env python3
"""Builds opencourant.gid/help/guide.html, the guide that the OpenCourant menu opens, from docs/guide.md.

Usage: python tools/build_help.py [--check]      --check only says whether the page is up to date

It understands the Markdown used in the guide: headings, paragraphs, lists with one sublevel, tables, bold, code, links
and images. The images are copied next to the page, and links to other documents go to the repository.
"""
import html, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE, HELP = ROOT / "docs/guide.md", ROOT / "opencourant.gid/help"
REPOSITORY = "https://github.com/jginternational/OpenCourant-GiD/blob/main/docs/"
STYLE = """body{font:16px/1.5 system-ui,sans-serif;max-width:52rem;margin:2rem auto;padding:0 1rem;color:#222;background:#fff}
h1,h2{line-height:1.2}h2{margin-top:2.2rem;border-bottom:1px solid #ccc}code{background:#eee;padding:.1em .3em;border-radius:3px}
table{border-collapse:collapse;width:100%}th,td{border:1px solid #ccc;padding:.35rem .6rem;text-align:left;vertical-align:top}
th{background:#f3f3f3}img{max-width:100%}a{color:#0b62a8}
@media(prefers-color-scheme:dark){body{color:#ddd;background:#1c1c1c}code,th{background:#333}a{color:#7bbcf0}}"""


def inline(text):
    codes = []
    text = re.sub(r"`([^`]+)`", lambda m: codes.append(m[1]) or f"\0{len(codes) - 1}\0", text)
    text = html.escape(text, quote=False)
    text = re.sub(r"!\[([^]]*)\]\(img/([^)]+)\)", r'<img src="\2" alt="\1">', text)

    def link(m):
        url = m[2] if re.match(r"https?:|#", m[2]) else REPOSITORY + m[2]
        return f'<a href="{url}">{m[1]}</a>'
    text = re.sub(r"\[([^]]+)\]\(([^)]+)\)", link, text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    return re.sub(r"\0(\d+)\0", lambda m: f"<code>{html.escape(codes[int(m[1])], quote=False)}</code>", text)


def convert(markdown):
    out, lines, k = [], markdown.splitlines(), 0
    item = re.compile(r"( *)(-|\d+\.) +(.*)")
    while k < len(lines):
        line = lines[k]
        if not line.strip():
            k += 1
        elif m := re.match(r"(#+) (.*)", line):
            n = len(m[1])
            out.append(f"<h{n}>{inline(m[2])}</h{n}>")
            k += 1
        elif line.startswith("|"):
            rows = []
            while k < len(lines) and lines[k].startswith("|"):
                rows.append([c.strip() for c in lines[k].strip().strip("|").split("|")])
                k += 1
            out.append("<table>")
            for n, row in enumerate(rows):
                if n != 1:   # 1 is the |---| line
                    tag = "td" if n else "th"
                    out.append("<tr>" + "".join(f"<{tag}>{inline(c)}</{tag}>" for c in row) + "</tr>")
            out.append("</table>")
        elif item.match(line):
            items = []   # [level, tag, text]
            while k < len(lines) and lines[k].strip():
                m = item.match(lines[k])
                if m:
                    items.append([1 if m[1] else 0, "ul" if m[2] == "-" else "ol", m[3]])
                else:
                    items[-1][2] += " " + lines[k].strip()
                k += 1
            open_tags = []
            for level, tag, text in items:
                while len(open_tags) > level + 1:
                    out.append(f"</li></{open_tags.pop()}>")
                if len(open_tags) == level + 1:
                    out.append("</li>")
                else:
                    out.append(f"<{tag}>")
                    open_tags.append(tag)
                out.append(f"<li>{inline(text)}")
            while open_tags:
                out.append(f"</li></{open_tags.pop()}>")
        else:
            text = []
            while k < len(lines) and lines[k].strip() and not re.match(r"#|\|", lines[k]) and not item.match(lines[k]):
                text.append(lines[k].strip())
                k += 1
            out.append(f"<p>{inline(' '.join(text))}</p>")
    return "\n".join(out)


def build():
    """name -> contents of each file of the help folder"""
    markdown = SOURCE.read_text(encoding="utf-8")
    title = re.match(r"# (.*)", markdown)[1]
    page = (f'<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>OpenCourant in GiD: {title}</title>\n'
            f"<style>\n{STYLE}\n</style>\n</head>\n<body>\n<!-- built by tools/build_help.py from docs/guide.md: do not edit -->\n"
            f"{convert(markdown)}\n</body>\n</html>\n")
    files = {"guide.html": page.encode()}
    for name in re.findall(r"!\[[^]]*\]\(img/([^)]+)\)", markdown):
        files[name] = (SOURCE.parent / "img" / name).read_bytes()
    return files


if __name__ == "__main__":
    files = build()
    current = {p.name: p.read_bytes() for p in HELP.glob("*")}
    # git may check the page out with Windows line ends
    same = {n: c.replace(b"\r\n", b"\n") if n.endswith(".html") else c for n, c in current.items()} == files
    if "--check" in sys.argv:
        print("ok  the help is up to date" if same else "BAD the help is out of date: run tools/build_help.py")
        sys.exit(0 if same else 1)
    HELP.mkdir(exist_ok=True)
    for name in current.keys() - files.keys():
        (HELP / name).unlink()
    for name, data in files.items():
        (HELP / name).write_bytes(data)
    print("written:", ", ".join(files))
