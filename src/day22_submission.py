"""Read the individual report structure for either Day 22 track."""

from collections.abc import Iterator
from pathlib import Path
import re


REPORT_NAME = re.compile(r"[A-Za-z0-9]+_[A-Za-z][A-Za-z0-9]*\.md")
REPORT_TEMPLATE_NAMES = {"robot_template.md", "av_template.md"}


def find_report(repo_root: Path, explicit: Path | None = None) -> Path:
    if explicit is not None:
        if not explicit.is_file():
            raise ValueError(f"Không tìm thấy tệp báo cáo {explicit}")
        return explicit

    folder = repo_root / "report" / "individual"
    reports = sorted(
        path for path in folder.glob("*.md")
        if path.is_file() and path.name not in REPORT_TEMPLATE_NAMES
    )
    if len(reports) != 1:
        raise ValueError(
            f"Cần đúng một báo cáo tại report/individual/MSSV_HoTen.md, hiện có {len(reports)} tệp báo cáo"
        )
    report = reports[0]
    if not REPORT_NAME.fullmatch(report.name) or report.name == "MSSV_HoTen.md":
        raise ValueError(f"Tên báo cáo {report.name} phải dùng mẫu MSSV_HoTen.md với thông tin của bạn")
    return report


def numbered_report_sections(report: str) -> Iterator[tuple[str, str]]:
    """Read top-level question numbers and their Markdown section bodies."""
    sections = re.split(r"^#{1,2}[ \t]+(.+)$", report, flags=re.MULTILINE)
    for title, body in zip(sections[1::2], sections[2::2]):
        question = re.match(r"(?:Câu[ \t]+|Q[ \t]*)?([1-9]\d*)(?=$|[ \t.):·–—-])", title, flags=re.IGNORECASE)
        if question:
            yield question[1], body
