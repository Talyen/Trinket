"""Affix rolling policy attached to the canonical trigger fields."""
from __future__ import annotations

from internal.content.common import GENERATED_DIR, swift_escape, write_generated_file
from internal.content.content_codegen_triggers import trigger_fields


def generate_affix_rolling() -> None:
    fields = trigger_fields().values()
    ordered = sorted((field for field in fields if field.roll_order), key=lambda field: int(field.roll_order))
    lines = ['extension CombatTraitTriggers {',
             '    // Order preserves seeded roll and bump selection behavior.',
             '    static let affixMagnitudeFields: [AffixMagnitudeField] = [']
    for field in ordered:
        lines.append(f'        .{field.roll_kind}(\\.{field.name}, field: .{field.name}),')
    lines += ['    ]', '', '    static let nonRollableAffixFields: [CombatTriggerField: String] = [']
    for field in fields:
        if field.fixed_reason:
            lines.append(f'        .{field.name}: "{swift_escape(field.fixed_reason)}",')
    lines += ['    ]', '}']
    write_generated_file(GENERATED_DIR / 'AffixRolling.generated.swift', '\n'.join(lines) + '\n')
