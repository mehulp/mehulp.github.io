"""Tests for tools/new.py (start a page in drafts/ from a template, publish it into content/) and the field-name check.

Run from the repo root:  python3 -m pytest -q
"""
from pathlib import Path
import re
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import build  # noqa: E402
import new  # noqa: E402

TODAY = "2026-12-24"


def make(tmp_path, kind, title, **kw):
    return new.create(tmp_path, kind, title, today=TODAY, **kw)


def meta_of(path):
    return build.split_front_matter(path.read_text(encoding="utf-8"))[0]


# ---------- new: the template ----------

@pytest.mark.parametrize("kind, section", [("blog", "blog"), ("journal", "journal"), ("project", "projects"), ("projects", "projects")])
def test_a_new_page_lands_in_drafts_with_every_field_spelled_right(tmp_path, kind, section):
    path = make(tmp_path, kind, "Keyword matching vs embeddings")
    assert path == tmp_path / "drafts" / section / "keyword-matching-vs-embeddings.md"
    meta = meta_of(path)
    assert meta["title"] == "Keyword matching vs embeddings" and meta["section"] == section and str(meta["date"]) == TODAY
    assert meta["tags"] == [] and meta["visibility"] == "draft" and meta["summary"] is None
    assert set(meta) <= build.KNOWN_FIELDS                       # nothing the build would flag as a typo
    assert b"\r" not in path.read_bytes()                        # LF line endings


def test_a_project_template_lists_the_card_fields_switched_off(tmp_path):
    text = make(tmp_path, "project", "My app").read_text()
    for field in ("status", "live_url", "repo_url", "home"):
        assert f"# {field}:" in text
    assert "home" not in meta_of(tmp_path / "drafts" / "projects" / "my-app.md")   # commented out, so not featured by accident


@pytest.mark.parametrize("title", ["Notes: part 2", "#1 lesson", "yes", "2026", 'He said "ship it"'])
def test_awkward_titles_are_quoted_so_they_read_back_exactly(tmp_path, title):
    path = make(tmp_path, "journal", title, slug="t")
    assert meta_of(path)["title"] == title


def test_new_never_overwrites_a_draft_or_a_published_page(tmp_path):
    make(tmp_path, "blog", "Same title")
    with pytest.raises(ValueError, match="already exists"):
        make(tmp_path, "blog", "Same title")
    (tmp_path / "content" / "journal").mkdir(parents=True)
    (tmp_path / "content" / "journal" / "taken.md").write_text("---\n---\n")
    with pytest.raises(ValueError, match="content/journal/taken.md already exists"):
        make(tmp_path, "journal", "Taken")


def test_new_refuses_an_unknown_section_and_a_title_with_no_usable_name(tmp_path):
    with pytest.raises(ValueError, match="is not one of"):
        make(tmp_path, "blgo", "Typo")
    with pytest.raises(ValueError, match="--slug"):
        make(tmp_path, "blog", "पीक निर्णय")
    assert make(tmp_path, "blog", "पीक निर्णय", slug="pik-nirnay").name == "pik-nirnay.md"


# ---------- publish ----------

def fill(path, summary="One line.", tags="[ai]"):
    text = path.read_text().replace("tags: []", f"tags: {tags}")
    text = text.replace("summary:", f"summary: {summary}", 1) if summary else text
    path.write_text(text + "The body.\n")


def test_publish_moves_the_draft_into_content_and_makes_it_public(tmp_path):
    draft = make(tmp_path, "blog", "Ready post")
    fill(draft)
    [target] = new.publish(tmp_path, draft)
    assert target == tmp_path / "content" / "blog" / "ready-post.md" and not draft.exists()
    meta = meta_of(target)
    assert meta["visibility"] == "public" and meta["summary"] == "One line." and "The body." in target.read_text()


def test_publish_refuses_a_page_the_build_would_refuse_and_leaves_the_draft_alone(tmp_path):
    draft = make(tmp_path, "project", "No summary yet")
    before = draft.read_text()
    with pytest.raises(ValueError, match="(?s)not published.*missing summary"):
        new.publish(tmp_path, draft)
    assert draft.read_text() == before and not (tmp_path / "content" / "projects" / "no-summary-yet.md").exists()


