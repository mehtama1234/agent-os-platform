from pathlib import Path
import re

import yaml

from packages.core.schemas import Skill as SkillMetadata
from packages.plane1_execution.tool_dispatch import digest


def catalog_key(policy):
    return "skill-catalog-" + digest(
        [getattr(policy, "provider", "mock"), policy.model_id]
    )


def parse_skill(slug, source):
    header, metadata, body = re.split(r"(?m)^---[ \t]*\r?$", source, maxsplit=2)
    if header.strip():
        raise ValueError("Expected YAML frontmatter")
    return SkillMetadata(
        slug=slug, body_markdown=body.strip(), **yaml.safe_load(metadata)
    )


def skill_markdown(skill):
    metadata = skill.model_dump(exclude={"slug", "body_markdown"})
    return (
        "---\n"
        + yaml.safe_dump(metadata, sort_keys=False, allow_unicode=True)
        + "---\n"
        + skill.body_markdown
        + "\n"
    )


def fingerprint(skill):
    return digest(skill.model_dump())


def discover(root: Path) -> dict[str, SkillMetadata]:
    skills = {}
    for path in sorted(root.glob("*/SKILL.md")):
        skill = parse_skill(path.parent.name, path.read_text(encoding="utf-8"))
        skills[skill.slug] = skill
    return skills


async def tenant_catalog(journal, tenant, root, policy):
    catalog = discover(root)
    row = await journal.load(tenant, catalog_key(policy))
    releases = row[1] if row else {}
    for slug, release in releases.items():
        if slug in catalog:
            catalog[slug] = parse_skill(slug, release["markdown"])
    return catalog, releases, row[0] if row else None


def invoke_skill(catalog, slug):
    return {"role": "tool", "content": catalog[slug].body_markdown}
