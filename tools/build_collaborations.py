"""Build the collaborations pages, the machines page, sitemap.xml and llms-full.txt.

The text comes from tools/collaborations.json and tools/machines.json.

    python tools/build_collaborations.py          check the data, then write everything
    python tools/build_collaborations.py --check  check only, and fail if a page is out of date

The check stops the build when an image is used for two people, when two images
look the same, when a file is missing or unused, or when a figure has no source.
"""
import html
import json
import re
import sys
from itertools import combinations
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(__file__).with_name("collaborations.json")
MACHINES = Path(__file__).with_name("machines.json")
IMAGES = ROOT / "assets" / "collab"
SITE = "https://foadsf.github.io"
UPDATED = "2026-12-26"
PLACES = {
    "srl": ("University of Twente", "Surgical Robotics Lab"),
    "ram": ("University of Twente", "Robotics and Mechatronics"),
    "tue": ("TU Eindhoven", "TU Eindhoven"),
    "aut": ("Amirkabir University, Tehran", "Amirkabir, Tehran"),
}
# Words that made the first version of this site read like an advertisement.
BANNED = re.compile(
    r"pioneer|breakthrough|groundbreaking|revolution|cutting-edge|first-principles|deep-tech|flagship|"
    r"championed|spearhead|pivotal|milestone|seamless|world-class|\u2014|weekly (supervision )?sessions",
    re.I,
)
e = html.escape


def fingerprint(path):
    """Small difference hash: near-identical pictures get near-identical bits."""
    a = np.asarray(Image.open(path).convert("L").resize((17, 16), Image.LANCZOS)).astype(int)
    return (a[:, 1:] > a[:, :-1]).ravel()


def problems(people):
    out, owner = [], {}
    slugs = [p["slug"] for p in people]
    out += [f"slug used twice: {s}" for s in {s for s in slugs if slugs.count(s) > 1}]
    for p in people:
        if not p["figures"]:
            out.append(f"{p['slug']}: no figure")
        if not p.get("source"):
            out.append(f"{p['slug']}: no source")
        for f in p["figures"]:
            if f["file"] in owner:
                out.append(f"{f['file']} is used for both {owner[f['file']]} and {p['slug']}")
            owner[f["file"]] = p["slug"]
            if not (IMAGES / f["file"]).is_file():
                out.append(f"{f['file']}: missing")
            if not f.get("caption") or not f.get("alt"):
                out.append(f"{f['file']}: no caption or alt text")
        words = " ".join([p["card"], *p["body"], *(f["caption"] for f in p["figures"])])
        out += [f"{p['slug']}: wording '{m.group(0)}'" for m in BANNED.finditer(words)]
    out += [f"{x.name}: in assets/collab but not used" for x in IMAGES.glob("*.*") if x.name not in owner]
    photos = [x for x in (*IMAGES.glob("*.jpg"), *(ROOT / "assets").glob("*.jpg")) if x.name != "portrait.jpg"]
    prints = {x: fingerprint(x) for x in photos}
    for a, b in combinations(photos, 2):
        if (prints[a] != prints[b]).sum() <= 24:
            out.append(f"{a.name} and {b.name} look like the same picture")
    return out


def machine_problems(m):
    out = []
    projects = [p for j in m["jobs"] for p in j["projects"]]
    files = [p["file"] for p in projects]
    out += [f"{f}: used twice on the machines page" for f in {f for f in files if files.count(f) > 1}]
    for p in projects:
        path = ROOT / p["file"].lstrip("/")
        if not path.is_file():
            out.append(f"{p['file']}: missing")
        elif Image.open(path).size != (p["width"], p["height"]):
            out.append(f"{p['file']}: size does not match machines.json")
        if not p.get("alt") or not p.get("caption"):
            out.append(f"{p['name']}: no caption or alt text")
    unused = {f"/assets/work/{x.name}" for x in (ROOT / "assets" / "work").glob("*.*")} - set(files)
    out += [f"{f}: not used" for f in unused]
    words = " ".join([m["description"], m["note"], *(j["also"] for j in m["jobs"]), *(p["text"] + p["caption"] for p in projects)])
    # words that must stay off the page, kept in a local file that is not in git
    local = ROOT / "_masters" / "private_words.txt"
    private = re.compile(local.read_text(encoding="utf-8").strip() if local.is_file() else r"(?!)", re.I)
    out += [f"machines: wording '{x.group(0)}'" for r in (BANNED, private) for x in r.finditer(words)]
    return out


