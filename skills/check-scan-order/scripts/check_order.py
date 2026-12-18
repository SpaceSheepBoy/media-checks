"""Plan a natural order for PDF scan names without opening any files."""

from __future__ import annotations

import argparse
import json
import re
import unicodedata
from collections import defaultdict

DIGITS = re.compile(r"(\d+)")
MAX_NAMES = 2000
MAX_LENGTH = 255
MAX_DIGITS = 18


def _stem(name: str) -> str:
    if not isinstance(name, str) or not 1 <= len(name) <= MAX_LENGTH:
        raise ValueError("Each name must have 1 to 255 characters.")
    text = unicodedata.normalize("NFKC", name).casefold()
    if any(c in "/\\:" or unicodedata.category(c).startswith("C") for c in text):
        raise ValueError(
            "Use bare PDF names without paths, URLs or control characters."
        )
    if not text.endswith(".pdf") or not text[:-4].strip(" ."):
        raise ValueError("Each name must have a stem and a .pdf extension.")
    if any(len(n) > MAX_DIGITS for n in DIGITS.findall(text)):
        raise ValueError("Each number must have at most 18 digits.")
    return text[:-4]


def _natural(stem: str) -> tuple:
    # Each index has one type. Even positions are text, odd positions are numbers.
    return tuple(
        int(part) if i % 2 else part for i, part in enumerate(DIGITS.split(stem))
    )


def plan(names: list[str]) -> dict:
    """Return a suggestion, preserving repeated names and the input order of ties."""
    if not isinstance(names, list) or not 1 <= len(names) <= MAX_NAMES:
        raise ValueError("Supply a list of 1 to 2000 PDF names.")

    keys = [_natural(_stem(name)) for name in names]
    order = sorted(range(len(names)), key=keys.__getitem__)
    by_name = defaultdict(list)
    series = defaultdict(lambda: defaultdict(list))
    unnumbered, ambiguous = [], []
    for index, parts in enumerate(keys, 1):
        by_name[parts].append(index)
        if len(parts) == 1:
            unnumbered.append(index)
        elif len(parts) == 3:
            before, number, after = parts
            series[(before, after)][number].append(index)
        else:
            ambiguous.append(index)

    duplicate_groups = [group for group in by_name.values() if len(group) > 1]
    duplicates, missing, starts = [], [], []
    for numbers in series.values():
        values = sorted(numbers)
        # Identify a series by a one-based input position. No filename is invented.
        first = numbers[values[0]][0]
        if values[0] != 1:
            starts.append({"first_index": first, "first_number": values[0]})
        for number in values:
            if len(numbers[number]) > 1:
                duplicates.append({"number": number, "input_indices": numbers[number]})
        for left, right in zip(values, values[1:]):
            if right > left + 1:
                missing.append(
                    {
                        "after_index": numbers[left][-1],
                        "before_index": numbers[right][0],
                        "from": left + 1,
                        "to": right - 1,
                    }
                )

    reasons = []
    for issue, present in [
        ("no_number", unnumbered),
        ("multiple_numbers", ambiguous),
        ("mixed_name_patterns", len(series) > 1),
        ("duplicate_sort_keys", duplicate_groups),
        ("gaps_in_numbering", missing),
        ("series_does_not_start_at_one", starts),
    ]:
        if present:
            reasons.append(issue)
    return {
        "sorted_names": [names[i] for i in order],
        "input_indices": [i + 1 for i in order],
        "order_changed": any(i != original for i, original in enumerate(order)),
        "needs_review": bool(reasons),
        "reasons": reasons,
        "duplicate_numbers": duplicates,
        "duplicate_name_indices": duplicate_groups,
        "missing_ranges": missing,
        "unnumbered_indices": unnumbered,
        "multiple_number_indices": ambiguous,
        "other_starts": starts,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "names", nargs="+", help="Bare PDF names in current selection order"
    )
    args = parser.parse_args()
    try:
        result = plan(args.names)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
