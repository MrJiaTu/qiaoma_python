def bird_rank(records):
    sightings = {}
    for name, bird in records:
        sightings.setdefault(name, set()).add(bird)

    ranking = [(name, len(birds)) for name, birds in sightings.items()]
    return sorted(ranking, key=lambda pair: (-pair[1], pair[0]))
