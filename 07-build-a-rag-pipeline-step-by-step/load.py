# load.py: step 1, LOAD. Read every file in a folder into Documents (text + metadata).
# Standard library only. Real projects add a PDF loader (for example pypdf) the same way.
import csv, os, re
from dataclasses import dataclass, field
from html.parser import HTMLParser

@dataclass
class Document:
    doc_id: str                      # file name without extension
    text: str                        # clean text, headings kept as '#' lines
    meta: dict = field(default_factory=dict)

def front_matter(raw):               # '---' block at the top of a markdown file
    m = re.match(r"---\n(.*?)\n---\n", raw, re.S)
    if not m: return {}, raw
    meta = dict(line.split(": ", 1) for line in m.group(1).splitlines())
    return meta, raw[m.end():]

class HTMLText(HTMLParser):          # keep headings + paragraphs, drop menus and scripts
    SKIP = {"nav", "footer", "script", "style"}
    def __init__(self):
        super().__init__(); self.out, self.meta, self.skip, self.tag = [], {}, 0, ""
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta" and "name" in a: self.meta[a["name"]] = a["content"]
        if tag in self.SKIP: self.skip += 1
        self.tag = tag
    def handle_endtag(self, tag):
        if tag in self.SKIP: self.skip -= 1
    def handle_data(self, data):
        if self.skip or not data.strip() or self.tag == "title": return
        prefix = {"h1": "# ", "h2": "## "}.get(self.tag, "")
        self.out.append(prefix + data.strip())

def load_file(path):
    name, ext = os.path.splitext(os.path.basename(path))
    raw = open(path, encoding="utf-8").read()
    if ext == ".md":
        meta, text = front_matter(raw)
    elif ext == ".html":
        p = HTMLText(); p.feed(raw); meta, text = p.meta, "\n".join(p.out)
    elif ext == ".csv":              # one sentence per row: rows become searchable text
        rows = list(csv.DictReader(open(path, encoding="utf-8")))
        meta = {"doc_type": "table"}
        text = "# Plans\n" + "\n".join(
            f"## {r['plan']} plan\n{r['plan']} plan: {r['storage_gb']} GB storage, "
            f"Rs {r['price_inr_month']} per month, files up to {r['max_file_gb']} GB, "
            f"{r['devices']} devices." for r in rows)
    else:                            # .txt: first line is the title
        first, _, rest = raw.partition("\n")
        meta, text = {"doc_type": "policy"}, f"# {first}\n## {first}\n{rest}"
    meta = {"title": name, "audience": "customer", "version": None,   # defaults first
            **meta, "source": os.path.basename(path)}
    return Document(name, text.strip(), meta)

def load_folder(folder):
    return [load_file(os.path.join(folder, f)) for f in sorted(os.listdir(folder))]

if __name__ == "__main__":
    docs = load_folder(os.path.join(os.path.dirname(__file__), "data"))
    for d in docs:
        m = d.meta
        print(f"{m['source']:<20} {m['doc_type']:<13} v={m['version']!s:<4} {m['audience']:<8} {len(d.text):>4} chars")
    html = next(d for d in docs if d.meta["source"] == "errors.html")
    print("\nerrors.html after cleaning (no menu, footer or script):\n" + html.text[:150] + "...")
