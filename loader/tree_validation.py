def verify_tree(tree):
    parents = {n[0]: n[1] for n in tree}
    if len(parents) != len(tree):
        raise ValueError("duplicate")
    for n in parents:
        seen = set()
        while n:
            if n in seen or n not in parents:
                raise ValueError("invalid tree")
            seen.add(n)
            n = parents[n]
