from __future__ import annotations


import unittest
from datetime import date
from typing import Any

from update_readme import END, START, render, replace_section


def repo(name: str, language: str | None = "TypeScript", archived: bool = False) -> dict[str, Any]:
    return {
        "name": name,
        "url": f"https://github.com/toptech5419/{name}",
        "pushedAt": "2026-08-16T10:00:00Z",
        "isArchived": archived,
        "primaryLanguage": {"name": language} if language else None,
    }


def user(*repos: dict[str, Any]) -> dict[str, Any]:
    return {
        "contributionsCollection": {"contributionCalendar": {"totalContributions": 1030}},
        "repositories": {"nodes": list(repos)},
    }


class RenderTest(unittest.TestCase):
    def test_shows_contributions_projects_and_date(self) -> None:
        text = render(user(repo("shop")), date(2026, 12, 31))
        self.assertIn("1,030 contributions", text)
        self.assertIn("- [shop](https://github.com/toptech5419/shop), 16 August 2026", text)
        self.assertIn("Last update: 31 December 2026", text)

    def test_leaves_out_the_profile_repo_and_archived_projects(self) -> None:
        text = render(user(repo("toptech5419"), repo("old", archived=True), repo("shop")), date(2026, 1, 1))
        self.assertNotIn("[toptech5419]", text)
        self.assertNotIn("[old]", text)

    def test_leaves_out_projects_that_were_never_pushed(self) -> None:
        text = render(user({**repo("empty"), "pushedAt": None}, repo("shop")), date(2026, 1, 1))
        self.assertNotIn("[empty]", text)
        self.assertIn("[shop]", text)

    def test_lists_at_most_four_projects(self) -> None:
        text = render(user(*(repo(f"project-{number}") for number in range(6))), date(2026, 1, 1))
        self.assertEqual(text.count("- ["), 4)

    def test_ranks_languages_and_skips_markup_and_empty_repos(self) -> None:
        text = render(user(repo("a", "Python"), repo("b"), repo("c"), repo("d", "HTML"), repo("e", None)), date(2026, 1, 1))
        self.assertIn("public projects:** TypeScript, Python\n", text)

    def test_works_with_no_public_projects(self) -> None:
        text = render(user(), date(2026, 1, 1))
        self.assertNotIn("Recently updated", text)
        self.assertNotIn("Main languages", text)


class ReplaceSectionTest(unittest.TestCase):
    def test_changes_only_the_text_between_the_markers(self) -> None:
        result = replace_section(f"top\n{START}\nold\n{END}\nbottom\n", "new")
        self.assertEqual(result, f"top\n{START}\nnew\n{END}\nbottom\n")

    def test_fails_when_a_marker_is_missing_repeated_or_out_of_order(self) -> None:
        for readme in ("no markers", f"{START}{START}{END}", f"{END}\n{START}"):
            with self.subTest(readme=readme), self.assertRaises(ValueError):
                replace_section(readme, "new")


if __name__ == "__main__":
    unittest.main()
