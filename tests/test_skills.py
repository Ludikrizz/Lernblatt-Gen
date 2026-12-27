"""Skills und Rollen liegen nur in .agents/, AGENTS.md führt jeden Agenten dorthin."""

import re
from pathlib import Path

import pytest

WURZEL = Path(__file__).resolve().parents[1]
SKILLS = sorted(p.parent.name for p in WURZEL.glob(".agents/skills/*/SKILL.md"))


def _tabelle(kopf):
    """Namen in der ersten Spalte der Tabelle mit diesem Kopf in AGENTS.md."""
    text = (WURZEL / "AGENTS.md").read_text(encoding="utf-8")
    tabelle = text.split(f"\n| {kopf} |")[1].split("\n\n")[0]
    return sorted(re.findall(r"^\| `([\w-]+)` \|", tabelle, re.M))


def test_agents_md_lists_every_skill_and_role():
    assert "lernblatt" in SKILLS
    assert _tabelle("Skill") == SKILLS
    assert _tabelle("Rolle") == sorted(p.stem for p in WURZEL.glob(".agents/agents/*.md"))


@pytest.mark.parametrize("name", SKILLS)
def test_skill_header_follows_the_standard(name):
    text = (WURZEL / ".agents/skills" / name / "SKILL.md").read_text(encoding="utf-8")
    kopf = re.match(r"---\nname: (\S+)\ndescription: >-\n((?:  .+\n)+)---\n", text)
    assert kopf and kopf[1] == name
    assert len(" ".join(kopf[2].split())) <= 1024, "Grenze aus agentskills.io/specification"


def test_paths_into_agents_folder_exist():
    dateien = [WURZEL / "AGENTS.md", WURZEL / "README.md"]
    dateien += [*WURZEL.glob("docs/*.md"), *WURZEL.glob(".agents/**/*.md")]
    for datei in dateien:
        text = datei.read_text(encoding="utf-8")
        for pfad in re.findall(r"\.agents/[\w/-]+\.md", text):
            assert (WURZEL / pfad).is_file(), f"{datei.name}: {pfad}"