def head(title, description, path, image, graph):
    data = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, indent=1)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{e(title)}</title>
  <meta name="description" content="{e(description)}">
  <meta name="author" content="Foad S. Farimani">
  <meta name="robots" content="index, follow, max-image-preview:large">
  <meta name="theme-color" content="#143656">
  <link rel="canonical" href="{SITE}{path}">
  <link rel="icon" type="image/svg+xml" href="/assets/favicon.svg">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="Foad S. Farimani">
  <meta property="og:title" content="{e(title)}">
  <meta property="og:description" content="{e(description)}">
  <meta property="og:url" content="{SITE}{path}">
  <meta property="og:image" content="{SITE}{image}">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&amp;family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;0,6..72,600;0,6..72,700;1,6..72,400&amp;display=swap" rel="stylesheet">
  <link rel="stylesheet" href="/styles.css">
  <script type="application/ld+json">
{data}
  </script>
</head>
"""


def shell(body, current="/collaborations/"):
    """Header and footer are taken from the homepage, so they can never drift apart."""
    home = (ROOT / "index.html").read_text(encoding="utf-8")
    header = re.search(r'  <header class="site-header".*?</header>\n', home, re.S).group(0)
    footer = re.search(r'  <footer class="site-footer">.*?</footer>\n', home, re.S).group(0)
    header = header.replace('href="#top"', 'href="/"').replace('href="#', 'href="/#')
    header = header.replace(f'<a href="{current}">', f'<a class="is-current" href="{current}">', 1)
    return (
        '<body>\n  <a class="skip-link" href="#main">Skip to main content</a>\n'
        f'{header}\n  <main id="main">\n{body}  </main>\n\n{footer}\n  <script src="/main.js" defer></script>\n</body>\n</html>\n'
    )


def crumbs(*names):
    urls = [f"{SITE}/", f"{SITE}/collaborations/"]
    items = [{"@type": "ListItem", "position": i + 1, "name": n} for i, n in enumerate(names)]
    for item, url in zip(items, urls):
        item["item"] = url
    return {"@type": "BreadcrumbList", "itemListElement": items}


def figure(f, first=False):
    load = 'fetchpriority="high"' if first else 'loading="lazy"'
    return (
        f'<figure class="person-figure"><img src="/assets/collab/{f["file"]}" alt="{e(f["alt"])}" width="1200" height="900" {load} decoding="async">'
        f'<figcaption>{e(f["caption"])}</figcaption></figure>'
    )


def person_page(p, before, after):
    where = PLACES[p["place"]][0]
    path = f"/collaborations/{p['slug']}/"
    share = next((f["file"] for f in p["figures"] if f["file"].endswith(".jpg")), None)
    graph = [
        {
            "@type": "WebPage", "url": SITE + path, "name": f"{p['name']}: {p['topic']}", "description": p["card"],
            "isPartOf": {"@id": f"{SITE}/#website"}, "author": {"@id": f"{SITE}/#person"},
            "about": {"@type": "Person", "name": p["name"]},
        },
        crumbs("Home", "Collaborations", p["name"]),
    ]
    title = f'          <p class="person-title">{e(p["title"])}</p>\n' if p["title"] else ""
    text = "".join(f"          <p>{e(t)}</p>\n" for t in p["body"])
    also = f'          <p class="person-with">Also involved: {e(p["with"])}</p>\n' if p.get("with") else ""
    links = "".join(
        f'<a class="text-link" href="{e(x["url"])}" target="_blank" rel="noopener">{e(x["label"])} &nearr;</a>' for x in p["links"]
    )
    links = f'          <p class="person-links">{links}</p>\n' if links else ""
    rest = "".join(f"          {figure(f)}\n" for f in p["figures"][1:])
    rest = f'        <div class="person-gallery">\n{rest}        </div>\n' if rest else ""
    body = f"""    <article class="section person">
      <div class="container">
        <nav class="breadcrumb" aria-label="Breadcrumb"><a href="/collaborations/">Collaborations</a><span aria-hidden="true">/</span><span>{e(p["name"])}</span></nav>
        <div class="person-top">
          <div class="person-copy">
          <h1>{e(p["name"])}</h1>
          <p class="person-meta">{e(p["role"])}<br>{e(where)}, {e(p["years"])}</p>
{title}{text}{also}{links}          </div>
          {figure(p["figures"][0], True)}
        </div>
{rest}        <nav class="collab-pager" aria-label="More people">
          <a class="pager-link" href="/collaborations/{before["slug"]}/"><span class="pager-dir">&larr; Previous</span><strong>{e(before["name"])}</strong></a>
          <a class="pager-link pager-next" href="/collaborations/{after["slug"]}/"><span class="pager-dir">Next &rarr;</span><strong>{e(after["name"])}</strong></a>
        </nav>
      </div>
    </article>
