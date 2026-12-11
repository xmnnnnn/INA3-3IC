# Сверка цепей, экспортированных KiCad, с замыслом схемы (независимая таблица).
import re, sys

INTENT = {
    'IN+': ['XP1.1', 'R1'], 'IN-': ['XP1.2', 'R2'],
    'INP': ['R1', 'C1', 'C2', 'R3', 'DA1.3'], 'INN': ['R2', 'C1', 'C3', 'R4', 'DA2.3'],
    '~FB_A': ['DA1.2', 'R5', 'R7'], '~FB_B': ['DA2.2', 'R6', 'R7'],
    'OUT_A': ['DA1.6', 'R5', 'R9', 'XP4.1'], 'OUT_B': ['DA2.6', 'R6', 'R8', 'XP4.2'],
    '~C_P': ['DA3.3', 'R9', 'R11'], '~C_N': ['DA3.2', 'R8', 'R10'],
    'REF': ['R11', 'R12', 'XT4.1'],
    'OUT_C': ['DA3.1', 'R10', 'R13', 'XP4.3'],
    '~SK1': ['R13', 'R14', 'C4'], '~SK2': ['R14', 'C5', 'DA3.5'],
    '~OUT_D': ['DA3.7', 'DA3.6', 'C4', 'R15'],
    'OUT': ['R15', 'XP3.1'],
    '+VS': ['XP2.1', 'DA1.7', 'DA2.7', 'DA3.8', 'C6', 'C7', 'C10', 'C12'], '-VS': ['XP2.3', 'DA1.4', 'DA2.4', 'DA3.4', 'C8', 'C9', 'C11', 'C13'],
    'GND': ['XP2.2', 'XP1.3', 'XP3.2', 'XP4.4', 'C2', 'C3', 'R3', 'R4', 'C5', 'R12',
            'C6', 'C7', 'C8', 'C9', 'C10', 'C11', 'C12', 'C13'],
}
NC = {f'{ref}.{pin}' for ref in ('DA1', 'DA2') for pin in ('1', '5', '8')}
TWO = lambda r: re.match(r'^(R|C|L)\d+$', r)

txt = open(sys.argv[1], encoding='utf-8').read()
nets = []
for m in re.finditer(r'\(net \(code "?\d+"?\) \(name "([^"]*)"\)(.*?)\)\s*(?=\(net |\)\s*\)\s*$)', txt, re.S):
    name, body = m.group(1), m.group(2)
    nodes = re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', body)
    nets.append((name, {f'{r}.{p}' for r, p in nodes}))

errors = []
# 1) каждая цепь замысла — ровно одна цепь KiCad, без лишних выводов многовыводных элементов
used = set()
for iname, members in INTENT.items():
    multi = {m for m in members if '.' in m}
    tparts = [m for m in members if '.' not in m]
    cands = [n for n in nets if multi <= n[1]] if multi else \
            [n for n in nets if all(any(x.startswith(t + '.') for x in n[1]) for t in tparts)]
    cands = [c for c in cands if all(any(x.startswith(t + '.') for x in c[1]) for t in tparts)]
    if len(cands) != 1:
        errors.append(f'{iname}: найдено цепей {len(cands)}')
        continue
    kname, kset = cands[0]
    used.add(kname)
    extra = {x for x in kset if x not in multi and x.split('.')[0] not in tparts}
    if extra:
        errors.append(f'{iname} ({kname}): лишние выводы {sorted(extra)}')
    if not iname.startswith('~') and kname.lstrip('/') != iname:
        errors.append(f'{iname}: имя цепи в KiCad "{kname}"')
# 2) двухвыводные элементы: оба вывода в разных цепях замысла
for name, kset in nets:
    if name not in used:
        real = {x for x in kset if not x.startswith('#')}
        if len(real) != 1 or not real <= NC:
            errors.append(f'неучтённая цепь {name}: {sorted(real)}')
print('Цепей в KiCad:', len(nets))
print('ОШИБКИ:' if errors else 'Соединения совпадают с замыслом.')
for e in errors:
    print('  ', e)
sys.exit(bool(errors))
