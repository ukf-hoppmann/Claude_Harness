import re
import unittest

from helpers import REPO_ROOT

SKILL = REPO_ROOT / "plugin" / "skills" / "todo"
# Tools the rule for creating an item names.
TOOLS = [
    "mindmap_get_tree",
    "mindmap_create_item_at_node",
    "mindmap_assign_item",
    "mindmap_create_node",
    "backlog_create_item",
]
# Tools that only appear in the table of api.md, with their "When" column.
MORE_TOOLS = {
    "mindmap_get_item_node": "free",
    "mindmap_update_node": "yes",
    "mindmap_move_node": "yes",
    "mindmap_unassign_item": "asked",
    "mindmap_move_node_to_map": "asked",
    "mindmap_transfer_node_to_map": "asked",
    "mindmap_remove_node_from_map": "asked",
    "mindmap_delete_node": "asked",
    "mindmap_restore_and_move_node": "asked",
}


def table_rows(api):
    """Map each tool named in the topic tree table to its row."""
    section = api[api.index("## Topic tree (MCP tools of the viewer)"):api.index("## Errors")]
    rows = {}
    for line in section.splitlines():
        if line.startswith("| `"):
            first = line.split("|")[1]
            for tool in re.findall(r"`((?:mindmap|backlog)_\w+)`", first):
                rows[tool] = line
    return rows


class TopicTreeRuleTest(unittest.TestCase):
    def setUp(self):
        self.skill = (SKILL / "SKILL.md").read_text()
        self.api = (SKILL / "api.md").read_text()

    def test_every_tool_is_named_in_the_rule_and_in_the_table(self):
        rows = table_rows(self.api)
        for tool in TOOLS:
            with self.subTest(tool=tool):
                self.assertIn(f"`{tool}`", self.skill)
                self.assertIn(tool, rows)

    def test_table_names_all_viewer_tools_with_their_authority(self):
        rows = table_rows(self.api)
        self.assertEqual(set(rows), set(TOOLS) | set(MORE_TOOLS))
        for tool, when in MORE_TOOLS.items():
            with self.subTest(tool=tool):
                self.assertTrue(rows[tool].split("|")[-2].strip().startswith(when), rows[tool])

    def test_rule_needs_the_owners_yes_for_a_top_level_node(self):
        self.assertIn("only after the owner's yes", self.skill)
        flat = " ".join(self.skill.split())
        self.assertIn("create a subnode below an existing node (never at the top level", flat)
        self.assertIn("free below an existing node; yes at the top level", self.api)

    def test_skill_has_the_topic_tree_section(self):
        for heading in ("## Topic tree (mindmap)", "### Grouping", "### Authority",
                        "### Creating an item", "### Mindmap ordnen"):
            with self.subTest(heading=heading):
                self.assertIn(heading, self.skill)
        self.assertIn("#topic-tree-mindmap", self.skill)

    def test_grouping_is_by_working_context_not_epic(self):
        section = self.skill[self.skill.index("### Grouping"):self.skill.index("### Authority")]
        self.assertIn("at least 2 items", section)
        self.assertIn("geerbt", section)
        self.assertIn("do not decide", section)

    def test_destructive_changes_only_on_explicit_request(self):
        section = self.skill[self.skill.index("### Authority"):self.skill.index("### Creating an item")]
        self.assertIn("Only when the owner explicitly asks", section)
        for text in ("deleting", "mark", "another map"):
            with self.subTest(text=text):
                self.assertIn(text, section.split("Only when the owner explicitly asks")[1])

    def test_ordering_needs_one_yes_and_excludes_deleting(self):
        section = self.skill[self.skill.index("### Mindmap ordnen"):self.skill.index("## Memos")]
        self.assertIn("before and after", section)
        self.assertIn("After the owner's yes", section)
        self.assertIn("Deleting, marks, and other maps stay excluded", section)
        for tool in ("mindmap_update_node", "mindmap_move_node", "mindmap_assign_item"):
            with self.subTest(tool=tool):
                self.assertIn(f"`{tool}`", section)

    def test_file_mode_has_its_own_rule(self):
        self.assertNotIn("does not apply yet", self.skill)
        self.assertIn("Files mode, creating an item", self.skill)
        self.assertIn("mindmap/project.md", self.skill)
        self.assertIn("do not create it", self.skill)

    def test_format_describes_the_mindmap_files_and_rules(self):
        fmt = (SKILL / "format.md").read_text()
        self.assertIn("## Mindmap (files mode)", fmt)
        for text in ("mindmap/project.md", "new-<shortname>", "Delete nothing", "# NEW", "Items:", "Memos:"):
            with self.subTest(text=text):
                self.assertIn(text, fmt)

    def test_link_target_exists(self):
        self.assertIn("## Topic tree (MCP tools of the viewer)", self.api)
        self.assertIn("api.md#topic-tree-mcp-tools-of-the-viewer", self.skill)


if __name__ == "__main__":
    unittest.main()
