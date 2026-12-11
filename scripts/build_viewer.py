"""Build an English tuning viewer from completed CSV or TSV trials."""

import argparse
import csv
import itertools
import json
import math
from collections import Counter
from pathlib import Path


ASSETS = Path(__file__).resolve().parents[1] / "assets"
PLACEHOLDER = "/*TUNING_DATA*/null"


def finite_number(value):
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def load_trials(args):
    axes = args.axes
    if len(set(axes)) != len(axes):
        raise ValueError("Select distinct parameter columns.")
    if args.metric in axes or args.status_column in axes or args.metric == args.status_column:
        raise ValueError("The parameter, metric, and status columns must be distinct.")
    scales = {}
    for assignment in args.scale:
        name, _, scale = assignment.partition("=")
        if name not in axes or scale not in {"linear", "log", "categorical"}:
            raise ValueError(f"Invalid scale {assignment!r}. Specify a selected axis and linear, log, or categorical.")
        if name in scales:
            raise ValueError(f"Scale for {name!r} was specified twice.")
        scales[name] = scale

    rows = []
    excluded = Counter()
    successes = {value.strip().casefold() for value in (args.success or ["complete"])}
    delimiter = "\t" if args.input.suffix.lower() == ".tsv" else ","
    with args.input.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file, delimiter=delimiter)
        if not reader.fieldnames or len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError("The table needs a header with unique column names.")
        required = [*axes, args.metric]
        if args.status_column:
            required.append(args.status_column)
        missing = [name for name in required if name not in reader.fieldnames]
        if missing:
            raise ValueError(f"Missing columns {', '.join(missing)}.")
        for row in reader:
            if args.status_column:
                status = (row[args.status_column] or "").strip().casefold()
                if status not in successes:
                    excluded[status or "(blank)"] += 1
                    continue
            if None in row:
                raise ValueError(f"Line {reader.line_num} contains extra fields.")
            values = tuple((row[name] or "").strip() for name in axes)
            metric = finite_number(row[args.metric])
            if not all(values) or metric is None:
                raise ValueError(f"Line {reader.line_num} needs every parameter value and a finite metric.")
            rows.append((values, metric))

    if not rows:
        raise ValueError("No completed trials matched the input.")
    descriptors = []
    encoders = []
    for index, name in enumerate(axes):
        levels = list(dict.fromkeys(values[index] for values, _ in rows))
        numeric = {level: finite_number(level) for level in levels}
        scale = scales.get(name, "linear" if all(v is not None for v in numeric.values()) else "categorical")
        if scale == "categorical":
            axis_values = levels
            encoder = {level: i for i, level in enumerate(levels)}
        else:
            if any(v is None for v in numeric.values()):
                raise ValueError(f"Axis {name!r} requires finite numeric values for a {scale} scale.")
            axis_values = sorted(set(numeric.values()))
            if scale == "log" and axis_values[0] <= 0:
                raise ValueError(f"Log axis {name!r} requires strictly positive values.")
            indexes = {value: index for index, value in enumerate(axis_values)}
            encoder = {level: indexes[value] for level, value in numeric.items()}
        descriptors.append({"name": name, "values": axis_values, "scale": scale})
        encoders.append(encoder)

    repeats = {}
    for values, score in rows:
        key = tuple(encoder[value] for encoder, value in zip(encoders, values))
        repeats.setdefault(key, []).append(score)
    points = [[*key, mean_score(scores), len(scores)] for key, scores in repeats.items()]
    data = {"axes": descriptors, "metric": args.metric, "objective": args.objective,
            "points": points, "sample": False}
    summary = {"rows_included": len(rows), "rows_excluded": sum(excluded.values()),
               "excluded_by_status": excluded, "configurations": len(points),
               "replicate_rows": len(rows) - len(points)}
    return data, summary


def mean_score(scores):
    if len(scores) == 1:
        return scores[0]
    try:
        return math.fsum(scores) / len(scores)
    except OverflowError:
        scale = max(map(abs, scores))
        return scale * (math.fsum(value / scale for value in scores) / len(scores))


