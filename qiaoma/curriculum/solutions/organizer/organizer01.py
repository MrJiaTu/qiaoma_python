def folder_for(name):
    _, dot, extension = name.rpartition(".")
    if dot and extension.lower() in ("jpg", "jpeg", "png"):
        return "图片"
    if dot and extension.lower() in ("pdf", "docx", "txt"):
        return "文档"
    return "其他"


def available_name(name, taken):
    stem, dot, extension = name.rpartition(".")
    if not dot:
        stem, extension = name, ""
    candidate = name
    index = 1
    while candidate in taken:
        candidate = f"{stem}_{index}{dot}{extension}"
        index += 1
    return candidate


def plan_files(names, existing):
    occupied = {folder: files.copy() for folder, files in existing.items()}
    plan = []
    for name in names:
        folder = folder_for(name)
        taken = occupied.setdefault(folder, set())
        target = available_name(name, taken)
        taken.add(target)
        plan.append(f"{folder}/{target}")
    return plan
