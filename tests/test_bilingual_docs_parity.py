"""Bilingual DE/EN documentation parity and link integrity tests."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

BILINGUAL_PAIRS: tuple[tuple[str, str], ...] = (
    ("README.md", "README_de.md"),
    ("PROTOCOL.md", "PROTOCOL_de.md"),
    ("SKILL.md", "SKILL_de.md"),
    ("docs/adapting-your-agents.md", "docs/adapting-your-agents_de.md"),
    ("docs/agent-tunnel_en.md", "docs/agent-tunnel.md"),
    ("docs/communications-protocols-skill_en.md", "docs/communications-protocols-skill.md"),
    ("docs/conflict-copy-reconciler.md", "docs/conflict-copy-reconciler_de.md"),
    ("docs/installer-handoff.md", "docs/installer-handoff_de.md"),
    ("docs/instance-manager.md", "docs/instance-manager_de.md"),
    ("docs/rulefile-mirror.md", "docs/rulefile-mirror_de.md"),
    ("docs/ticket-route-intent-adapter.md", "docs/ticket-route-intent-adapter_de.md"),
    ("docs/trusted-peer-path-registry.md", "docs/trusted-peer-path-registry_de.md"),
    ("docs/trusted-peer-sftp-executor.md", "docs/trusted-peer-sftp-executor_de.md"),
)

FRONTMATTER_DOCS: tuple[str, ...] = (
    "SKILL.md",
    "SKILL_de.md",
    "docs/communications-protocols-skill.md",
    "docs/communications-protocols-skill_en.md",
)

_HTTP_LINK_MD = re.compile(r"\]\((https?://[^\s)]+)\)")
_HTTP_LINK_HTML = re.compile(
    r"""<(?:a\s[^>]*?href|img\s[^>]*?src)\s*=\s*["'](https?://[^"']+)["']""",
    re.IGNORECASE,
)
_REL_LINK_MD = re.compile(r"\]\((?!https?://|mailto:|#)([^\s)#]+)(?:#[^\s)]*)?\)")
_BADGE_HOSTS = ("img.shields.io", "shields.io")


def _strip_fenced_code(text: str) -> str:
    out: list[str] = []
    in_code = False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            in_code = not in_code
            continue
        if not in_code:
            out.append(line)
    return "\n".join(out)


def _heading_levels(text: str) -> list[int]:
    levels: list[int] = []
    for line in _strip_fenced_code(text).splitlines():
        if line.startswith("#"):
            levels.append(len(line) - len(line.lstrip("#")))
    return levels


def _non_badge_external_links(text: str) -> set[str]:
    links = set(_HTTP_LINK_MD.findall(text)) | set(_HTTP_LINK_HTML.findall(text))
    return {u for u in links if not any(h in u for h in _BADGE_HOSTS)}


class BilingualDocsParityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parent.parent

    def test_all_bilingual_pairs_exist_and_are_clean_utf8(self) -> None:
        for en_rel, de_rel in BILINGUAL_PAIRS:
            for rel in (en_rel, de_rel):
                path = self.root / rel
                self.assertTrue(path.is_file(), f"Missing bilingual document: {rel}")
                text = path.read_text(encoding="utf-8")
                self.assertNotIn("\x00", text, f"NUL byte in {rel}")
                self.assertNotIn("\ufffd", text, f"Replacement character U+FFFD in {rel}")
                self.assertGreater(len(text.strip()), 200, f"Stub content in {rel}")

    def test_reciprocal_language_switchers(self) -> None:
        for en_rel, de_rel in BILINGUAL_PAIRS:
            en_path = self.root / en_rel
            de_path = self.root / de_rel
            en_text = en_path.read_text(encoding="utf-8")
            de_text = de_path.read_text(encoding="utf-8")

            expected_switcher = f"[English]({en_path.name}) | [Deutsch]({de_path.name})"
            self.assertIn(expected_switcher, en_text, f"Missing switcher '{expected_switcher}' in {en_rel}")
            self.assertIn(expected_switcher, de_text, f"Missing switcher '{expected_switcher}' in {de_rel}")

    def test_yaml_frontmatter_preserved_on_line_one(self) -> None:
        for rel in FRONTMATTER_DOCS:
            text = (self.root / rel).read_text(encoding="utf-8")
            lines = text.splitlines()
            self.assertGreater(len(lines), 4, f"Too few lines in {rel}")
            self.assertEqual(lines[0].strip(), "---", f"{rel} must start with YAML frontmatter '---' on line 1")
            closing = [idx for idx, line in enumerate(lines[1:], start=1) if line.strip() == "---"]
            self.assertTrue(closing, f"{rel} missing closing YAML frontmatter '---'")
            fm_block = "\n".join(lines[1 : closing[0]])
            self.assertIn("name:", fm_block, f"{rel} frontmatter missing 'name:'")
            self.assertIn("description:", fm_block, f"{rel} frontmatter missing 'description:'")

    def test_readme_external_link_and_heading_level_parity(self) -> None:
        en_text = (self.root / "README.md").read_text(encoding="utf-8")
        de_text = (self.root / "README_de.md").read_text(encoding="utf-8")

        en_links = _non_badge_external_links(en_text)
        de_links = _non_badge_external_links(de_text)
        self.assertEqual(
            en_links,
            de_links,
            f"External link mismatch between README.md and README_de.md: "
            f"only EN={sorted(en_links - de_links)}, only DE={sorted(de_links - en_links)}",
        )
        self.assertEqual(
            _heading_levels(en_text),
            _heading_levels(de_text),
            "Heading hierarchy mismatch between README.md and README_de.md",
        )

    def test_companion_docs_heading_and_external_link_parity(self) -> None:
        for en_rel, de_rel in BILINGUAL_PAIRS:
            en_text = (self.root / en_rel).read_text(encoding="utf-8")
            de_text = (self.root / de_rel).read_text(encoding="utf-8")
            self.assertEqual(
                _heading_levels(en_text),
                _heading_levels(de_text),
                f"Heading hierarchy mismatch between {en_rel} and {de_rel}",
            )
            self.assertEqual(
                _non_badge_external_links(en_text),
                _non_badge_external_links(de_text),
                f"External link mismatch between {en_rel} and {de_rel}",
            )

    def test_german_docs_use_real_umlauts_and_valid_relative_links(self) -> None:
        for en_rel, de_rel in BILINGUAL_PAIRS:
            de_text = (self.root / de_rel).read_text(encoding="utf-8")
            self.assertTrue(
                any(ch in de_text for ch in "äöüÄÖÜß"),
                f"Expected real German umlauts in {de_rel}",
            )
            for rel in (en_rel, de_rel):
                doc_path = self.root / rel
                prose = _strip_fenced_code(doc_path.read_text(encoding="utf-8"))
                for target in _REL_LINK_MD.findall(prose):
                    resolved = (doc_path.parent / target).resolve()
                    self.assertTrue(
                        resolved.exists(),
                        f"Broken relative link '{target}' in {rel} (resolved to {resolved})",
                    )


if __name__ == "__main__":
    unittest.main()
