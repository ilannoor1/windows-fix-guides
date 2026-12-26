"""Choose one Pages publishing mechanism from official repository state."""
import argparse
import json
import sys


def publishing_mode(settings):
    mode = settings.get("build_type")
    if mode == "workflow":
        return mode
    if mode == "legacy":
        source = settings.get("source") or {}
        if source.get("branch") != "main" or source.get("path") != "/":
            raise ValueError("Branch Pages source must be main /; inspect repository Pages settings.")
        return mode
    raise ValueError("Unrecognized Pages publishing mode; do not initiate a deployment.")


def branch_build_needed(latest, target):
    status = latest.get("status")
    if status not in {"built", "building", "queued", "errored"}:
        raise ValueError("Unexpected Pages build status; inspect instead of starting another build.")
    # An existing build for the same revision is sufficient unless it errored.
    return latest.get("commit") != target or status == "errored"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["mode", "branch-build-needed"])
    parser.add_argument("--target")
    args = parser.parse_args()
    obj = json.load(sys.stdin)
    try:
        if args.operation == "mode":
            print(publishing_mode(obj))
        elif args.target:
            print("yes" if branch_build_needed(obj, args.target) else "no")
        else:
            parser.error("--target is required")
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
