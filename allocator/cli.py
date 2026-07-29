import argparse
import csv

from .core import Channel, RDDWeights, allocate_budget


def load_channels_from_csv(path):
    channels = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            channels.append(
                Channel(
                    name=row["name"],
                    reach=float(row["reach"]),
                    depth=float(row["depth"]),
                    duration=float(row["duration"]),
                    min_spend=float(row["min_spend"]) if row.get("min_spend") else 0.0,
                    max_spend=float(row["max_spend"]) if row.get("max_spend") else None,
                )
            )
    return channels


def main():
    parser = argparse.ArgumentParser(
        description="Allocate a campaign budget across channels using the "
        "Reach / Depth / Duration (RDD) model."
    )
    parser.add_argument("--budget", type=float, required=True, help="Total budget, e.g. 50000")
    parser.add_argument("--channels", type=str, required=True, help="Path to a channels CSV file")
    parser.add_argument("--weight-reach", type=float, default=1.0)
    parser.add_argument("--weight-depth", type=float, default=1.0)
    parser.add_argument("--weight-duration", type=float, default=1.0)
    parser.add_argument("--currency", type=str, default="EUR")
    args = parser.parse_args()

    channels = load_channels_from_csv(args.channels)
    weights = RDDWeights(args.weight_reach, args.weight_depth, args.weight_duration)
    results = allocate_budget(args.budget, channels, weights)

    print(f"\nCampaign Budget Allocation — Total: {args.budget:,.2f} {args.currency}")
    print(
        f"Weights → Reach: {args.weight_reach}, Depth: {args.weight_depth}, "
        f"Duration: {args.weight_duration}\n"
    )
    print(f"{'Channel':<28}{'Score':>8}{'Share':>10}{'Budget':>16}")
    print("-" * 62)
    for r in results:
        print(f"{r.channel:<28}{r.score:>8}{r.share * 100:>9.1f}%{r.budget:>16,.2f}")
    print("-" * 62)
    print(f"{'TOTAL':<28}{'':>8}{'':>10}{sum(r.budget for r in results):>16,.2f}\n")


if __name__ == "__main__":
    main()
