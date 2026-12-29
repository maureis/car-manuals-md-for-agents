"""A manual whose chapters have no numbers and whose page references are PDF links."""

from collections import defaultdict

import build
from kb import check

NUM = {"num": 1, "title": "Controls", "slug": "1-controls"}
WIPERS = {"title": "Wipers", "slug": None, "page": 10, "split": False, "topics": [{"title": "Wipers", "slug": "wipers", "page": 10}]}
DOORS = {"title": "Doors", "slug": "doors", "page": 11, "split": True, "topics": [
    {"title": "Key", "slug": "key", "page": 11}, {"title": "Alarm", "slug": "alarm", "page": 11}]}
MANUAL = {"links": "pdf", "body": [30, 560], "last_page": 11, "parts": [{**NUM, "sections": [WIPERS, DOORS]}]}


class Page:
    def __init__(self, lines):
        self.lines = lines

    def get_links(self):
        return []

    def get_text(self, kind):
        return {"blocks": [{"lines": [{"bbox": (0, y, 0, y + 9), "spans": [{"text": t}]} for y, t in self.lines]}]}


def compare(tmp_path, wipers):
    pages = {10: [(10, "Controls"), (40, "Wipers"), (60, "Pull the le-"), (70, "ver."), (570, "10")],
             11: [(40, "Doors"), (60, "Key"), (70, "Press."), (80, "Alarm"), (90, "Beeps.")]}
    doc = [Page(pages.get(p, [])) for p in range(1, 12)]
    page = lambda body, n: f'---\ntitle: "x"\n---\n\n<a id="page-{n}"></a>\n\n{body}\n\n---\n'
    topics = {
        tmp_path / "1-controls/wipers.md": wipers or page("# Wipers\n\nPull the lever.", 10),
        tmp_path / "1-controls/doors/key.md": page("# Key\n\nPress.", 11),
        tmp_path / "1-controls/doors/alarm.md": page("# Alarm\n\nBeeps.", 11),
    }
    issues, stats = defaultdict(list), defaultdict(int)
    check._printed_lines(MANUAL, doc, tmp_path, topics, issues, stats)
    return dict(issues)


def test_a_chapter_is_a_file_or_a_folder():
    paths = [build.topic_path(*o) for o in build.topics_in_order(MANUAL)]
    assert paths == ["1-controls/wipers.md", "1-controls/doors/key.md", "1-controls/doors/alarm.md"]
    assert build.unnumbered(MANUAL) and build.part_pages(MANUAL, 1) == (10, 11)


def test_every_printed_line_is_compared(tmp_path):
    assert compare(tmp_path, "") == {}
    short = '---\ntitle: "x"\n---\n\n<a id="page-10"></a>\n\n# Wipers\n\nPull.\n\n---\n'
    assert set(compare(tmp_path, short)) == {"printed line not in the Markdown", "chapter text longer or shorter than printed"}
    assert compare(tmp_path, short.replace('title: "x"', 'title: "x"\nomitted_text: "10"')) == {}