"""
    image = f"/assets/collab/{share}" if share else "/assets/og-card.png"
    return head(f"{p['name']}: {p['topic']} | Foad S. Farimani", p["card"], path, image, graph) + shell(body)


def card(p, i):
    f = p["figures"][0]
    load = "" if i < 3 else ' loading="lazy"'
    src = f"/assets/collab/{f['file']}"
    if f["file"].endswith(".jpg"):
        src = f"/assets/collab/small/{f['file']}"
    return f"""          <a class="collab-card" href="/collaborations/{p["slug"]}/" data-place="{p["place"]}">
            <span class="collab-card-media"><img src="{src}" alt="{e(f["alt"])}" width="640" height="480"{load} decoding="async"></span>
            <span class="collab-card-body">
              <span class="collab-card-meta">{e(p["topic"])}</span>
              <strong class="collab-card-name">{e(p["name"])}</strong>
              <span class="collab-card-desc">{e(p["card"])}</span>
              <span class="collab-card-where">{e(PLACES[p["place"]][1])}, {e(p["years"])}</span>
            </span>
          </a>
"""


def hub(people):
    text = "Students and fellow researchers I worked with between 2006 and 2020, on medical robots, air motors and needles."
    graph = [
        {
            "@type": "CollectionPage", "url": f"{SITE}/collaborations/", "name": "People I've worked with", "description": text,
            "isPartOf": {"@id": f"{SITE}/#website"}, "author": {"@id": f"{SITE}/#person"},
        },
        crumbs("Home", "Collaborations"),
    ]
    buttons = '<button class="filter-btn is-active" type="button" data-filter="all" aria-pressed="true">All</button>'
    for key, (_, short) in PLACES.items():
        buttons += f'<button class="filter-btn" type="button" data-filter="{key}" aria-pressed="false">{e(short)}</button>'
    body = f"""    <section class="section">
      <div class="container">
        <div class="page-intro">
          <h1>People I've worked with</h1>
          <p>{e(text)} Some I supervised, some worked beside me. These pages are about what they made. Most pictures come from their theses, cleaned up or re-rendered for this site.</p>
        </div>
        <div class="filter-bar" role="group" aria-label="Filter by place">{buttons}</div>
        <div class="collab-grid" id="collabGrid">
{"".join(card(p, i) for i, p in enumerate(people))}        </div>
      </div>
    </section>
