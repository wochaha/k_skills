#!/usr/bin/env python3
"""Create a collision-safe, self-contained workspace for one travel guide."""

from __future__ import annotations

import argparse
from datetime import date, datetime
import json
from pathlib import Path
import sys
import unicodedata


WINDOWS_RESERVED = {
    "con",
    "prn",
    "aux",
    "nul",
    *(f"com{i}" for i in range(1, 10)),
    *(f"lpt{i}" for i in range(1, 10)),
}

REQUIRED_DIRS = (
    "guide",
    "research/transport",
    "research/bookings",
    "research/maps",
    "research/attractions",
    "research/food",
    "budget",
    "deliverables",
    "qa/rendered-pages",
    "tmp",
)

SOURCE_REGISTER = """# Source register

| Source ID | Category / leg or POI | Claim supported | Provider and page title | Direct URL | Retrieved with Browser | Query scope and retrieved at | Local capture | Evidence class | Recheck |
|---|---|---|---|---|---|---|---|---|---|
"""


def iso_date(value: str) -> str:
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"expected YYYY-MM-DD, got {value!r}") from exc


def slugify(value: str, limit: int = 48) -> str:
    normalized = unicodedata.normalize("NFKC", value).strip().lower()
    pieces: list[str] = []
    pending_dash = False
    for char in normalized:
        if char.isalnum():
            if pending_dash and pieces:
                pieces.append("-")
            pieces.append(char)
            pending_dash = False
        else:
            pending_dash = True
    slug = "".join(pieces).strip("-.")[:limit].rstrip("-.") or "trip"
    if slug in WINDOWS_RESERVED:
        slug = f"trip-{slug}"
    return slug


def deliverable_list(value: str) -> list[str]:
    allowed = {"md", "xlsx", "pdf", "docx", "maps", "images"}
    selected = [item.strip().lower() for item in value.split(",") if item.strip()]
    unknown = sorted(set(selected) - allowed)
    if unknown:
        raise argparse.ArgumentTypeError(
            "unsupported deliverable(s): " + ", ".join(unknown)
        )
    if "md" not in selected:
        raise argparse.ArgumentTypeError("deliverables must include md")
    return list(dict.fromkeys(selected))


def select_root(parent: Path, base_id: str) -> tuple[Path, str]:
    candidate = parent / base_id
    if not candidate.exists():
        return candidate, base_id
    for suffix in range(2, 10000):
        trip_id = f"{base_id}-{suffix}"
        candidate = parent / trip_id
        if not candidate.exists():
            return candidate, trip_id
    raise RuntimeError(f"could not allocate a unique trip root under {parent}")


def build_manifest(args: argparse.Namespace, trip_id: str) -> dict:
    traveler_driving = args.transport in {"self-drive", "mixed"}
    if traveler_driving:
        minimum = (args.travelers + args.vehicle_occupancy - 1) // args.vehicle_occupancy
        vehicles = args.vehicles if args.vehicles is not None else minimum
        if vehicles < minimum:
            raise ValueError(
                f"vehicles={vehicles} is below occupancy minimum {minimum} "
                f"for {args.travelers} travelers"
            )
    else:
        if args.vehicles not in {None, 0}:
            raise ValueError("non-self-drive workspace must use vehicles=0")
        vehicles = 0

    manifest = {
        "schema_version": 1,
        "trip_id": trip_id,
        "title": args.title or f"{args.destination} travel guide",
        "destination": args.destination,
        "travel_window": {"start": args.start_date, "end": args.end_date},
        "travelers": args.travelers,
        "transport": args.transport,
        "traveler_driving": traveler_driving,
        "vehicles": vehicles,
        "requested_deliverables": args.deliverables,
        "workspace_created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "editable_guide": "guide/travel-guide.md",
        "source_register": "research/source-register.md",
        "deliverables": [],
    }
    if "xlsx" in args.deliverables:
        manifest["budget_workbook"] = "budget/travel-budget.xlsx"
    if traveler_driving:
        manifest["vehicle_occupancy"] = args.vehicle_occupancy
    return manifest


def create_workspace(args: argparse.Namespace) -> tuple[Path, dict]:
    workspace = args.workspace.resolve()
    if not workspace.is_dir():
        raise ValueError(f"workspace does not exist or is not a directory: {workspace}")
    parent = args.parent.resolve() if args.parent else workspace / "outputs"
    parent.mkdir(parents=True, exist_ok=True)
    base_id = f"{args.start_date}-{slugify(args.destination)}"
    root, trip_id = select_root(parent, base_id)
    manifest = build_manifest(args, trip_id)

    root.mkdir()
    try:
        for relative in REQUIRED_DIRS:
            (root / relative).mkdir(parents=True, exist_ok=True)
        (root / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        (root / "research" / "source-register.md").write_text(
            SOURCE_REGISTER,
            encoding="utf-8",
        )
    except Exception:
        # Do not recursively delete on failure; leave the exact partial root visible for safe review.
        raise RuntimeError(f"workspace initialization was incomplete; inspect {root}")
    return root, manifest


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--parent", type=Path, help="root parent; defaults to <workspace>/outputs")
    parser.add_argument("--start-date", type=iso_date, required=True)
    parser.add_argument("--end-date", type=iso_date, required=True)
    parser.add_argument("--destination", required=True)
    parser.add_argument("--title")
    parser.add_argument("--travelers", type=int, required=True)
    parser.add_argument(
        "--deliverables",
        type=deliverable_list,
        default=deliverable_list("md,xlsx,pdf"),
        help="comma-separated: md,xlsx,pdf,docx,maps,images",
    )
    parser.add_argument(
        "--transport",
        choices=("non-self-drive", "self-drive", "mixed"),
        default="non-self-drive",
    )
    parser.add_argument("--vehicle-occupancy", type=int, default=4)
    parser.add_argument("--vehicles", type=int)
    args = parser.parse_args()

    if args.travelers <= 0:
        parser.error("--travelers must be positive")
    if args.vehicle_occupancy <= 0:
        parser.error("--vehicle-occupancy must be positive")
    if args.vehicles is not None and args.vehicles < 0:
        parser.error("--vehicles cannot be negative")
    if args.end_date < args.start_date:
        parser.error("--end-date cannot precede --start-date")

    try:
        root, manifest = create_workspace(args)
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"trip workspace initialization failed: {exc}", file=sys.stderr)
        return 1
    print(
        json.dumps(
            {"ok": True, "trip_root": str(root), "manifest": manifest},
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
