def monthly_totals(entries, month):
    income = expense = 0
    for day, _category, amount in entries:
        if day[:7] != month:
            continue
        if amount > 0:
            income += amount
        elif amount < 0:
            expense -= amount
    return income, expense, income - expense


def spending_by_category(entries, month):
    totals = {}
    for day, category, amount in entries:
        if day[:7] == month and amount < 0:
            totals[category] = totals.get(category, 0) - amount
    return totals


def over_budget(entries, month, limits):
    spending = spending_by_category(entries, month)
    excess = []
    for category, limit in limits.items():
        cost = spending.get(category, 0)
        if cost > limit:
            excess.append((category, cost - limit))
    return sorted(excess, key=lambda item: (-item[1], item[0]))
