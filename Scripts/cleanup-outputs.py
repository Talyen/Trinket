#!/usr/bin/env python3
"""Expire disposable output and idle compiler caches; preserve active and release state."""

import argparse
import os
import signal
import subprocess
import sys
from pathlib import Path

from internal.cli import ROOT, primary_worktree_root, write_json_atomic
from internal import output_retention as retention


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--dry-run', action='store_true')
    mode.add_argument('--apply', action='store_true')
    mode.add_argument('--keep', type=Path, help='keep a known output until --release')
    mode.add_argument('--release', type=Path, help='restore normal expiry for an output')
    mode.add_argument('--begin', type=Path, help=argparse.SUPPRESS)
    mode.add_argument('--finish', type=Path, help=argparse.SUPPRESS)
    parser.add_argument('--owner-pid', type=int, default=os.getppid(), help=argparse.SUPPRESS)
    parser.add_argument('--status', type=int, default=0, help=argparse.SUPPRESS)
    parser.add_argument('--comparison', action='store_true', help=argparse.SUPPRESS)
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument('--expired-evidence-only', dest='scope', action='store_const', const='evidence',
                       help='expire inactive classified profile and visual evidence after 24 hours')
    scope.add_argument('--retired-releases-only', dest='scope', action='store_const', const='retired',
                       help='retire superseded releases while keeping receipts and in-progress releases')
    scope.add_argument('--release-duplicates-only', dest='scope', action='store_const', const='duplicates',
                       help='verify at most one backed-up ready or exported release')
    scope.add_argument('--intermediates-only', dest='scope', action='store_const', const='compiler',
                       help='expire only idle compiler scratch')
    parser.add_argument('--experiments', action='store_true', help='also remove the three known abandoned experiment builds')
    parser.add_argument('--resources', action='store_true', help='also verify and expire completed release duplicates (may hash large artifacts)')
    parser.add_argument('--evidence-limit', type=int, help='maximum evidence payloads per pass (default: 32)')
    parser.add_argument('--all-release-duplicates', action='store_true', help='verify all ready or exported copies with --release-duplicates-only')
    parser.add_argument('--products', action='store_true', help='also expire idle agent build products with --intermediates-only')
    parser.add_argument('--receipt', type=Path, help='write a receipt for compiler or release-duplicate cleanup')
    target = parser.add_mutually_exclusive_group()
    target.add_argument('--primary', action='store_true', help='inspect/clean the primary checkout rather than this task checkout')
    target.add_argument('--worktrees', action='store_true', help='scan registered task checkouts for idle compiler caches')
    args = parser.parse_args()
    if (args.scope or args.resources or args.experiments) and not (args.dry_run or args.apply):
        parser.error('cleanup scopes require --dry-run or --apply')
    if args.scope and (args.resources or args.experiments):
        parser.error('--resources and --experiments extend the default cleanup scope only')
    if args.all_release_duplicates and args.scope != 'duplicates':
        parser.error('--all-release-duplicates requires --release-duplicates-only')
    if (args.products or args.worktrees) and args.scope != 'compiler':
        parser.error('--products and --worktrees require --intermediates-only')
    if args.receipt and (args.scope not in ('compiler', 'duplicates') or args.worktrees):
        parser.error('--receipt requires --release-duplicates-only or single-checkout --intermediates-only')
    if args.evidence_limit is not None:
        if args.scope != 'evidence':
            parser.error('--evidence-limit requires --expired-evidence-only')
        if not 1 <= args.evidence_limit <= 10000:
            parser.error('--evidence-limit must be between 1 and 10000')
    return args


def main() -> None:
    args = parse_arguments()
    try:
        use_primary = args.primary or args.worktrees or args.scope in ('evidence', 'retired')
        root = primary_worktree_root(ROOT) if use_primary else ROOT
        if args.scope == 'evidence':
            from internal import expiring_evidence
            common = Path(subprocess.check_output(['git', '-C', str(root), 'rev-parse', '--path-format=absolute', '--git-common-dir'], text=True).strip())
            expiring_evidence.cleanup(root, common, apply=args.apply, limit=args.evidence_limit or 32)
            return
        if args.scope == 'retired':
            from internal import retired_releases
            retired_releases.cleanup(root, apply=args.apply)
            return
        if args.worktrees:
            from internal import worktree_retention
            worktree_retention.cleanup(root, apply=args.apply, products=args.products)
            return
        path = args.keep or args.release or args.begin or args.finish
        if path is not None:
            if '..' in path.parts:
                raise ValueError('parent traversal is not allowed')
            path = Path(os.path.abspath(path))
            if not retention.managed_path(path, root):
                if args.begin:
                    raise SystemExit(3)
                raise ValueError('control requires a known repository output path')
            if not path.exists():
                raise ValueError('control requires an existing output path')
            path = path.resolve()
            if retention.marker(path, retention.KEEP).is_symlink() or retention.marker(path, retention.OWNER).is_symlink():
                raise ValueError('retention controls must not be symlinks')
            if args.keep:
                retention.marker(path, retention.KEEP).touch()
                print(f'Keeping {path} until --release')
            elif args.release:
                retention.marker(path, retention.KEEP).unlink(missing_ok=True)
                print(f'Released {path}; normal expiry applies')
            elif args.begin:
                retention.begin(path, root, args.owner_pid)
            else:
                retention.finish(path, root, args.owner_pid, args.status, comparison=args.comparison)
            return
        if args.scope == 'duplicates':
            from internal import release_retention
            decisions = []
            if args.receipt:
                retention.prepare_cleanup_receipt(args.receipt, root)
            release_retention.cleanup(root, apply=args.apply,
                                      max_verify=None if args.all_release_duplicates else 1, decisions=decisions)
            if args.receipt:
                policy = 'all-verified-release-duplicates' if args.all_release_duplicates else 'one-verified-release-duplicate'
                write_json_atomic(args.receipt, {'schema': 1, 'dry_run': not args.apply,
                                                 'policy': policy, 'decisions': decisions})
            return
        retention.cleanup(root, apply=args.apply, experiments=args.experiments,
                          intermediates_only=args.scope == 'compiler', products=args.products, receipt=args.receipt)
        if args.resources:
            from internal import release_retention
            release_retention.cleanup(root, apply=args.apply)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f'Output cleanup refused: {error}', file=sys.stderr)
        raise SystemExit(2)


if __name__ == '__main__':
    # Let the slot-allocation lock's finally block run when bounded maintenance
    # is stopped by its caller. A detached product remains safely retired.
    signal.signal(signal.SIGTERM, lambda _signum, _frame: sys.exit(143))
    main()
