def canvas(actions):
    visible = []
    undone = []
    for action in actions:
        if action == "撤销":
            if visible:
                undone.append(visible.pop())
        elif action == "重做":
            if undone:
                visible.append(undone.pop())
        else:
            visible.append(action)
            undone.clear()
    return visible
