import Foundation
import TrinketContent
import TrinketCore

public enum BalanceProgressionReportFormatter {
    public static func render(
        config: BalanceSweepConfig,
        hotspots: [NodeHotspotSummary],
        records: [ProgressionBattleRecord],
        playerStates: [PlayerProgressionState],
        truncatedRuns: Int = 0,
        elapsedSeconds: Double,
    ) -> String {
        var lines: [String] = []
        lines.append("# Multi-Mode Progression & Hotspot Balance Report")
        lines.append("")
        lines.append("- **Mode**: Mode Progression Simulation")
        lines.append("- Win-rate goals: \(BalanceEncounterTargets.winGoalDescription)")
        lines.append("- **Equipment model**: \(config.progressionEquipmentDescription)")
        lines.append("- **Seed**: \(config.seed)")
        lines.append("- **Simulated Runs**: \(playerStates.count)")
        lines.append("- **Total Battles Simulated**: \(records.count)")
        lines.append("- **Decided Battles**: \(records.count { $0.result.isDecided })")
        lines.append("- **Unfinished Battles**: \(records.count { $0.result.timedOut }) (excluded from win rates; investigate stalls)")
        lines.append(levelRangeSummary(records))
        lines.append("- **Elapsed Time**: \(String(format: "%.2f", elapsedSeconds))s")
        if truncatedRuns > 0 {
            lines
                .append(
                    "- **Truncated Runs**: \(truncatedRuns) (hit \(BalanceProgressionRunner.maxBattlesPerRun)-battle safety cap before completion)",
                )
        }
        lines.append("")
        let flagged = hotspots.filter(\.isFlagged)
        let avgEndLevel = playerStates.isEmpty ? 0 : Double(playerStates.reduce(0) { $0 + $1.heroLevel }) / Double(playerStates.count)
        lines.append("## Progression Summary")
        lines.append("")
        lines.append("| Metric | Value |")
        lines.append("| :--- | :--- |")
        lines.append("| Avg End Hero Level | \(String(format: "%.1f", avgEndLevel)) |")
        lines.append("| Total Mode Bounces (Level Walls) | \(playerStates.reduce(0) { $0 + $1.modeBounces }) |")
        lines.append("| Total Nodes Evaluated | \(hotspots.count) |")
        lines.append("| Difficulty Hotspots Flagged | \(flagged.count) |")
        lines.append("")
        return (lines + flaggedHotspots(flagged) + modeDetails(hotspots)).joined(separator: "\n")
    }

    static func levelRangeSummary(_ records: [ProgressionBattleRecord]) -> String {
        let eligible = records.count { $0.step.mode != .contract && $0.isWithinBalanceLevelRange }
        let advancing = records.count { $0.step.mode != .contract }
        return "Difficulty sample: \(eligible)/\(advancing) advancing battles within \(BalanceEncounterTargets.maximumLevelGap) party levels of the enemy."
    }

    private static func cells(_ hotspot: NodeHotspotSummary)
        -> (win: String, confidence: String, player: String, enemy: String, power: String) {
        guard hotspot.battles > 0 else { return ("n/a", "n/a", "n/a", "n/a", "n/a") }
        return (
            String(format: "%.1f%%", hotspot.winRate * 100),
            String(format: "%.1f-%.1f%%", hotspot.wilsonLow * 100, hotspot.wilsonHigh * 100),
            String(format: "%.1f", hotspot.averagePlayerLevel),
            String(format: "%.1f", hotspot.averageEnemyLevel),
            String(format: "%.0f", hotspot.averageEnemyPowerRating),
        )
    }

    private static func flaggedHotspots(_ flaggedHotspots: [NodeHotspotSummary]) -> [String] {
        var lines = ["## Difficulty Hotspots", ""]
        if flaggedHotspots.isEmpty {
            return lines + ["No difficulty hotspots flagged from the decided samples.", ""]
        }
        lines.append("| Mode | Location | Step | Enemy | Win Rate | Player Lvl | Enemy Lvl | Power | Status | Reason |")
        lines.append("| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |")
        for hotspot in flaggedHotspots {
            let c = cells(hotspot)
            lines
                .append(
                    "| \(hotspot.step.mode.displayName) | \(hotspot.step.containerTitle) | \(hotspot.step.displayTitle) | \(hotspot.step.enemyID) | \(c.win) | \(c.player) | \(c.enemy) | \(c.power) | **\(hotspot.status.displayName)** | \(hotspot.flagReason ?? "-") |",
                )
        }
        return lines + [""]
    }

    private static func modeDetails(_ hotspots: [NodeHotspotSummary]) -> [String] {
        var lines: [String] = []
        for mode in SimulationGameMode.allCases {
            let modeHotspots = hotspots.filter { $0.step.mode == mode }
            guard !modeHotspots.isEmpty else { continue }
            lines.append("## \(mode.displayName) Progression Detail")
            lines.append("")
            lines.append("| Location | Step | Enemy | Decided Battles | Win Rate | CI (95%) | Player Lvl | Enemy Lvl | Power | Status |")
            lines.append("| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |")
            for hotspot in modeHotspots {
                let c = cells(hotspot)
                lines
                    .append(
                        "| \(hotspot.step.containerTitle) | \(hotspot.step.displayTitle) | \(hotspot.step.enemyID) | \(hotspot.battles) | \(c.win) | \(c.confidence) | \(c.player) | \(c.enemy) | \(c.power) | \(hotspot.battles == 0 ? "NO DECIDED SAMPLES" : hotspot.status.displayName) |",
                    )
            }
            lines.append("")
        }
        return lines
    }
}
