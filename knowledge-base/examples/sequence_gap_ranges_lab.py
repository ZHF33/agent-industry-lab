"""Represent missing integer IDs as ranges rather than expanding them."""


def gaps(first, last, observed):
    cursor = first
    missing = []
    for number in sorted(set(observed)):
        if not first <= number <= last:
            raise ValueError("sequence outside declared window")
        if cursor < number:
            missing.append((cursor, number - 1))
        cursor = number + 1
    if cursor <= last:
        missing.append((cursor, last))
    return missing


if __name__ == "__main__":
    observed = [100, 102, 102, 103, 103, 105]
    print("records", len(observed))
    print("unique", len(set(observed)))
    print("gaps", gaps(100, 105, observed))
    print("large_empty", gaps(0, 1_000_000_000_000, []))
