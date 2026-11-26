#!/usr/bin/env python3
"""
Static blog generator for akshanshjaiswal.com

Write posts as Markdown in _content/<YYYY-MM-DD>-<slug>.md with a small
front-matter block, then run ./build.sh (or .venv/bin/python build.py).

It renders each post into posts/<slug>.html using the site's terminal design,
and regenerates: the blog index (posts.html), sitemap.xml, and feed.xml (RSS).
Existing hand-written pages are left untouched. Output is pure static HTML —
no build step runs on GitHub Pages.
"""
import re
import html
import json
import pathlib
from datetime import datetime, timezone
import markdown

ROOT = pathlib.Path(__file__).resolve().parent
CONTENT = ROOT / "_content"
POSTS = ROOT / "posts"
SITE_URL = "https://akshanshjaiswal.com"
AUTHOR = "Akshansh Jaiswal"
TWITTER = "@akshanshjaiswl"

# ---- shared chrome (kept identical to the hand-written pages) -----------------
NAV = """  <nav class="navbar" aria-label="Primary">
    <div class="nav-container">
      <a class="logo" href="/" aria-label="Home">Akshansh Jaiswal</a>
      <button class="hamburger" aria-label="Toggle menu" aria-expanded="false">
        <span></span><span></span><span></span>
      </button>
      <ul class="nav-links">
        <li><a href="/">Home</a></li>
        <li><a href="/posts.html">Blog</a></li>
        <li><a href="/contributions.html">Contributions</a></li>
        <li><a href="/assets/resume.pdf" target="_blank" rel="noopener">Resume</a></li>
        <li><a href="/community.html">Community</a></li>
      </ul>
    </div>
  </nav>"""

FOOTER = """  <footer class="site-footer">
    <div class="footer-inner">
      <span class="sig">&copy; <span id="year">2020&ndash;2026</span> <b>Akshansh Jaiswal</b></span>
      <span class="foot-links">
        <a href="https://github.com/jaiswalakshansh" target="_blank" rel="noopener">GitHub</a>
        <a href="https://linkedin.com/in/akshanshjaiswal" target="_blank" rel="noopener">LinkedIn</a>
        <a href="https://twitter.com/akshanshjaiswl" target="_blank" rel="noopener">Twitter</a>
        <a href="https://hackerone.com/akshansh" target="_blank" rel="noopener">HackerOne</a>
        <a href="mailto:akshanshjaiswal4@gmail.com">Email</a>
      </span>
      <span class="sig">built in the terminal</span>
    </div>
  </footer>"""

ICONS = """  <link rel="stylesheet" href="/assets/style.css">
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <link rel="icon" href="/assets/images/dp.jpeg" sizes="any">
  <link rel="apple-touch-icon" href="/assets/images/dp.jpeg">
  <link rel="alternate" type="application/rss+xml" title="Akshansh Jaiswal" href="/feed.xml">
  <link rel="manifest" href="/site.webmanifest">"""

# ---- legacy / external blog entries (preserved in the index) ------------------
# date (ISO), display, title, url, external?
LEGACY_POSTS = [
    ("2026-11-26", "November 26, 2026", "Inside ARTEX: How an AI Hacker Thinks for Eight Hours Straight",
     "https://blog.akshanshjaiswal.com/inside-artex-how-an-ai-hacker-thinks-for-eight-hours-straight", True),
    ("2026-10-21", "October 21, 2026", "The eMudhra Certificate Incident: Why Eight Weak Keys Became a Big Internet Security Issue",
     "https://blog.akshanshjaiswal.com/the-emudhra-certificate-incident-why-eight-weak-keys-became-a-big-internet-security-issue", True),
    ("2025-07-22", "July 22, 2025", "The UPI Architecture : A Security Look",
     "https://blog.akshanshjaiswal.com/the-upi-architecture-a-security-look", True),
    ("2022-02-02", "February 02, 2022", "Hackerone Hacky-Holidays H1-CTF v2 Writeup",
     "https://hackerone.com/reports/1434017", True),
    ("2021-06-18", "June 18, 2021", "Hackerone Todayisnew 100k CTF Writeup",
     "https://hackerone.com/reports/1217702", True),
    ("2021-01-24", "January 24, 2021", "Hackerone Hacky-Holidays H1-CTF Writeup",
     "https://hackerone.com/reports/1067037", True),
    ("2020-11-10", "November 10, 2020", "BugPoc XSS-CTF Writeup",
     "https://akshanshjaiswal.medium.com/bugpoc-xss-ctf-challenge-6136b33c995e", True),
    ("2020-08-31", "August 31, 2020", "Vuldroid - Vulnerable Android App Walkthrough",
     "https://akshanshjaiswal.medium.com/vuldroid-app-walkthrough-8f8e4511cad5", True),
    ("2020-07-28", "July 28, 2020", "Pre-Access to Victim’s Account via Facebook Signup",
     "https://medium.com/@akshanshjaiswal/pre-access-to-victims-account-via-facebook-signup-60219e9e381d", True),
    ("2020-06-18", "June 18, 2020", "Hackerone H1-2006 2020 CTF Writeup",
     "https://hackerone.com/reports/889886", True),
    ("2020-06-13", "June 13, 2020", "Hackerone H101 Android Challenges Walkthrough",
     "/posts/h101.html", False),
]