def demo(dimensions):
    size = 11
    axes = [
        {"name": "Learning rate", "values": [float(f"{10 ** (-5 + 3*i/(size-1)):.4g}") for i in range(size)], "scale": "log"},
        {"name": "Batch size", "values": [32 + 16*i for i in range(size)], "scale": "linear"},
        {"name": "Weight decay", "values": [.004*i for i in range(size)], "scale": "linear"},
        {"name": "Warmup fraction", "values": [.02*i for i in range(size)], "scale": "linear"},
    ][:dimensions]
    points = []
    for coords in itertools.product(range(size), repeat=dimensions):
        x, y, z, w = [2*i/(size-1) - 1 for i in (*coords, 5)[:4]]
        ridge = 17 * math.exp(-5*(x-.1+.6*w)**2 - 5*(y-.1-.25*w)**2 - 5*(z-.15*w)**2)
        pocket = (11 + 6*w) * math.exp(-10*(x-.65)**2 - 9*(y+.62)**2 - 10*(z-.5)**2)
        points.append([*coords, round(75 + ridge + pocket, 4), 1])
    return {"axes": axes, "metric": "Accuracy (%)", "objective": "max", "points": points, "sample": True}


def render(data, fragment):
    dimension = {3: "three", 4: "four"}[len(data["axes"])]
    template = (ASSETS / f"{dimension}-parameter.html").read_text(encoding="utf-8")
    if template.count(PLACEHOLDER) != 1:
        raise ValueError("The viewer template is missing its single data placeholder.")
    # Keep cell values inside the JSON literal even when they contain HTML end tags.
    payload = json.dumps(data, ensure_ascii=True, allow_nan=False, separators=(",", ":")).replace("<", "\\u003c")
    content = template.replace(PLACEHOLDER, payload)
    if fragment:
        if len(content.encode("utf-8")) >= 1_000_000:
            raise ValueError("This data exceeds the inline preview size limit. Build a standalone page instead.")
        return content
    css = (ASSETS / "viewer.css").read_text(encoding="utf-8")
    return ("<!doctype html>\n<html lang=\"en\">\n<head><meta charset=\"utf-8\">\n"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
            "<title>Interactive Parameter Tuning</title>\n<style>" + css + "</style>\n"
            "</head><body><main>" + content + "</main></body></html>\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", type=Path, help="CSV or TSV trial table")
    parser.add_argument("--axes", nargs="+", help="three or four parameter columns")
    parser.add_argument("--metric", help="numeric metric column")
    parser.add_argument("--objective", choices=("max", "min"), help="direction of improvement")
    parser.add_argument("--scale", action="append", default=[], metavar="COLUMN=SCALE")
    parser.add_argument("--status-column", help="optional trial status column")
    parser.add_argument("--success", action="append", help="accepted status (default: complete)")
    parser.add_argument("--demo", type=int, choices=(3, 4), help="generate clearly marked simulated data")
    parser.add_argument("--fragment", action="store_true", help="emit an inline visualization fragment")
    parser.add_argument("--output", type=Path, required=True, help="new or existing HTML output path")
    args = parser.parse_args()
    if args.demo and args.input:
        parser.error("Choose an input table or a demo.")
    if not args.demo and (not args.input or not args.axes or len(args.axes) not in (3, 4) or
                          not args.metric or not args.objective):
        parser.error("An input table requires three or four --axes, --metric, and --objective.")
    if args.success and not args.status_column:
        parser.error("--success requires --status-column.")
    if args.input and args.input.resolve() == args.output.resolve():
        parser.error("The output path must differ from the input table.")
    try:
        if args.demo:
            data = demo(args.demo)
            audit = {"configurations": len(data["points"]), "simulated": True}
        else:
            data, audit = load_trials(args)
        output = render(data, args.fragment)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output, encoding="utf-8")
    except (OSError, UnicodeError, ValueError, OverflowError, csv.Error) as error:
        parser.error(str(error))
    print(json.dumps({"output": str(args.output.resolve()), **audit}, ensure_ascii=True))


if __name__ == "__main__":
    main()
