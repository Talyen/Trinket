import BattleBalanceTools
import Foundation

#if os(macOS)
enum BalanceSweepProcessOrchestrator {
    static func run(
        config: BalanceSweepConfig,
        executablePath: String,
    ) async throws -> BalanceSweepReport {
        let jobs = BalanceSweepWorkPlan.workerJobs(config: config)
        let started = ContinuousClock.now
        let fileManager = FileManager.default
        let tempRoot = fileManager.temporaryDirectory
            .appendingPathComponent("BalanceSweep-\(UUID().uuidString)", isDirectory: true)
        try fileManager.createDirectory(at: tempRoot, withIntermediateDirectories: true)
        defer { try? fileManager.removeItem(at: tempRoot) }

        FileHandle.standardError.write(Data(
            """
            Spawning \(jobs.count) worker process(es), \
            \(config.resolvedJobs) at a time …\n
            """.utf8,
        ))

        let completions = AsyncStream<Int>.makeStream()
        var finished = completions.stream.makeAsyncIterator()
        var running: [Int: Process] = [:]
        defer {
            completions.continuation.finish()
            terminateWorkers(running.values)
        }
        func output(at index: Int) -> URL {
            tempRoot.appendingPathComponent("chunk-\(index).json")
        }

        var nextIndex = 0
        while nextIndex < jobs.count || !running.isEmpty {
            while nextIndex < jobs.count, running.count < config.resolvedJobs {
                let index = nextIndex
                let process = try worker(
                    for: jobs[index], config: config, executablePath: executablePath, output: output(at: index),
                )
                process.terminationHandler = { [continuation = completions.continuation] _ in
                    continuation.yield(index)
                }
                try process.run()
                running[index] = process
                nextIndex += 1
            }
            if let index = await finished.next(), let process = running.removeValue(forKey: index) {
                guard process.terminationStatus == 0 else {
                    throw OrchestratorError.workerFailed(status: process.terminationStatus, output: output(at: index).path)
                }
            } else {
                throw CancellationError()
            }
        }

        let slices = try jobs.indices.map { index in
            let data = try Data(contentsOf: output(at: index))
            return try JSONDecoder().decode(BalanceSweepReport.self, from: data)
        }
        let elapsed = ContinuousClock.now - started
        let elapsedSeconds = Double(elapsed.components.seconds)
            + Double(elapsed.components.attoseconds) / 1e18
        return BalanceSweepReport.merged(
            slices,
            config: config,
            policyID: config.policy.id,
            elapsedSeconds: elapsedSeconds,
        )
    }

    private static func worker(
        for job: BalanceSweepWorkerJob,
        config: BalanceSweepConfig,
        executablePath: String,
        output: URL,
    ) throws -> Process {
        let input = output.deletingPathExtension().appendingPathExtension("config.json")
        var workerConfig = config
        workerConfig.mode = job.mode
        workerConfig.jobs = 1
        workerConfig.workOffset = job.offset
        workerConfig.workLimit = job.limit
        try JSONEncoder().encode(workerConfig).write(to: input)
        let process = Process()
        process.executableURL = URL(fileURLWithPath: executablePath)
        process.arguments = ["--worker", input.path, output.path]
        process.standardOutput = FileHandle.nullDevice
        return process
    }

    private static func terminateWorkers(_ processes: some Sequence<Process>) {
        for process in processes where process.isRunning {
            process.terminate()
            process.waitUntilExit()
        }
    }
}

private enum OrchestratorError: Error, CustomStringConvertible {
    case workerFailed(status: Int32, output: String)

    var description: String {
        switch self {
        case let .workerFailed(status, output):
            "worker exited \(status) (\(output))"
        }
    }
}
#endif
