def light_runs(colors):
    if not colors:
        return []

    runs = []
    previous = colors[0]
    count = 1
    for color in colors[1:]:
        if color == previous:
            count += 1
        else:
            runs.append((previous, count))
            previous = color
            count = 1
    runs.append((previous, count))
    return runs
