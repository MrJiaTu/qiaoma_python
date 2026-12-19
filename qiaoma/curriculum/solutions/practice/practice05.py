def song_requests(slips):
    requests = {}
    for slip in slips:
        name = slip.strip().lower()
        if name:
            requests[name] = requests.get(name, 0) + 1
    return requests
