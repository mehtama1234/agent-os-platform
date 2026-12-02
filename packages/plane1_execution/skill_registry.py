from pathlib import Path

import yaml

from packages.core.schemas import Skill as SkillMetadata


def discover(root: Path) -> dict[str, SkillMetadata]:
    skills = {}
    for path in sorted(root.glob("*/SKILL.md")):
        header, metadata, body = path.read_text(encoding="utf-8").split("---", 2)
        if header.strip():
            raise ValueError("Expected YAML frontmatter")
        skill = SkillMetadata(
            slug=path.parent.name,
            body_markdown=body.strip(),
            **yaml.safe_load(metadata),
        )
        skills[skill.slug] = skill
    return skills


def invoke_skill(catalog, slug):
    return {"role": "tool", "content": catalog[slug].body_markdown}
