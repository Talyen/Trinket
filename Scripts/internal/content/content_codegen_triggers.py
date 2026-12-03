#!/usr/bin/env python3
"""Trigger-family DSL validation and Swift generation."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from pathlib import Path
from types import MappingProxyType
import functools
import re

from .content_codegen_modifiers import (
    VALID_KEYWORDS,
    modifiers_swift,
    parse_modifier_tokens,
    parse_typed_bool,
    parse_typed_double,
    parse_typed_int,
)
from internal.cli import read_json
from internal.content.common import GENERATED_DIR, SWIFT_IDENTIFIER, located_tsv_rows, write_if_changed


TRIGGER_FAMILY_SCHEMA = Path(__file__).resolve().parent / "trigger_families" / "index.json"

# Type -> neutral default, conventional merge, permitted merges.
TRIGGER_TYPES = {
    "Int": ("0", "add", {"add", "max", "mul", "add_excess"}),
    "Double": ("0", "add", {"add", "max", "mul", "add_excess"}),
    "Bool": ("false", "or", {"or"}),
    "Keyword?": ("nil", "coalesce", {"coalesce"}),
    "[Int]": ("[]", "union", {"union"}),
}


@dataclass(frozen=True)
class TriggerField:
    name: str
    type: str
    merge: str
    default: str
    roll_order: str
    fixed_reason: str

    @property
    def roll_kind(self) -> str | None:
        if not self.roll_order:
            return None
        return {"Int": "int", "Double": "percent"}.get(self.type)


@functools.cache
def trigger_fields(index: Path = TRIGGER_FAMILY_SCHEMA) -> Mapping[str, TriggerField]:
    """Load once in generation order. Callers share the validated, immutable schema."""
    names = read_json(index)["families"]
    tables = sorted(path.name for path in index.parent.glob("*.tsv") if path.is_file())
    if not isinstance(names, list) or not all(isinstance(name, str) for name in names) or sorted(names) != tables:
        raise ValueError(f"{index}: list every trigger family TSV exactly once by basename")
    fields = {}
    orders = set()
    for filename in names:
        path = index.parent / filename
        for line, field in located_tsv_rows(path, TriggerField, min_columns=2):
            location = f"{path}:{line} ({field.name})"
            if not SWIFT_IDENTIFIER.fullmatch(field.name) or field.name in fields:
                raise ValueError(f"{location}: invalid or duplicate trigger field name")
            if field.type not in TRIGGER_TYPES:
                raise ValueError(f"{location}: unknown trigger type {field.type!r}")
            default, merge, allowed_merges = TRIGGER_TYPES[field.type]
            field = replace(field, default=field.default or default, merge=field.merge or merge)
            if field.merge not in allowed_merges:
                raise ValueError(f"{location}: invalid merge {field.merge!r} for {field.type}")
            if (field.type, field.default) != ("Keyword?", "nil"):
                literal = _validate_trigger_value(field.name, field.type, field.default, location)
                if literal != field.default:
                    raise ValueError(f"{location}: default must use a Swift literal")
            if field.fixed_reason and not field.fixed_reason.strip():
                raise ValueError(f"{location}: fixed_reason must explain the exclusion")
            if field.roll_order:
                if field.fixed_reason or not field.roll_kind:
                    raise ValueError(f"{location}: only numeric fields without a fixed_reason can roll")
                if not re.fullmatch(r"0|[1-9][0-9]*", field.roll_order) or field.roll_order in orders:
                    raise ValueError(f"{location}: roll_order must be a unique nonnegative integer")
                orders.add(field.roll_order)
            fields[field.name] = field
    return MappingProxyType(fields)


_TRIGGER_SIMPLE_MAP: dict[str, str] = {
    "on_cleanse_draw": "cleanseBonusDraw",
    "on_cleanse_self_heal": "cleanseSelfHeal",
    "on_cleanse_heal": "cleanseBonusHeal",
    "on_gain_gold_heal": "gainGoldBonusHealSelf",
    "dodge_chance_bonus": "dodgeChanceBonus",
    "passive_mitigation": "passiveMitigationFlat",
    "thorns_percent": "thornsPercent",
    "burn_decay_slow": "burnDecaySlowPercent",
    "on_bleed_apply_poison": "onBleedApplyPoison",
    "on_burn_apply_poison": "onBurnApplyPoison",
    "on_bleed_deal_burn_damage": "onBleedDealBurnDamage",
    "poison_decay_increase_chance": "poisonDecayIncreaseChance",
    "freeze_damage_while_burning": "freezeDamageWhileBurningBonus",
    "damage_while_target_frozen": "damageWhileTargetFrozenBonus",
    "damage_after_dodge": "damageAfterDodgeBonus",
    "on_block_broken_block": "blockBrokenBlockFlat",
    "companion_leech_share_percent": "companionLeechSharePercent",
    "block_on_deaths_door": "blockOnDeathsDoor",
    "on_spend_mana_block": "spendManaBlockFlat",
    "on_spend_mana_random_dot": "spendManaRandomDoTFlat",
    "on_holy_damage_block": "holyDamageBlockFlat",
    "on_stun_damage_block": "stunDamageBlockFlat",
    "on_holy_damage_cleanse": "holyDamageCleanseCount",
    "on_holy_damage_heal": "holyDamageHealFlat",
    "on_dodge_gold": "dodgeGoldFlat",
    "ignore_enemy_mitigation_percent": "ignoreEnemyMitigationPercent",
    "on_stun_deal_physical": "stunDealPhysicalFlat",
    "damage_while_target_stunned": "damageWhileTargetStunnedBonus",
    "on_enemy_stunned_apply_marked": "enemyStunnedApplyMarked",
    "on_dodge_block": "dodgeBlockFlat",
    "on_dodge_apply_poison": "dodgeApplyPoison",
    "on_holy_damage_purge": "holyDamagePurgeCount",
    "once_death_revive_health": "onceDeathReviveHealth",
    "once_death_revive_block": "onceDeathReviveBlock",
    "on_enemy_stunned_purge": "enemyStunnedPurgeCount",
    "on_critical_purge": "criticalPurgeCount",
    "on_critical_gold": "criticalGoldFlat",
    "on_critical_action_gold": "criticalActionGoldFlat",
    "on_leech_restore_mana": "leechRestoreManaFlat",
    "on_gain_mana_block": "gainManaBlockFlat",
    "on_defeat_enemy_gold": "defeatEnemyGoldFlat",
    "on_leech_gold": "leechGoldFlat",
    "on_dodge_heal": "dodgeHealFlat",
    "on_dodge_deal_stun": "dodgeDealStunFlat",
    "block_per_turn": "blockPerTurn",
    "leech_chance": "leechChancePercent",
    "on_hit_attacker_burn": "onHitAttackerBurn",
    "turn_freeze_all_enemies": "turnFreezeDamageAllEnemies",
    "on_holy_damage_poison": "holyDamagePoisonFlat",
    "draw_every_other_turn": "drawEveryOtherTurn",
    "draw_on_health_loss": "drawOnHealthLoss",
    "physical_stun_buildup_percent": "physicalStunBuildupPercent",
    "block_gain_thorns_percent": "blockGainThornsPercent",
    "draw_on_spend_mana": "drawOnSpendMana",
    "physical_damage_block_percent": "physicalDamageBlockPercent",
    "on_bleed_damage_gold": "bleedDamageGoldFlat",
    "gold_per_turn": "goldPerTurn",
    "health_restored_poison_percent": "healthRestoredPoisonPercent",
    "sundering_block_multiplier": "sunderingBlockMultiplier",
    "victory_gold_flat": "victoryGoldFlat",
    "health_per_turn": "healthPerTurn",
    "companion_cards_per_turn": "companionCardsPerTurn",
    "freeze_extra_action_skips": "freezeExtraActionSkips",
    "stunned_damage_multiplier": "stunnedDamageMultiplier",
    "critical_chance_bonus": "criticalChanceBonus",
}

_FLAG_TRIGGERS: dict[str, str] = {
    "on_enemy_stunned_purge_all": "enemyStunnedPurgeAll",
    "on_critical_purge_all": "criticalPurgeAll",
    "first_hit_double_damage": "firstHitDoubleDamage",
    "repeat_mana_empowerment": "repeatManaEmpowerment",
    "freeze_damage_leech": "freezeDamageLeech",
    "poison_attack_leech": "poisonAttackLeech",
    "victory_gold_coin": "victoryGoldCoin",
}


def _apply_simple_trigger(token: str, values: dict[str, str]) -> bool:
    name, separator, value = token.partition(":")
    if separator and name in _TRIGGER_SIMPLE_MAP:
        values[_TRIGGER_SIMPLE_MAP[name]] = value
        return True
    if name in _FLAG_TRIGGERS:
        remainder = value.strip()
        # Bare/empty flags mean true; typed validation owns all other values.
        values[_FLAG_TRIGGERS[name]] = "true" if not remainder or remainder.lower() in ("true", "1") else remainder
        return True
    return False


_BESPOKE_TRIGGER_SPECS = {
    "damage_below_health_percent": (
        "threshold[:keyword]:bonus",
        ("damageBelowHealthPercentThreshold", "damageBelowHealthPercentBonus"),
        ("damageBelowHealthPercentThreshold", "damageBelowHealthPercentKeyword", "damageBelowHealthPercentBonus"),
    ),
    "once_below_health_percent_heal": (
        "threshold:amount", ("onceBelowHealthPercentThreshold", "onceBelowHealthPercentHeal"),
    ),
    "dodge_chance_below_health_percent": (
        "threshold:bonus", ("dodgeChanceBelowHealthPercentThreshold", "dodgeChanceBelowHealthPercentBonus"),
    ),
    "turn_random_damage_all_enemies": (
        "keyword:keyword:amount",
        ("turnRandomDamageAllEnemiesKeywordA", "turnRandomDamageAllEnemiesKeywordB", "turnRandomDamageAllEnemiesAmount"),
    ),
    "cards_played_mana": (
        "threshold:amount", ("cardsPlayedManaThreshold", "cardsPlayedManaFlat"),
    ),
}


def _apply_bespoke_trigger(token: str, values: dict[str, str], fields_by_name: Mapping[str, TriggerField]) -> bool:
    prefix, separator, value = token.partition(":")
    if not separator or prefix not in _BESPOKE_TRIGGER_SPECS:
        return False
    usage, *shapes = _BESPOKE_TRIGGER_SPECS[prefix]
    args = value.split(":")
    fields = next((shape for shape in shapes if len(shape) == len(args)), None)
    if fields is None:
        raise ValueError(f"{prefix} expects {usage}, got {token!r}")
    for field, arg in zip(fields, args):
        # Field types come from the schema; normal typed validation checks keywords.
        definition = fields_by_name.get(field)
        if definition is None:
            raise ValueError(f"{prefix}: unknown trigger field {field!r}")
        values[field] = f".{arg}" if definition.type == "Keyword?" else arg
    return True


def _validate_trigger_value(field: str, field_type: str, raw_value: str, row_id: str) -> str:
    value = raw_value.strip()
    scalar_parsers = {
        "Int": parse_typed_int,
        "Double": parse_typed_double,
        "Bool": parse_typed_bool,
    }
    if field_type in scalar_parsers:
        parsed = scalar_parsers[field_type](value, f"{field} for {row_id}")
        return ("true" if parsed else "false") if field_type == "Bool" else raw_value
    if field_type == "Keyword?":
        if not value.startswith(".") or value[1:] not in VALID_KEYWORDS:
            raise ValueError(
                f"Trigger value for {field} for {row_id} must be a known keyword, "
                f"got {raw_value!r}"
            )
    elif field_type == "[Int]":
        inner = value[1:-1] if value.startswith("[") and value.endswith("]") else None
        if inner is None:
            raise ValueError(
                f"Trigger value for {field} for {row_id} must be an integer list like [1, 4], "
                f"got {raw_value!r}"
            )
        parts = inner.split(",") if inner.strip() else []
        if parts and not parts[-1].strip():
            parts.pop()  # Swift permits one trailing comma.
        for part in parts:
            parse_typed_int(part, f"{field} for {row_id}")
    return raw_value


def parse_trigger_values(raw: str, row_id: str = "") -> dict[str, str]:
    fields = trigger_fields()
    label = row_id or "triggers"
    seen_fields: dict[str, str] = {}
    values: dict[str, str] = {}
    for token in parse_modifier_tokens(raw):
        resolved: dict[str, str] = {}
        if not (_apply_simple_trigger(token, resolved) or _apply_bespoke_trigger(token, resolved, fields)):
            field, separator, value = token.partition(":")
            if not separator:
                raise ValueError(f"Unknown trigger token: {token}")
            if "_" in field:
                parts = field.split("_")
                if any(not part for part in parts):
                    raise ValueError(f"Malformed trigger token {token!r}: empty snake_case segment")
                field = parts[0] + "".join(part.title() for part in parts[1:])
            if field not in fields:
                raise ValueError(f"Unknown trigger token: {token}")
            if re.search(r",[A-Za-z_][A-Za-z0-9_]*:", value):
                raise ValueError(f"Glued trigger token {token!r}; separate fields with |")
            resolved[field] = value
        for field, raw_value in resolved.items():
            if field in seen_fields:
                raise ValueError(
                    f"Duplicate trigger field {field!r} for {label}: "
                    f"{token!r} repeats {seen_fields[field]!r}; merge into one token"
                )
            definition = fields.get(field)
            if definition is None:
                raise ValueError(f"{token}: unknown trigger field {field!r}")
            seen_fields[field] = token
            values[field] = _validate_trigger_value(field, definition.type, raw_value, label)
    return values


def triggers_swift(raw: str, row_id: str = "", *, indent: str = "") -> str:
    values = parse_trigger_values(raw, row_id)
    assignments = [f"$0.{name} = {value}" for name, value in values.items()]
    if not assignments:
        return "CombatTraitTriggers()"
    if len(assignments) == 1:
        return "CombatTraitTriggers { " + assignments[0] + " }"
    return "CombatTraitTriggers {\n" + "\n".join(indent + "    " + line for line in assignments) + "\n" + indent + "}"


def power_arguments_swift(modifiers: str, triggers: str, *, indent: str) -> str:
    """Let Swift's power initializers own the defaults for empty DSL columns."""
    return "".join(
        f",\n{indent}{label}: {render(raw)}"
        for label, raw, render in (
            ("modifiers", modifiers, modifiers_swift),
            ("triggers", triggers, lambda raw: triggers_swift(raw, indent=indent)),
        )
        if raw.strip()
    )


