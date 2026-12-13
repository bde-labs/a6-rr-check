"""Check one saved A6 presentation line."""


def survey(entries: list[tuple[str, bool, bool]]) -> bool:
    for name, is_dir, is_symlink in entries:
        if is_symlink:
            return False
    return True


def address_ok(value: str) -> bool:
    if ':' not in value or any(c not in '0123456789abcdefABCDEF:.' for c in value):
        return False
    if value.count('::') > 1 or ':::' in value:
        return False
    compressed = '::' in value
    parts = value.split('::') if compressed else [value]
    groups = []
    for part in parts:
        if part:
            groups.extend(part.split(':'))
    count = 0
    for i, group in enumerate(groups):
        if '.' in group:
            octets = group.split('.')
            if i != len(groups) - 1 or len(octets) != 4 or value.endswith('::'):
                return False
            if any(not x or len(x) > 3 or any(c not in '0123456789' for c in x) or int(x) > 255 for x in octets):
                return False
            count += 2
        else:
            if not group or len(group) > 4 or any(c not in '0123456789abcdefABCDEF' for c in group):
                return False
            count += 1
    if not compressed and (value.startswith(':') or value.endswith(':')):
        return False
    return count < 8 if compressed else count == 8


def scan_name(token: str) -> tuple:
    labels = []
    label = []
    quoted = False
    i = 0
    while i < len(token):
        c = token[i]
        if c == '"':
            quoted = not quoted
            i += 1
            continue
        decimal_escape = False
        if c == '\\':
            i += 1
            if i == len(token):
                return None, 'bad-escape'
            c = token[i]
            if c in '0123456789':
                digits = token[i:i + 3]
                if len(digits) != 3 or any(d not in '0123456789' for d in digits) or int(digits) > 255:
                    return None, 'bad-escape'
                c = chr(int(digits))
                decimal_escape = True
                i += 2
        elif c == '.' and not quoted:
            if not label:
                if i == 0 and len(token) == 1:
                    return '.', None
                return None, 'bad-name'
            labels.append(label)
            label = []
            i += 1
            continue
        if (ord(c) > 127 and not decimal_escape) or c == ' ':
            return None, 'bad-name'
        label.append(ord(c))
        i += 1
    if quoted or label or not labels or any(len(x) > 63 for x in labels) or sum(len(x) + 1 for x in labels) + 1 > 255:
        return None, 'bad-name'
    allowed = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_'
    return '.'.join(''.join(chr(n) if chr(n) in allowed else '\\%03d' % n for n in label) for label in labels) + '.', None


def check(data: bytes) -> tuple[str, int]:
    if len(data) > 2048:
        return 'error too-large\n', 1
    try:
        line = data.decode('utf-8')
    except UnicodeDecodeError:
        return 'error bad-encoding\n', 1
    if '\x00' in line:
        return 'error bad-encoding\n', 1
    if line.endswith('\n'):
        line = line[:-1]
    if '\n' in line or '\r' in line:
        return 'error extra-line\n', 1
    if any(c in line for c in '();'):
        return 'error bad-shape\n', 1
    tokens = []
    token = ''
    quoted = False
    escaped = False
    active = False
    for c in line:
        if c in ' \t' and not quoted and not escaped:
            if active:
                tokens.append(token)
                token = ''
                active = False
            continue
        active = True
        token += c
        if c == '"' and not escaped:
            quoted = not quoted
        if c == '\\' and not escaped:
            escaped = True
        else:
            escaped = False
    if active:
        tokens.append(token)
    if not tokens:
        return 'error bad-shape\n', 1
    first = tokens[0]
    if first.lower() == 'a6':
        tokens.pop(0)
    elif first and all(c.isascii() and c.isalnum() for c in first) and any(c.isascii() and c.isalpha() for c in first):
        return 'error bad-type\n', 1
    if not tokens:
        return 'error bad-shape\n', 1
    raw = tokens[0]
    if not 1 <= len(raw) <= 4 or any(c not in '0123456789' for c in raw) or int(raw) > 128:
        return 'error bad-length\n', 1
    length = int(raw)
    fields = tokens[1:]
    if (length == 0 and len(fields) != 1) or (0 < length < 128 and len(fields) != 2) or (length == 128 and len(fields) not in (1, 2)):
        return 'error bad-shape\n', 1
    has_address = not (length == 128 and len(fields) == 1)
    has_name = length != 0
    address = fields[0] if has_address else '-'
    name = fields[-1] if has_name else '-'
    if has_address and not address_ok(address):
        return 'error bad-address\n', 1
    if has_name:
        name, error = scan_name(name)
        if error:
            return 'error ' + error + '\n', 1
    return 'length: %d\naddress: %s\nname: %s\n' % (length, address, name), 0
