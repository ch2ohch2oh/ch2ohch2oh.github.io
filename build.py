import os
import glob
import re
import shutil
import markdown
import frontmatter
from jinja2 import Environment, FileSystemLoader
from datetime import date, datetime

# Configuration
CONTENT_DIR = "content"
STATIC_DIR = "static"
OUTPUT_DIR = "dist"
TEMPLATES_DIR = "templates"
MARKDOWN_EXTENSIONS = ["fenced_code"]

# Setup Jinja2 environment
env = Environment(loader=FileSystemLoader(TEMPLATES_DIR))


def render_markdown(text):
    return markdown.markdown(text, extensions=MARKDOWN_EXTENSIONS)


def parse_date(value, file_path):
    """Return a date, or None if the post has no date."""
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return datetime.strptime(str(value), "%Y-%m-%d").date()
    except ValueError:
        raise ValueError(f"{file_path}: date must be YYYY-MM-DD, got {value!r}")


def load_site():
    """Load index.md: text before the first "##" is the intro, each "##" is a box."""
    page = frontmatter.load(os.path.join(CONTENT_DIR, "index.md"))
    intro, *rest = re.split(r"<h2>(.*?)</h2>", render_markdown(page.content))
    sections = [
        {"title": title, "content": content}
        for title, content in zip(rest[::2], rest[1::2])
    ]
    return {
        "title": page.get("title", "Home"),
        "intro": intro.strip(),
        "sections": sections,
    }


def load_posts():
    posts = []
    for file_path in sorted(glob.glob(os.path.join(CONTENT_DIR, "posts", "*.md"))):
        post = frontmatter.load(file_path)
        slug = os.path.splitext(os.path.basename(file_path))[0]
        posts.append(
            {
                "title": post.get("title", "Untitled"),
                "date": parse_date(post.get("date"), file_path),
                "content": render_markdown(post.content),
                "url": f"{slug}.html",
            }
        )

    # Newest first, undated posts last
    posts.sort(key=lambda post: post["date"] or date.min, reverse=True)
    return posts


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def sentence_case(text):
    return text[:1].upper() + text[1:]


def fix_links(html):
    """Point relative links and images one folder up, since the chat lives in chat/."""
    return re.sub(r'\b(href|src)="(?![a-z][a-z0-9+.-]*:|/|#)', r'\1="../', html)


def render_chat(site, posts):
    """Render the chat version from the same content as the other pages."""
    page = frontmatter.load(os.path.join(CONTENT_DIR, "chat.md"))
    sections = []
    for section in site["sections"]:
        section_id = slugify(section["title"])
        title = sentence_case(section["title"])
        sections.append(
            {
                "id": section_id,
                "title": title,
                "question": page["questions"].get(section_id, f"Tell me about {title}"),
                "opener": page["openers"].get(section_id),
                "hint": page["hints"].get(section_id, section["title"]),
                "content": fix_links(section["content"]),
            }
        )
    chat_posts = [
        {
            **post,
            "id": "post-" + slugify(post["url"].removesuffix(".html")),
            "title": sentence_case(post["title"]),
            "content": fix_links(post["content"]),
        }
        for post in posts
    ]
    chat = {**page.metadata, "about": fix_links(render_markdown(page.content))}
    return env.get_template("chat.html").render(
        site=site, chat=chat, sections=sections, posts=chat_posts
    )


def write_page(name, html):
    path = os.path.join(OUTPUT_DIR, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)


def build():
    site = load_site()
    posts = load_posts()

    # Start clean so deleted posts don't linger
    shutil.rmtree(OUTPUT_DIR, ignore_errors=True)
    shutil.copytree(
        STATIC_DIR,
        os.path.join(OUTPUT_DIR, STATIC_DIR),
        ignore=shutil.ignore_patterns(".DS_Store"),
    )

    post_template = env.get_template("post.html")
    for post in posts:
        write_page(post["url"], post_template.render(site=site, post=post))

    index_template = env.get_template("index.html")
    write_page("index.html", index_template.render(site=site, posts=posts))
    write_page("chat/index.html", render_chat(site, posts))

    print(f"Build complete! Generated {len(posts)} posts.")


if __name__ == "__main__":
    build()
