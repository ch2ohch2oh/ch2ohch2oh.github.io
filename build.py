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
MARKDOWN_EXTENSIONS = ["fenced_code", "codehilite"]
MARKDOWN_EXTENSION_CONFIGS = {"codehilite": {"css_class": "code", "guess_lang": False}}

# Setup Jinja2 environment
env = Environment(loader=FileSystemLoader(TEMPLATES_DIR))


def render_markdown(text):
    return markdown.markdown(
        text, extensions=MARKDOWN_EXTENSIONS, extension_configs=MARKDOWN_EXTENSION_CONFIGS
    )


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


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def sentence_case(text):
    return text[:1].upper() + text[1:]


def load_site():
    """Load index.md: text before the first "##" is the about chat, each "##" is its own chat."""
    page = frontmatter.load(os.path.join(CONTENT_DIR, "index.md"))
    about, *rest = re.split(r"<h2>(.*?)</h2>", render_markdown(page.content))
    sections = []
    for heading, content in zip(rest[::2], rest[1::2]):
        section_id = slugify(heading)
        title = sentence_case(heading)
        sections.append(
            {
                "id": section_id,
                "title": title,
                "question": page["questions"].get(section_id, f"Tell me about {title}"),
                "opener": page["openers"].get(section_id),
                "hint": page["hints"].get(section_id, heading),
                "content": content,
            }
        )
    return {**page.metadata, "about": about, "sections": sections}


def load_posts():
    posts = []
    for file_path in sorted(glob.glob(os.path.join(CONTENT_DIR, "posts", "*.md"))):
        post = frontmatter.load(file_path)
        slug = os.path.splitext(os.path.basename(file_path))[0]
        posts.append(
            {
                "id": f"post-{slugify(slug)}",
                "title": sentence_case(post.get("title", "Untitled")),
                "date": parse_date(post.get("date"), file_path),
                "content": render_markdown(post.content),
                "url": f"{slug}.html",
            }
        )

    # Newest first, undated posts last
    posts.sort(key=lambda post: post["date"] or date.min, reverse=True)
    return posts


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

    index_template = env.get_template("index.html")
    write_page("index.html", index_template.render(site=site, posts=posts))

    # Posts used to be separate pages, and the chat used to live at /chat/
    redirect_template = env.get_template("redirect.html")
    for post in posts:
        write_page(
            post["url"],
            redirect_template.render(title=post["title"], target=f"./#{post['id']}"),
        )
    write_page("chat/index.html", redirect_template.render(title=site["title"], target="../"))

    print(f"Build complete! Generated {len(posts)} posts.")


if __name__ == "__main__":
    build()
