def student_total(marks):
    if None in marks:
        return None
    return sum(marks)


def rank_class(scores):
    participants = []
    for name, marks in scores.items():
        total = student_total(marks)
        if total is not None:
            participants.append((name, total))
    participants.sort(key=lambda item: (-item[1], item[0]))
    ranking = []
    previous = None
    for index, (name, total) in enumerate(participants, start=1):
        if total != previous:
            rank = index
            previous = total
        ranking.append((rank, name, total))
    return ranking


def makeup_lists(scores):
    result = {"语文": [], "数学": [], "英语": []}
    for name in sorted(scores):
        for subject, mark in zip(result, scores[name]):
            if mark is None or mark < 60:
                result[subject].append(name)
    return result