"""
    return head("People I've worked with | Foad S. Farimani", text, "/collaborations/", "/assets/collab/ruud-spoor-1.jpg", graph) + shell(body)


def machines_page(m):
    path = "/machines/"
    graph = [
        {
            "@type": "WebPage", "url": SITE + path, "name": m["title"], "description": m["description"],
            "isPartOf": {"@id": f"{SITE}/#website"}, "author": {"@id": f"{SITE}/#person"},
        },
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{SITE}/"},
            {"@type": "ListItem", "position": 2, "name": m["title"], "item": SITE + path},
        ]},
    ]
    body = f"""    <section class="section">
      <div class="container">
        <div class="page-intro">
          <h1>{e(m["title"])}</h1>
          <p>{e(m["description"])} {e(m["note"])}</p>
        </div>
"""
    first = True
    for j in m["jobs"]:
        body += f"""        <section class="job" id="{j["id"]}">
          <h2>{e(j["employer"])}</h2>
          <p class="job-role">{e(j["role"])}</p>
          <div class="gallery-grid">
"""
        for p in j["projects"]:
            load = 'fetchpriority="high"' if first else 'loading="lazy"'
            first = False
            body += f"""            <article class="gallery-frame project">
              <img src="{p["file"]}" alt="{e(p["alt"])}" width="{p["width"]}" height="{p["height"]}" {load} decoding="async">
              <span class="media-caption">{e(p["caption"].rstrip("."))} (illustration).</span>
              <h3>{e(p["name"])}</h3>
              <p>{e(p["text"])}</p>
            </article>
"""
        body += f"""          </div>
          <p class="section-more">{e(j["also"])}</p>
        </section>
"""
    body += "      </div>\n    </section>\n"
    image = m["jobs"][0]["projects"][0]["file"]
    return head(f"{m['title']} | Foad S. Farimani", m["description"], path, image, graph) + shell(body, path)


def sitemap(people):
    urls = ["/", "/machines/", "/collaborations/", *(f"/collaborations/{p['slug']}/" for p in people)]
    rows = "".join(f"  <url><loc>{SITE}{u}</loc><lastmod>{UPDATED}</lastmod></url>\n" for u in urls)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{rows}</urlset>\n'


def llms_full(people, m):
    out = (ROOT / "llms.txt").read_text(encoding="utf-8").rstrip() + f"\n\n## {m['title']}\n{m['description']}\n"
    for j in m["jobs"]:
        out += f"\n### {j['employer']}\n{j['role']}\n"
        out += "".join(f"- {p['name']}: {p['text']}\n" for p in j["projects"]) + j["also"] + "\n"
    out += f"{SITE}/machines/\n\n## People and projects, 2006 to 2020\n"
    for p in people:
        title = f' Title: "{p["title"]}".' if p["title"] else ""
        out += f"\n### {p['name']}\n{p['role']}, {PLACES[p['place']][0]}, {p['years']}. {p['topic']}.{title}\n{' '.join(p['body'])}\n{SITE}/collaborations/{p['slug']}/\n"
    return out


def main():
    people = json.loads(DATA.read_text(encoding="utf-8"))
    machines = json.loads(MACHINES.read_text(encoding="utf-8"))
    found = problems(people) + machine_problems(machines)
    if found:
        raise SystemExit("Not built:\n  " + "\n  ".join(found))
    pages = {ROOT / "collaborations" / "index.html": hub(people), ROOT / "sitemap.xml": sitemap(people), ROOT / "llms-full.txt": llms_full(people, machines), ROOT / "machines" / "index.html": machines_page(machines)}
    for i, p in enumerate(people):
        pages[ROOT / "collaborations" / p["slug"] / "index.html"] = person_page(p, people[i - 1], people[(i + 1) % len(people)])
    if "--check" in sys.argv:
        stale = [str(f.relative_to(ROOT)) for f, t in pages.items() if not f.is_file() or f.read_text(encoding="utf-8") != t]
        if stale:
            raise SystemExit("Out of date, run the build:\n  " + "\n  ".join(stale))
        print(f"OK: {len(people)} people, {sum(len(p['figures']) for p in people)} figures, none shared")
        return
    for f, t in pages.items():
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(t, encoding="utf-8", newline="\n")
    print(f"built {len(pages)} files")


if __name__ == "__main__":
    main()
