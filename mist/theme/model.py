"""Validated materials for both modes and each rendering target."""
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import re
import tomllib

DEFAULTS = Path(__file__).with_name("defaults.toml")


@dataclass(frozen=True)
class Material:
    background: str
    opacity: Decimal

    @property
    def rgb(self):
        return tuple(bytes.fromhex(self.background[1:]))

    @property
    def alpha(self):
        return int((self.opacity * 255).to_integral_value(rounding=ROUND_HALF_UP))


@dataclass(frozen=True)
class Modes:
    dark: Material
    light: Material


@dataclass(frozen=True)
class Selection:
    dark: str
    light: str


@dataclass(frozen=True)
class Theme:
    selection: Selection
    terminal: Modes
    qt_menu: Modes
    window: Modes
    settings: Modes
    calculator: Modes
    decoration: Modes
    plasma: Modes
    notification: Modes
    fcitx: Modes
    menu_radius: int
    decoration_radius: int
    opaque_opacity: Decimal
    panel_radius: int
    dock_radius: int
    dialog_radius: int
    krunner_radius: int


def fields(table, prefix, *names):
    if not isinstance(table, dict):
        raise ValueError(f'{prefix.rstrip(".")} must be a table')
    for name in names:
        if name not in table:
            raise ValueError(f'missing {prefix}{name}')
    for name in table:
        if name not in names:
            raise ValueError(f'unknown key {prefix}{name}')


def opacity(value, key):
    if type(value) is int:
        value = Decimal(value)
    if not isinstance(value, Decimal) or not value.is_finite() or not 0 <= value <= 1:
        raise ValueError(f'{key} must be a finite number in [0, 1]')
    return value


def radius(value, key, maximum):
    if type(value) is not int or not 1 <= value <= maximum:
        raise ValueError(f'{key} must be an integer in [1, {maximum}]')
    return value


def rgb_hex(color, key):
    if not isinstance(color, str) or not re.fullmatch(r'#[0-9a-fA-F]{6}', color):
        raise ValueError(f'{key} must be #RRGGBB')
    return color


def material(table, key):
    fields(table, key + '.', 'background', 'opacity')
    color = rgb_hex(table['background'], key + '.background')
    return Material(color, opacity(table['opacity'], key + '.opacity'))


def load(source: Path) -> Theme:
    try:
        with source.open('rb') as stream:
            data = tomllib.load(stream, parse_float=Decimal)
        # Existing schema 1 files predate the optional selection palette.
        if 'selection' not in data and source.resolve() != DEFAULTS.resolve():
            with DEFAULTS.open('rb') as stream:
                data['selection'] = tomllib.load(stream)['selection']
        roles = ('terminal', 'qt_menu', 'window', 'settings', 'calculator',
                 'decoration', 'plasma', 'notification', 'fcitx')
        fields(data, '', 'schema_version', 'selection', *roles)
        fields(data['selection'], 'selection.', 'dark', 'light')
        selection = Selection(**{mode: rgb_hex(value, 'selection.' + mode)
                                 for mode, value in data['selection'].items()})
        version = data['schema_version']
        if type(version) is not int or version != 1:
            raise ValueError('schema_version must be integer 1')
        # The north panel is 30 logical pixels tall.
        radii = {'panel_radius': 15, 'dock_radius': 32, 'dialog_radius': 32, 'krunner_radius': 32}
        extras = {'qt_menu': ('radius',), 'decoration': ('radius',),
                  'plasma': ('opaque_opacity', *radii)}
        modes = {}
        for role in roles:
            table = data[role]
            fields(table, role + '.', 'dark', 'light', *extras.get(role, ()))
            modes[role] = Modes(material(table['dark'], role + '.dark'),
                                material(table['light'], role + '.light'))
        sizes = {key: radius(data['plasma'][key], 'plasma.' + key, limit)
                 for key, limit in radii.items()}
        return Theme(**modes, **sizes, selection=selection,
                     menu_radius=radius(data['qt_menu']['radius'], 'qt_menu.radius', 32),
                     # The 32 px mask tile must retain a stretchable center.
                     decoration_radius=radius(data['decoration']['radius'], 'decoration.radius', 15),
                     opaque_opacity=opacity(data['plasma']['opaque_opacity'], 'plasma.opaque_opacity'))
    except ValueError as exc:
        raise ValueError(f'{source}: {exc}') from exc
