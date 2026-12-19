from collections import deque


def delivery_steps(grid):
    if grid[0][0] == "#" or grid[-1][-1] == "#":
        return -1

    rows, cols = len(grid), len(grid[0])
    queue = deque([(0, 0, 0)])
    visited = {(0, 0)}
    while queue:
        row, col, steps = queue.popleft()
        if (row, col) == (rows - 1, cols - 1):
            return steps
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            r, c = row + dr, col + dc
            if not (0 <= r < rows and 0 <= c < cols):
                continue
            if grid[r][c] == "." and (r, c) not in visited:
                visited.add((r, c))
                queue.append((r, c, steps + 1))
    return -1
