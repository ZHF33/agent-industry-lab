"""Allocate a demand through a fixed priority list without changing stock."""


def allocate(lots, demand):
    remaining = demand
    picks = []
    for expiry, identity, available in sorted(lots):
        quantity = min(available, remaining)
        if quantity:
            picks.append((identity, quantity))
        remaining -= quantity
    return picks, remaining


if __name__ == "__main__":
    lots = [(25, "B", 5), (24, "A", 3)]
    for demand in (9, 4, 0):
        picks, shortage = allocate(lots, demand)
        print(f"demand={demand} picks={picks} shortage={shortage}")
