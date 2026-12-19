def refill_at(water, needs):
    for number, amount in enumerate(needs, start=1):
        if water < amount:
            return number
        water -= amount
    return 0
