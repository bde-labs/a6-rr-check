"""Command line interface."""
import os
import sys

from . import check


def main() -> int:
    args = sys.argv[1:]
    if len(args) == 1 and args[0] in ('-h', '--help'):
        sys.stdout.write('usage: a6-rr-check <file>\n')
        return 0
    if len(args) != 1 or not args[0] or args[0].startswith('-') or any(c in args[0] for c in '\n\r\x00'):
        sys.stderr.write('a6-rr-check: usage error\n')
        return 2
    try:
        fd = os.open(args[0], os.O_RDONLY)
        try:
            data = os.read(fd, 2049)
        finally:
            os.close(fd)
    except OSError:
        sys.stderr.write('a6-rr-check: unreadable\n')
        return 2
    output, status = check(data)
    sys.stdout.write(output)
    return status


if __name__ == '__main__':
    sys.exit(main())
