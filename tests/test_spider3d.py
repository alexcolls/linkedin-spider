"""Tests for the braille spider."""

from linkedin_spider.cli.spider3d import crawl, frame


def test_frame_is_a_braille_block():
    lines = frame(30, 8, yaw=0.3, step=0).plain.split("\n")

    assert len(lines) == 8
    assert all(len(line) == 30 for line in lines)
    assert all(c == " " or 0x2800 <= ord(c) <= 0x28FF for line in lines for c in line)
    assert any(c != " " for line in lines for c in line)


def test_frame_moves():
    still = frame(30, 8, yaw=0.3, step=0).plain

    assert frame(30, 8, yaw=0.3, step=1.5).plain != still  # its legs walk
    assert frame(30, 8, yaw=1.3, step=0).plain != still  # it turns


def test_thread_hangs_from_the_top():
    def top_row(thread):
        return frame(30, 8, yaw=0, step=0, drop=0.5, thread=thread).plain.split("\n")[0]

    assert top_row(thread=True).strip()
    assert not top_row(thread=False).strip()


def test_crawl_keeps_its_width():
    assert {len(crawl(t / 10, 16)) for t in range(200)} == {16}
