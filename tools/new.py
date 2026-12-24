"""Start a new page from a template in the private drafts/ folder, and publish it into content/ when it is ready.

Run from the repo root:
    .venv/bin/python tools/new.py blog "Keyword matching vs embeddings"
    .venv/bin/python tools/new.py project "Vulnerability Release Gate"
    .venv/bin/python tools/new.py publish drafts/blog/keyword-matching-vs-embeddings.md
    .venv/bin/python tools/new.py publish drafts/projects/a.md drafts/projects/b.md   # checked together

drafts/ is ignored by git, so a draft never reaches GitHub. Publishing is one deliberate step: it checks the page with the
same rules as the build, sets visibility: public, and moves the file into content/<section>/. Nothing is committed.
"""
from pathlib import Path
import argparse
import datetime
import json
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402

ROOT = build.ROOT
SECTIONS = list(build.SECTION_TITLES)
ALIASES = {"project": "projects"}   # "new.py project X" reads more naturally than "projects"


def slugify(title):
    """Keyword matching vs embeddings -> keyword-matching-vs-embeddings. Letters and digits only, joined by hyphens."""
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")


def template(section, title, today):
    """The front matter for a new page, with every field name spelled the way the build reads it."""
    summary_note = "optional here" if section in build.SUMMARY_OPTIONAL_IN else "required before publishing"
    lines = [
        "---",
        f"title: {quote(title)}",
        f"section: {section}",
        f"date: {today}",
        "tags: []",
        "visibility: draft",
        f"summary:          # one sentence for cards and lists ({summary_note})",
    ]
    if section == "projects":
        lines += [
            "# Optional project-card fields: delete the # to switch one on.",
            "# status: Live App",
            "# live_url: https://",
            "# repo_url: https://",
            f"# {build.HOME_FIELD}: 5          # a card on Home, in this place; Home needs 4 or 6 of them",
        ]
    lines += ["---", "", ""]
    return "\n".join(lines)


def quote(text):
    """Quote a title for YAML when it would otherwise be misread (a colon, a leading symbol, yes/no, a number...)."""
    try:
        reads_back = build.yaml.safe_load(f"x: {text}") == {"x": text}
    except build.yaml.YAMLError:
        reads_back = False
    return text if reads_back else json.dumps(text, ensure_ascii=False)   # a JSON string is also a valid YAML string


def create(root, section, title, slug=None, today=None):
    """Write drafts/<section>/<slug>.md from the template. Return its path. Never overwrites."""
    section = ALIASES.get(section, section)
    if section not in SECTIONS:
        raise ValueError(f"section {section!r} is not one of: {', '.join(SECTIONS)} (or 'project').")
    if not title.strip():
        raise ValueError("give the page a title, in quotes.")
    slug = slug or slugify(title)
    if not slug or slug != slugify(slug):
        raise ValueError(f"cannot make a file name from {title!r}. Pass one with --slug, like  --slug my-post  (lowercase, hyphens).")
    draft = root / "drafts" / section / f"{slug}.md"
    published = root / "content" / section / f"{slug}.md"
    for path in (draft, published):
        if path.exists():
            raise ValueError(f"{path.relative_to(root)} already exists. Pick another title or pass --slug.")
    draft.parent.mkdir(parents=True, exist_ok=True)
    draft.write_text(template(section, title, today or datetime.date.today().isoformat()), encoding="utf-8", newline="\n")
    return draft


def publish(root, paths):
    """Check drafts with the build's rules, set visibility: public, and move them to content/<section>/. Return the new paths.

    Several drafts are checked together, so two new Home cards (going from 4 to 6) can be published in one go.
    If any problem is found, nothing is moved and every draft is left as it was.
    """
    paths = [paths] if isinstance(paths, (str, Path)) else list(paths)
    drafts = (root / "drafts").resolve()
    ready = []   # (draft path, target path, page id, new text)
    for path in (Path(p).resolve() for p in paths):
        if path.parent.parent != drafts or path.suffix != ".md" or path.parent.name not in SECTIONS:
            raise ValueError(f"publish takes files in drafts/<section>/, like drafts/blog/my-post.md (found {path}).")
        if not path.is_file():
            raise ValueError(f"no such draft file: {path}")
        target = root / "content" / path.parent.name / path.name
        if target.exists():
            raise ValueError(f"{target.relative_to(root)} already exists, so publishing would overwrite it. Rename the draft first.")
        text = path.read_text(encoding="utf-8")
        head, sep, rest = text.partition("\n---")   # the front matter is everything up to the second ---
        if not text.startswith("---") or not sep or not re.search(r"^visibility:.*$", head, flags=re.M):
            raise ValueError(f"{path.name} needs front matter with a visibility: line, like the template from new.py.")
        text = re.sub(r"^visibility:.*$", "visibility: public", head, count=1, flags=re.M) + sep + rest
        ready.append((path, target, f"{path.parent.name}/{path.stem}", text))
    ids = {page_id for *_, page_id, _ in ready}
    if len(ids) < len(ready):
        raise ValueError("two of these drafts would get the same name in content/. Rename one.")
    pages = [p for p in build.read_pages(root / "content") if p["id"] not in ids] + [build.page_from_text(t, i) for *_, i, t in ready]
    errors, warnings = build.validate_content(pages, {p["id"] for p in pages if build.is_public(p)})
    for page in pages[-len(ready):]:
        path = f"content/{page['id']}.md"
        folder = page["id"].split("/")[0]
        if page.get("section") != folder:   # the build accepts this, but the page would sit in one folder and show in another section
            errors.append(f"{path}: section is {page.get('section')!r} but the file is in drafts/{folder}/. Make them match.")
        # A misspelled field is only a warning in the build (it is ignored), but publishing is the moment to fix it.
        errors += [w for w in warnings if w.startswith(path + ":") and ("Field names are lowercase" in w or "is not a field the build reads" in w)]
    if errors:
        hint = ("\nTo go from 4 to 6 Home cards, publish both new cards in one command." if any("Home needs" in e for e in errors) else "")
        raise ValueError("not published, every draft is unchanged:\n"
                         + build.format_report(errors).replace(" (nothing was built)", "") + hint)
    for path, target, _, text in ready:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="\n")
        path.unlink()   # a move: the page now lives in content/ only
    return [target for _, target, _, _ in ready]


def main(argv=None):
    parser = argparse.ArgumentParser(description="Start a page in drafts/ from a template, or publish a draft into content/.",
                                     epilog='examples:  new.py blog "My title"   new.py project "My app"   new.py publish drafts/blog/my-title.md')
    parser.add_argument("kind", help=f"{', '.join(SECTIONS)} (or project) to start a page; publish to publish one")
    parser.add_argument("text", nargs="+", help="the title in quotes, or for publish one or more draft files")
    parser.add_argument("--slug", help="file name to use instead of one made from the title (lowercase, hyphens)")
    args = parser.parse_args(argv)
    try:
        if args.kind == "publish":
            for target in publish(ROOT, args.text):
                print(f"Published: {target.relative_to(ROOT)} (visibility: public).")
            print("Nothing is committed.")
            print("Next: .venv/bin/python tools/build.py, check it on the local site, then commit and push.")
        else:
            draft = create(ROOT, args.kind, " ".join(args.text), slug=args.slug)
            rel = draft.relative_to(ROOT)
            print(f"Created {rel} (private: drafts/ is ignored by git).")
            print(f"Preview: .venv/bin/python tools/build.py --draft {rel}")
            print(f"Publish: .venv/bin/python tools/new.py publish {rel}")
    except ValueError as err:
        print(f"Stopped: {err}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
