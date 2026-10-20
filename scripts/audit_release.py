#!/usr/bin/env python3
"""Fail a release that appears to contain private data or credentials."""

from __future__ import annotations

from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
SELF = Path(__file__).resolve()
TEXT_SUFFIXES = {".py", ".md", ".json", ".jsonl", ".patch", ".toml", ".txt", ".csv", ".html", ".css", ".js"}
PUBLIC_IMAGES = {
    "website/assets/zhejiang-university.png",
    "website/assets/taotian-group.png",
    "docs/figures/method_overview.png",
    "docs/figures/case_profile.png",
    "docs/figures/weighted_loss.png",
    "docs/figures/symptom_signal.png",
    "docs/figures/model_scores.png",
    "docs/figures/difficulty_by_requirements.png",
    "docs/figures/run_stability.png",
    "docs/figures/harness_diagnosis.png",
    "docs/figures/platform_trend_feb_aug.png",
    "docs/figures/platform_trend_feb_aug_mobile.png",
    "website/assets/method_overview.png",
    "website/assets/case_profile.png",
    "website/assets/weighted_loss.png",
    "website/assets/symptom_signal.png",
    "website/assets/model_scores.png",
    "website/assets/difficulty_by_requirements.png",
    "website/assets/run_stability.png",
    "website/assets/harness_diagnosis.png",
    "website/assets/platform_trend_feb_aug.png",
    "website/assets/platform_trend_feb_aug_mobile.png",
}
PUBLIC_LINK = re.compile(
    r"(?:https://(?:github\.com/TianqiLiu1/PACE-Bench(?:/[A-Za-z0-9_./-]+)?|"
    r"openreview\.net/profile\?id=~[A-Za-z0-9_]+|arxiv\.org/(?:abs|pdf)/2610\.26394|"
    r"tianqiliu1\.github\.io/PACE-Bench/)|"
    r"http://127\.0\.0\.1:8127/)(?=[\"})\s])"
)
CHINESE = re.compile(r"[\u3400-\u9fff]")
FORBIDDEN_FILE_SUFFIXES = {
    ".pem", ".p12", ".pfx", ".jks", ".keystore",
    ".zip", ".tar", ".gz", ".sqlite", ".db", ".parquet",
    ".pdf", ".docx", ".pptx",
}
FORBIDDEN_FILE_NAMES = {".env", ".env.local", ".netrc", "credentials"}

# Pieces are joined at runtime so the scanner does not match its own source.
BANNED = [
    re.compile("/" + "Users" + "/"),
    re.compile("/" + r"(?:home|tmp)/"),
    re.compile(r"(?:^|[\s\"'])~/\."),
    re.compile("https?" + r"://", re.I),
    re.compile("<" + r"INTERNAL_HOST>", re.I),
    re.compile("alibaba" + r"-inc\.com", re.I),
    re.compile("service" + r"-corp\.odps", re.I),
    re.compile("ODPS" + r"_ACCESS", re.I),
    re.compile("GITLAB" + r"_TOKEN", re.I),
    re.compile(r"\b" + "Ideal" + r"ab\b", re.I),
    re.compile(r"\b" + "One" + r"[-_ ]?Day\b", re.I),
    re.compile(r"\b" + "s" + r"[-_ ]?coder\b", re.I),
    re.compile(r"\b" + "Qoder" + r"\b", re.I),
    re.compile("evaluation" + r"_reports/", re.I),
    re.compile("_" + r"extract/", re.I),
    re.compile(r"\b(?:taobao|alibaba|vipshop|shengqianka)\b", re.I),
    re.compile(r"sqk[-_./]?dawn", re.I),
    re.compile(
        r"(?i)(api[_-]?key|access[_-]?key|secret|password|authorization|"
        r"bearer|private[_-]?token)\s*[:=]\s*['\"]?[A-Za-z0-9_./+\-]{12,}"
    ),
    re.compile(r"\b(?:AKIA|ASIA|LTAI)[A-Z0-9]{12,}\b"),
]


def main() -> None:
    findings: list[str] = []
    for name in ("real", "multisource"):
        if (ROOT / "examples" / name).exists():
            findings.append("unreviewed example directory is not public: examples/" + name)
    for path in ROOT.rglob("*"):
        if (
            not path.is_file()
            or path == SELF
            or "__pycache__" in path.parts
            or ".git" in path.parts
        ):
            continue
        relative = path.relative_to(ROOT)
        if (
            path.name in FORBIDDEN_FILE_NAMES
            or path.name.startswith(".env.")
            or path.suffix.lower() in FORBIDDEN_FILE_SUFFIXES
        ):
            findings.append(f"credential-like file is not allowed: {relative}")
            continue
        allowed_example = relative.parts[:2] in {
            ("tests", "fixtures"),
        }
        if path.suffix in {".patch", ".jsonl"} and not allowed_example:
            findings.append(f"raw-data-like file outside declared example: {relative}")
        if path.suffix.lower() == ".png":
            if str(relative) not in PUBLIC_IMAGES:
                findings.append(f"unreviewed image is not allowed: {relative}")
            continue
        if path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        text = PUBLIC_LINK.sub("PUBLIC_LINK", text)
        text = re.sub(r"Alibaba Taobao\s*\&(?:amp;)?\s*Tmall Group",
                      "PUBLIC_AFFILIATION", text, flags=re.I)
        if relative.parts[:2] in {("tests", "fixtures"), ("examples", "anonymized")} and CHINESE.search(text):
            findings.append(f"Chinese text remains in English data example: {relative}")
        for pattern in BANNED:
            if pattern.search(text):
                findings.append(f"private-pattern match in {relative}: {pattern.pattern}")
    if findings:
        raise SystemExit("Release audit failed:\n- " + "\n- ".join(findings))
    print("Release audit passed: no configured private-data pattern found.")


if __name__ == "__main__":
    main()
