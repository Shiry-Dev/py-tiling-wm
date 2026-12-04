import json
from pathlib import Path

MODS = {'alt': 1, 'ctrl': 2, 'shift': 4, 'win': 8}
NOREPEAT = 0x4000
KEYS = {'space': 32, 'left': 37, 'up': 38, 'right': 39, 'down': 40} | {f'f{i}': 111 + i for i in range(1, 25)}
AXES = ('horizontal', 'vertical')
DIRECTIONS = ('left', 'right', 'up', 'down')
SIMPLE_ACTIONS = ('quit', 'toggle', 'floating', 'fullscreen')


def key_code(name):
    if name in KEYS:
        return KEYS[name]
    if len(name) == 1 and name.isascii() and name.isalnum():
        return ord(name.upper())
    raise ValueError(f'Tecla invalida: {name}')


def check_command(command):
    parts = command.split()
    if not parts:
        raise ValueError('Comando vazio')
    action, args = parts[0], parts[1:]
    ok = False
    if action in SIMPLE_ACTIONS:
        ok = not args
    elif action == 'split':
        ok = len(args) == 1 and args[0] in AXES
    elif action in ('focus', 'move'):
        ok = len(args) == 1 and args[0] in DIRECTIONS
    elif action == 'resize':
        try:
            ok = len(args) == 2 and args[0] in ('width', 'height') and float(args[1]) == float(args[1])
        except ValueError:
            ok = False
    if not ok:
        raise ValueError(f'Comando invalido: {command}')


def load(path):
    """Read and validate config.json. Adds 'hotkeys': [(mask, vk, command, label)]."""
    cfg = json.loads(Path(path).read_text(encoding='utf-8'))
    cfg['inner_gap'] = int(cfg['inner_gap'])
    cfg['outer_gap'] = int(cfg['outer_gap'])
    cfg['poll_ms'] = int(cfg['poll_ms'])
    if min(cfg['inner_gap'], cfg['outer_gap']) < 0 or cfg['poll_ms'] < 100 or cfg['default_split'] not in AXES:
        raise ValueError('Configuracao invalida')
    if not isinstance(cfg['exclude_classes'], list):
        raise ValueError('exclude_classes deve ser uma lista')
    base = cfg['modifier']
    if not isinstance(base, list) or any(m not in MODS for m in base):
        raise ValueError('modifier invalido')
    hotkeys, seen = [], set()
    for binding, command in cfg['bindings'].items():
        parts = binding.lower().split('+')
        if any(m not in MODS for m in parts[:-1]):
            raise ValueError(f'Modificador invalido em: {binding}')
        mask = NOREPEAT
        for m in base + parts[:-1]:
            mask |= MODS[m]
        vk = key_code(parts[-1])
        check_command(command)
        if (mask, vk) in seen:
            raise ValueError(f'Atalho duplicado: {binding}')
        seen.add((mask, vk))
        hotkeys.append((mask, vk, command, binding))
    cfg['hotkeys'] = hotkeys
    return cfg