MONTHS = ["", "January", "February", "March", "April", "May", "June",
          "July", "August", "September", "October", "November", "December"]


def parse_frontmatter(text):
    """Return (meta_dict, body). Front matter is the first --- ... --- block."""
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", text, re.S)
    if not m:
        return {}, text
    raw, body = m.group(1), m.group(2)
    meta = {}
    for line in raw.splitlines():
        if not line.strip() or ":" not in line:
            continue
        key, val = line.split(":", 1)
        key, val = key.strip(), val.strip()
        # guard: a well-formed front-matter key is a simple identifier. If we see
        # prose here, the closing '---' is probably missing and body got swallowed.
        if not re.match(r"^[A-Za-z0-9_-]+$", key):
            raise ValueError(
                f"Malformed front matter (key={key!r}...). "
                "Add the closing '---' immediately after the front-matter block."
            )
        if val.startswith("[") and val.endswith("]"):
            meta[key] = [v.strip().strip('"').strip("'")
                         for v in val[1:-1].split(",") if v.strip()]
        else:
            meta[key] = val.strip().strip('"').strip("'")
    return meta, body.lstrip("\n")


def disp_date(iso):
    y, m, d = iso.split("-")
    return f"{MONTHS[int(m)]} {int(d):02d}, {y}"


def build_head(title, desc, canonical, og_type="website", og_image="/assets/images/dp.jpeg",
               keywords="", article_meta="", jsonld_blocks=None):
    kw = f'\n  <meta name="keywords" content="{html.escape(keywords)}">' if keywords else ""
    jl = "\n".join(
        '  <script type="application/ld+json">\n  ' + json.dumps(b, indent=2).replace("\n", "\n  ") + "\n  </script>"
        for b in (jsonld_blocks or [])
    )
    img = og_image if og_image.startswith("http") else SITE_URL + og_image
    return f"""  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta http-equiv="Content-Language" content="en">

  <meta name="author" content="{AUTHOR}">
  <meta name="description" content="{html.escape(desc)}">{kw}

  <title>{html.escape(title)}</title>

  <link rel="canonical" href="{canonical}">

  <meta property="og:title" content="{html.escape(title)}">
  <meta property="og:description" content="{html.escape(desc)}">
  <meta property="og:type" content="{og_type}">
  <meta property="og:url" content="{canonical}">
  <meta property="og:image" content="{img}">
  <meta property="og:site_name" content="Akshansh Jaiswal">
  <meta property="og:locale" content="en_US">
{article_meta}  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:site" content="{TWITTER}">
  <meta name="twitter:creator" content="{TWITTER}">
  <meta name="twitter:title" content="{html.escape(title)}">
  <meta name="twitter:description" content="{html.escape(desc)}">
  <meta name="twitter:image" content="{img}">

  <meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1">
  <meta name="theme-color" content="#0a0e14">
  <meta name="msapplication-TileColor" content="#0a0e14">

{jl}

{ICONS}"""


