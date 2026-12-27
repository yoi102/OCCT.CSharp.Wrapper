"""Compiler-reported system include search order.

Windows production flags carry the SDK roots as explicit -isystem options.
Linux sysroot builds rely on the driver's implicit search list instead, so the
actual order is read from the frozen compiler with the same flags. A header is
then the first match in that order, exactly as the preprocessor resolves it.
"""
from pathlib import Path
import subprocess

BEGIN = '#include <...> search starts here:'
END = 'End of search list.'


def explicit_dirs(flags: list[str]) -> list[Path]:
    return [Path(flags[i + 1]) for i, flag in enumerate(flags[:-1]) if flag == '-isystem']


def search_dirs(clang: str, flags: list[str], environment=None) -> list[Path]:
    command = [str(clang), *flags, '-x', 'c++', '-E', '-v', '-']
    process = subprocess.run(command, input=b'', stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                             env=environment, check=False, timeout=120)
    if process.returncode:
        raise ValueError('Compiler include search query failed: ' + process.stderr.decode('utf-8', 'replace')[-400:])
    lines = process.stderr.decode('utf-8', 'replace').splitlines()
    if BEGIN not in lines or END not in lines:
        raise ValueError('Compiler did not report its include search list')
    rows = lines[lines.index(BEGIN) + 1:lines.index(END)]
    directories = [Path(row.strip()).resolve(strict=True) for row in rows if row.strip()]
    if not directories:
        raise ValueError('Compiler reported an empty include search list')
    return directories


def first_match(directories: list[Path], name: str) -> Path:
    for directory in directories:
        if (directory / name).is_file():
            return (directory / name).resolve()
    raise ValueError('System header is not on the compiler include search list: ' + name)


def sysroot(flags: list[str]) -> Path:
    roots = [Path(flag[len('--sysroot='):]) for flag in flags if flag.startswith('--sysroot=')]
    if len(roots) != 1:
        raise ValueError('Linux production flags require exactly one --sysroot')
    return roots[0].resolve(strict=True)