def generate_trigger_root() -> None:
    fields = trigger_fields().values()
    field_decls = "\n".join(
        f"        public var {field.name}: {field.type} = {field.default}"
        for field in fields
    )
    field_cases = "\n".join(
        f"    case {field.name}" for field in fields
    )
    descriptors = "\n".join(
        f"        .init(\\.{field.name}, .{field.name}, default: {field.default}, merging: .{field.merge.replace('add_excess', 'addExcess')}),"
        for field in fields
    )
    text = f"""// Generated by Scripts/content_codegen.py — do not edit.
import TrinketCore

/// Schema-owned identity shared by combat provenance and affix policy.
/// Raw values retain the flat Codable field names; gameplay uses typed cases.
public enum CombatTriggerField: String, CodingKey, CaseIterable, Sendable {{
{field_cases}
}}

@dynamicMemberLookup
public struct CombatTraitTriggers: Codable, @unchecked Sendable, Equatable, Hashable {{
    /// Value payload shared by initialization and dynamic-member access.
    public struct Fields: Equatable, Hashable, Sendable {{
{field_decls}

        mutating func merge(_ other: Self) {{
            for field in CombatTraitTriggers.schema {{
                field.merge(other, &self)
            }}
        }}
    }}

    private static let schema: [TriggerField<Fields>] = [
{descriptors}
    ]

    private final class Storage {{
        var value: Fields

        init(_ value: Fields) {{
            self.value = value
        }}
    }}

    private var storage: Storage

    private var fields: Fields {{
        _read {{ yield storage.value }}
        _modify {{
            if !isKnownUniquelyReferenced(&storage) {{
                storage = Storage(storage.value)
            }}
            yield &storage.value
        }}
    }}

    public init(_ configure: (inout Fields) -> Void = {{ _ in }}) {{
        var value = Fields()
        configure(&value)
        storage = Storage(value)
    }}

    public static func == (lhs: Self, rhs: Self) -> Bool {{
        lhs.storage === rhs.storage || lhs.fields == rhs.fields
    }}

    public func hash(into hasher: inout Hasher) {{
        hasher.combine(fields)
    }}

    public subscript<T>(dynamicMember keyPath: WritableKeyPath<Fields, T>) -> T {{
        _read {{ yield storage.value[keyPath: keyPath] }}
        _modify {{ yield &fields[keyPath: keyPath] }}
    }}

    public var populatedFields: [CombatTriggerField] {{
        let defaults = Fields()
        return Self.schema.compactMap {{ $0.differs(fields, defaults) ? $0.field : nil }}
    }}

    public mutating func merge(_ other: Self) {{
        fields.merge(other.fields)
    }}

    public init(from decoder: Decoder) throws {{
        let values = try decoder.container(keyedBy: CombatTriggerField.self)
        var decoded = Fields()
        for field in Self.schema {{
            try field.decode(values, &decoded)
        }}
        storage = Storage(decoded)
    }}

    public func encode(to encoder: Encoder) throws {{
        var container = encoder.container(keyedBy: CombatTriggerField.self)
        for field in Self.schema {{
            try field.encode(fields, &container)
        }}
    }}
}}
"""
    out = GENERATED_DIR / "CombatTraitTriggers.generated.swift"
    write_if_changed(out, text)