def render_post(meta, body_html):
    slug = meta["slug"]
    title = meta["title"]
    full_title = f"{title} | Akshansh Jaiswal"
    canonical = f"{SITE_URL}/posts/{slug}.html"
    date_iso = meta["date"]
    tags = meta.get("tags", [])
    words = len(re.sub(r"<[^>]+>", " ", body_html).split())
    rt = max(1, round(words / 200))
    keywords = ",".join(tags)

    article_meta = (
        f'  <meta property="article:published_time" content="{date_iso}T12:00:00+05:30">\n'
        f'  <meta property="article:author" content="{AUTHOR}">\n'
        + "".join(f'  <meta property="article:tag" content="{html.escape(t)}">\n' for t in tags)
    )

    blogposting = {
        "@context": "https://schema.org", "@type": "BlogPosting",
        "headline": title, "description": meta.get("description", ""),
        "image": SITE_URL + meta.get("og_image", "/assets/images/dp.jpeg"),
        "author": {"@type": "Person", "name": AUTHOR, "url": SITE_URL},
        "publisher": {"@type": "Person", "name": AUTHOR},
        "datePublished": f"{date_iso}T12:00:00+05:30",
        "dateModified": f"{date_iso}T12:00:00+05:30",
        "mainEntityOfPage": {"@type": "WebPage", "@id": canonical},
        "keywords": tags,
        "articleSection": "Security",
    }
    breadcrumb = {
        "@context": "https://schema.org", "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE_URL + "/"},
            {"@type": "ListItem", "position": 2, "name": "Blog", "item": SITE_URL + "/posts.html"},
            {"@type": "ListItem", "position": 3, "name": title, "item": canonical},
        ],
    }
    head = build_head(full_title, meta.get("description", ""), canonical, og_type="article",
                      og_image=meta.get("og_image", "/assets/images/dp.jpeg"), keywords=keywords,
                      article_meta=article_meta, jsonld_blocks=[blogposting, breadcrumb])

    tag_html = " ".join(f'<span class="tag">{html.escape(t)}</span>' for t in tags)
    subtitle = meta.get("subtitle", "")
    sub_html = f'    <p class="post-sub">{html.escape(subtitle)}</p>\n' if subtitle else ""
    repo = meta.get("repo", "")
    repo_html = (
        f'    <div class="repo-callout"><span class="rc-label">companion repo</span> '
        f'<a href="{repo}" target="_blank" rel="noopener">{repo.replace("https://", "")}</a></div>\n'
        if repo else ""
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
{head}
</head>
<body>
{NAV}

  <main class="blog-post">
    <a class="post-back" href="/posts.html">cd ../blog</a>
    <h1>{html.escape(title)}</h1>
{sub_html}    <p class="post-meta"><span class="date">{disp_date(date_iso)}</span> &middot; {rt} min read &middot; {tag_html}</p>
{repo_html}{body_html}
  </main>

{FOOTER}

  <script src="/assets/style.js"></script>
</body>
</html>
"""


def render_index(entries):
    """entries: list of (date_iso, display, title, url, external)"""
    items = []
    for date_iso, display, title, url, external in entries:
        ext = ' target="_blank" rel="noopener"' if external else ""
        items.append(
            f'      <li><span>{display}</span> &mdash; '
            f'<a href="{url}"{ext}>{html.escape(title)}</a></li>'
        )
    body = "\n".join(items)
    desc = ("Security blog by Akshansh Jaiswal covering AI security, bug bounty techniques, "
            "CTF writeups, mobile security, web security, and vulnerability research.")
    blog_ld = {
        "@context": "https://schema.org", "@type": "Blog",
        "name": "Akshansh Jaiswal Security Blog", "description": desc,
        "url": SITE_URL + "/posts.html",
        "author": {"@type": "Person", "name": AUTHOR, "url": SITE_URL},
        "publisher": {"@type": "Person", "name": AUTHOR},
        "inLanguage": "en-US",
        "about": ["AI Security", "Cybersecurity", "Bug Bounty Hunting", "CTF Competitions",
                  "Mobile Security", "Web Security", "Vulnerability Research"],
    }
    crumb = {
        "@context": "https://schema.org", "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE_URL + "/"},
            {"@type": "ListItem", "position": 2, "name": "Blog", "item": SITE_URL + "/posts.html"},
        ],
    }
    head = build_head("Security Blog & CTF Writeups | Akshansh Jaiswal", desc,
                      SITE_URL + "/posts.html",
                      keywords="security blog,ai security,bug bounty writeups,ctf writeups,"
                               "vulnerability research,mobile security,web security,cybersecurity blog",
                      jsonld_blocks=[blog_ld, crumb])
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
{head}
</head>
<body>
{NAV}

  <main class="blog-listing">
    <h1>Blog Posts</h1>
    <ul class="post-list">
{body}
    </ul>
  </main>

{FOOTER}

  <script src="/assets/style.js"></script>
</body>
</html>
"""


def render_sitemap(native):
    rows = [
        ("/", "monthly", "1.0"),
        ("/posts.html", "weekly", "0.9"),
        ("/contributions.html", "monthly", "0.8"),
        ("/community.html", "monthly", "0.7"),
    ]
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for loc, cf, pr in rows:
        out += [f"  <url><loc>{SITE_URL}{loc}</loc><lastmod>{today}</lastmod>"
                f"<changefreq>{cf}</changefreq><priority>{pr}</priority></url>"]
    for meta in native:
        out += [f"  <url><loc>{SITE_URL}/posts/{meta['slug']}.html</loc>"
                f"<lastmod>{meta['date']}</lastmod><changefreq>yearly</changefreq><priority>0.7</priority></url>"]
    out += [f"  <url><loc>{SITE_URL}/posts/h101.html</loc><lastmod>2026-07-12</lastmod>"
            f"<changefreq>yearly</changefreq><priority>0.6</priority></url>",
            "</urlset>", ""]
    return "\n".join(out)


def render_rss(native):
    now = datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")
    items = []
    for meta in native:
        link = f"{SITE_URL}/posts/{meta['slug']}.html"
        pub = datetime.strptime(meta["date"], "%Y-%m-%d").strftime("%a, %d %b %Y 12:00:00 +0530")
        items.append(
            "    <item>\n"
            f"      <title>{html.escape(meta['title'])}</title>\n"
            f"      <link>{link}</link>\n"
            f"      <guid>{link}</guid>\n"
            f"      <pubDate>{pub}</pubDate>\n"
            f"      <description>{html.escape(meta.get('description',''))}</description>\n"
            "    </item>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n'
        "  <channel>\n"
        "    <title>Akshansh Jaiswal — Security Blog</title>\n"
        f"    <link>{SITE_URL}/posts.html</link>\n"
        '    <atom:link href="' + SITE_URL + '/feed.xml" rel="self" type="application/rss+xml"/>\n'
        "    <description>AI security, bug bounty, and offensive security writeups by Akshansh Jaiswal.</description>\n"
        "    <language>en-us</language>\n"
        f"    <lastBuildDate>{now}</lastBuildDate>\n"
        + "\n".join(items) + "\n"
        "  </channel>\n</rss>\n"
    )


def inject_diagrams(html_body):
    """Replace a `DIAGRAM::name::caption` line with an inline-SVG <figure>."""
    def repl(m):
        name, caption = m.group(1), m.group(2).strip()
        svg_path = CONTENT / "diagrams" / f"{name}.svg"
        if not svg_path.exists():
            raise ValueError(f"diagram not found: _content/diagrams/{name}.svg")
        svg = svg_path.read_text(encoding="utf-8").strip()
        cap = f"\n<figcaption>{caption}</figcaption>" if caption else ""
        return f'<figure class="diagram">\n{svg}{cap}\n</figure>'
    return re.sub(r"<p>DIAGRAM::([a-z0-9-]+)::(.*?)</p>", repl, html_body, flags=re.S)


def main():
    md = markdown.Markdown(extensions=["extra", "sane_lists", "toc", "smarty"])
    POSTS.mkdir(exist_ok=True)
    native = []
    for path in sorted(CONTENT.glob("*.md")):
        meta, body = parse_frontmatter(path.read_text(encoding="utf-8"))
        md.reset()
        body_html = md.convert(body)
        # make wide tables horizontally scrollable on narrow screens
        body_html = (body_html.replace("<table>", '<div class="table-wrap"><table>')
                              .replace("</table>", "</table></div>"))
        body_html = inject_diagrams(body_html)
        (POSTS / f"{meta['slug']}.html").write_text(render_post(meta, body_html), encoding="utf-8")
        native.append(meta)
        print(f"  post  -> posts/{meta['slug']}.html  ({meta['date']})")

    # blog index: native posts + legacy, newest first
    entries = [(m["date"], disp_date(m["date"]), m["title"], f"/posts/{m['slug']}.html", False)
               for m in native] + LEGACY_POSTS
    entries.sort(key=lambda e: e[0], reverse=True)
    (ROOT / "posts.html").write_text(render_index(entries), encoding="utf-8")
    (ROOT / "sitemap.xml").write_text(render_sitemap(native), encoding="utf-8")
    (ROOT / "feed.xml").write_text(render_rss(native), encoding="utf-8")
    print(f"  index -> posts.html  ({len(entries)} entries)")
    print("  sitemap.xml, feed.xml regenerated")


if __name__ == "__main__":
    main()
