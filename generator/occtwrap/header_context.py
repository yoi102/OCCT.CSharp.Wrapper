"""Explicit include prerequisites for upstream headers that need caller context."""


def prerequisites(config: dict, discovery: dict) -> dict[str, list[str]]:
    result = {}
    known = {h['include'] for h in discovery['headers']}
    for header in discovery['headers']:
        names = [*config.get('package_prerequisites', {}).get(header['package'], []),
                 *config.get('header_prerequisites', {}).get(header['include'], [])]
        names = list(dict.fromkeys(name for name in names if name != header['include']))
        if set(names) - known:
            raise ValueError('Unknown indexed header prerequisite: ' + header['include'])
        if names:
            result[header['include']] = names
    return result


def ordered_headers(names: list[str], dependencies: dict[str, list[str]]) -> list[str]:
    result, visiting, complete = [], set(), set()
    def visit(name):
        if name in visiting:
            raise ValueError('Cyclic header prerequisite: ' + name)
        if name in complete:
            return
        visiting.add(name)
        for dependency in dependencies.get(name, []):
            visit(dependency)
        visiting.remove(name)
        complete.add(name)
        result.append(name)
    for name in names:
        visit(name)
    return result
