"""Clock styles for the multi-style clock app."""

from .base import ClockStyle
from .binary import BinaryClock
from .text import TextClock
from .analog import AnalogClock
from .starfield import StarfieldClock
from .matrix import MatrixClock
from .particles import ParticlesClock
from .fade import FadeClock
from .slide import SlideClock
from .flip import FlipClock

# All available clock styles
ALL_STYLES = [
    BinaryClock,
    TextClock,
    AnalogClock,
    StarfieldClock,
    MatrixClock,
    ParticlesClock,
    FadeClock,
    SlideClock,
    FlipClock,
]

__all__ = [
    'ClockStyle',
    'BinaryClock',
    'TextClock',
    'AnalogClock',
    'StarfieldClock',
    'MatrixClock',
    'ParticlesClock',
    'FadeClock',
    'SlideClock',
    'FlipClock',
    'ALL_STYLES',
]
