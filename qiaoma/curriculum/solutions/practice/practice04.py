def best_streak(counts, goal):
    current = longest = 0
    for count in counts:
        if count >= goal:
            current += 1
            longest = max(longest, current)
        else:
            current = 0
    return longest
