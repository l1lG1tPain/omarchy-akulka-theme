#!/usr/bin/env python3
"""Пишет логотип «О системе»: акула кита (с сезонным скином) и надпись OMARCHY / KULKA."""
import os, sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from akulka_sessions import HUB

# Свой kit важнее выбранного хаба: логотип остаётся акульим.
OWN = os.path.expanduser("~/kit")
HUB = OWN if os.path.isdir(OWN) else HUB

sys.path.insert(0, os.path.join(HUB, "scripts"))
from brand import sprite

WIDTH = 54
CHARS = {"B": "█", "L": "█", "D": "▓", "r": "▓", "R": "█", "H": "░", "W": "░", "V": "▒",
         "C": "█", "c": "▓", "w": "░", "n": "▒", "P": "▓", "p": "▓"}
# Буквы в духе шрифта Omarchy: скошенные верхние углы и «ножки».
FONT = {
    "O": ["▄████▄", "██  ██", "██  ██", "██  ██", "▀████▀"],
    "M": ["▄██████▄", "██ ██ ██", "██ ██ ██", "██ ██ ██", "▀█ ██ █▀"],
    "A": ["▄█████", "██  ██", "██▄▄██", "██▀▀██", "██  █▀"],
    "R": ["▄█████", "██  ██", "██▄▄█▀", "██▀▀█▄", "██  █▀"],
    "C": ["▄█████", "██  ██", "██    ", "██  ▄▄", "▀████▀"],
    "H": ["▄█  █▄", "██  ██", "██▄▄██", "██▀▀██", "▀█  █▀"],
    "Y": ["▄█  █▄", "██  ██", "▀█▄▄██", "    ██", "▀████▀"],
    "K": ["▄█  █▄", "██ ▄█▀", "█████ ", "██ ▀█▄", "▀█  █▀"],
    "U": ["▄█  █▄", "██  ██", "██  ██", "██  ██", "▀████▀"],
    "L": ["▄█    ", "██    ", "██    ", "██  ▄▄", "▀████▀"],
}


def centered(lines):
    pad = " " * ((WIDTH - max(map(len, lines))) // 2)
    return [(pad + line).rstrip() for line in lines]


def word(text):
    return centered([" ".join(FONT[c][i] for c in text) for i in range(5)])


rows = [r for r in sprite() if r.strip(".S")]
art = centered(["".join(CHARS.get(c, " ") * 2 for c in r) for r in rows])
logo = art + [("▁▂▃▂" * 14)[:WIDTH]] + word("OMARCHY") + [""] + word("KULKA")
with open(os.path.expanduser("~/.config/omarchy/branding/about.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(logo) + "\n")
