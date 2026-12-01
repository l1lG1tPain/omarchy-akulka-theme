"""Превращает свежий AkulkaHub в CatHub: тот же движок, маскот — котёнок."""
import os, re

PINK = "f27aa8"
SPRITE = '''SPRITE = [
    "..C.......PP.PP.......",
    ".CnC.....CPPpPP.......",
    ".CCCCCCCCCPP.PP.......",
    "CCcCCcCcCCCcC.........",
    "CCCCCCCCCCCCC.........",
    "CCeeCCCCCeeCC......CC.",
    "CCeeCCCCCeeCC.......CC",
    "CwwwwwnwwwwwC.......CC",
    ".wwwwwwwwwww.......CC.",
    "..CCCCCCCCCCCCCCCCCC..",
    "..CcCCcCCCCCCcCCCCC...",
    "..ww.ww......ww.ww....",
]'''
COLORS = ('SEASON_COLORS = {"C": (195, 178, 160), "c": (125, 111, 99), "w": (247, 239, 231), "e": (27, 23, 18), '
          '"n": (229, 143, 168), "P": (242, 122, 168), "p": (185, 74, 116), ')
PHRASES = [("AkulkaHub", "CatHub"), ("akulkahub", "cathub"), ("🦈", "🐈"),
           ("Ночная акула", "Ночной котёнок"), ("ночная акула", "ночной котёнок"),
           ("Твоя акула", "Твой котёнок"), ("акула, q — выход", "котёнок, q — выход"),
           ("Акула плавает", "Котёнок плавает"), ("пиксельная акула", "пиксельный котёнок"),
           ("цвет акулы", "цвет котёнка"), ("скин акулы", "скин котёнка"),
           ("Акула в цвете", "Котёнок в цвете"), ("у CatHub акула всегда синяя", "маскот CatHub")]


def sub(path, pattern, new):
    text = open(path, encoding="utf-8").read()
    text, n = re.subn(pattern, lambda m: new, text, count=1, flags=re.S | re.M)
    if not n:
        raise SystemExit(f"✖ шаблон изменился, обнови catify.py: {pattern}")
    open(path, "w", encoding="utf-8").write(text)


def catify(root):
    brand = os.path.join(root, "scripts", "brand.py")
    sub(brand, r"^SPRITE = \[.*?^\]", SPRITE)
    sub(brand, r"^SEASON_COLORS = \{", COLORS)
    sub(brand, r'return "85a9c6"', f'return "{PINK}"')
    conf = os.path.join(root, "kit.conf")
    text = open(conf, encoding="utf-8").read()
    open(conf, "w", encoding="utf-8").write(re.sub(r"^(COLOR_\w+=)\w+", rf"\g<1>{PINK}", text, flags=re.M))
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in (".git", "desktop")]  # виджеты общие для обоих хабов
        for f in files:
            path = os.path.join(base, f)
            try:
                text = open(path, encoding="utf-8", newline="").read()
            except UnicodeDecodeError:
                continue
            new = text
            for old, repl in PHRASES:
                new = new.replace(old, repl)
            if new != text:
                open(path, "w", encoding="utf-8", newline="").write(new)
    os.remove(os.path.join(root, ".akulkahub"))
    with open(os.path.join(root, ".cathub"), "w", encoding="utf-8") as f:
        f.write("Хаб создан из шаблона CatHub.\n")
