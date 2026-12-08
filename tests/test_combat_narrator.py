import textwrap
from pathlib import Path
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / "game"


def load_narrative_combat():
    """Run combat_narrator.rpy's init python block outside Ren'Py."""
    source = (GAME / "python" / "combat_narrator.rpy").read_text(encoding="utf-8")
    block = source.split("init python:\n", 1)[1]
    namespace = {
        "config": SimpleNamespace(gamedir=str(GAME)),
        "store": SimpleNamespace(),
    }
    exec(compile(textwrap.dedent(block), "combat_narrator.rpy", "exec"), namespace)
    return namespace["NarrativeCombat"], namespace


def test_glitter_vein_has_no_direct_shot_or_roll():
    NarrativeCombat, namespace = load_narrative_combat()
    combat = NarrativeCombat("act1_glitter_vein")
    assert combat.get_living_enemy_keys() == []
    namespace["_random"] = SimpleNamespace()  # An attempted roll would fail.
    result = combat.resolve_attack("avyanna", "strike", "claim_jumper_1")
    assert result["hit"] is False
    assert result["die_roll"] is None
    assert result["damage"] == 0
    assert combat.heat == combat.enemy_hp == {}
    assert combat.log == []
    assert not hasattr(namespace["store"], "last_skill_check")


def test_tutorial_strike_still_scores_a_live_target_and_skips_a_defeated_one():
    NarrativeCombat, namespace = load_narrative_combat()
    combat = NarrativeCombat("act1_tutorial")
    key = combat.get_living_enemy_keys()[0]
    before = combat.enemy_hp[key]
    namespace["_random"] = SimpleNamespace(randint=lambda low, high: 20)
    hit = combat.resolve_attack("avyanna", "strike", key)
    assert hit["crit"] and hit["hit"] and hit["damage"] > 0
    assert combat.enemy_hp[key] == before - hit["damage"]
    assert combat.heat["avyanna"] == 1
    assert namespace["store"].last_skill_check["die_roll"] == 20

    combat.enemy_hp[key] = 0
    ignored = combat.resolve_attack("avyanna", "strike", key)
    assert ignored["die_roll"] is None and ignored["damage"] == 0
    assert combat.heat["avyanna"] == 1
    assert combat.log == [hit]