def test_publish_refuses_a_file_outside_drafts_or_an_existing_target(tmp_path):
    outside = tmp_path / "content" / "blog" / "x.md"
    outside.parent.mkdir(parents=True)
    outside.write_text("---\nvisibility: draft\n---\n")
    with pytest.raises(ValueError, match="drafts/<section>/"):
        new.publish(tmp_path, outside)
    draft = make(tmp_path, "blog", "Clash", slug="clash")
    fill(draft)
    (tmp_path / "content" / "blog" / "clash.md").write_text("---\n---\n")
    with pytest.raises(ValueError, match="would overwrite"):
        new.publish(tmp_path, draft)
    assert draft.exists()


def featured_draft(tmp_path, title, number):
    p = make(tmp_path, "project", title)
    fill(p)
    p.write_text(p.read_text().replace("# home: 5", f"home: {number}"))
    return p


def test_home_cards_publish_together_and_an_odd_count_is_refused(tmp_path):
    four = [featured_draft(tmp_path, f"P{i}", i + 1) for i in range(4)]
    assert len(new.publish(tmp_path, four)) == 4                 # checked together: 4 is fine
    fifth = featured_draft(tmp_path, "Fifth", 5)
    with pytest.raises(ValueError, match="(?s)Home needs 4 or 6.*publish both new cards in one command"):
        new.publish(tmp_path, fifth)
    assert fifth.exists()
    sixth = featured_draft(tmp_path, "Sixth", 6)
    assert len(new.publish(tmp_path, [fifth, sixth])) == 2       # 4 -> 6 in one go


def test_one_bad_draft_stops_the_whole_publish(tmp_path):
    good = make(tmp_path, "blog", "Good")
    fill(good)
    bad = make(tmp_path, "project", "Bad")                       # a project with no summary
    with pytest.raises(ValueError, match="every draft is unchanged"):
        new.publish(tmp_path, [good, bad])
    assert good.exists() and bad.exists() and not (tmp_path / "content" / "blog" / "good.md").exists()


@pytest.mark.parametrize("change, expect", [
    (("visibility: draft", "visibility: draft\nHome: 2"), "`Home:` looks like `home:`"),
    (("section: journal", "section: blog"), "section is 'blog' but the file is in drafts/journal/"),
])
def test_publish_refuses_a_misspelled_field_or_a_section_that_does_not_match_the_folder(tmp_path, change, expect):
    draft = make(tmp_path, "journal", "Careful")
    fill(draft)
    draft.write_text(draft.read_text().replace(*change))
    with pytest.raises(ValueError, match=re.escape(expect)):
        new.publish(tmp_path, draft)
    assert draft.exists() and not (tmp_path / "content" / "journal" / "careful.md").exists()


# ---------- preview a file from drafts/ ----------

def test_a_draft_file_can_be_previewed_without_being_published(tmp_path):
    (tmp_path / "content").mkdir()
    draft = make(tmp_path, "blog", "Secret draft")
    fill(draft)
    kept, _ = build.build(tmp_path / "content", tmp_path / "preview", draft_files=[draft])
    assert kept == ["blog/secret-draft"] and "The body." in (tmp_path / "preview" / "pages-data.js").read_text()
    kept, _ = build.build(tmp_path / "content", tmp_path / "out")
    assert kept == []                                            # a normal build never sees drafts/


# ---------- the field-name check ----------

@pytest.mark.parametrize("line, expect", [
    ("Home: 2", "`Home:` looks like `home:`"),
    ("hone: 2", "`hone:` looks like `home:`"),
    ("live-url: https://x.y", "`live-url:` looks like `live_url:`"),
    ("Summary: s2", "`Summary:` looks like `summary:`"),
    ("colour: blue", "`colour:` is not a field the build reads"),
])
def test_a_misspelled_or_unknown_field_name_warns(tmp_path, line, expect):
    from test_validation import write_page, run
    write_page(tmp_path, "blog/x", extra=line + "\n")
    err, warnings, *_ = run(tmp_path, tmp_path)
    assert err is None and any("content/blog/x.md" in w and expect in w for w in warnings)


def test_the_real_content_has_no_misspelled_field_names(tmp_path):
    from test_validation import run
    _, warnings, *_ = run(build.ROOT / "content", tmp_path)
    assert not [w for w in warnings if "Field names are lowercase" in w or "is not a field the build reads" in w]
