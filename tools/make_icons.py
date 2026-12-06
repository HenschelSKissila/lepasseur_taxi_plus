# -*- coding: utf-8 -*-
"""Régénère les icônes de l'application à partir de public/img/logo-full.png (Pillow seul, sans numpy).

Les icônes sont sur fond BLANC et le logo occupe toute la surface utile, au lieu de
l'ancienne petite plaque blanche entourée d'une large bande verte (logo illisible
sur l'écran d'accueil).

Usage : python tools/make_icons.py [chemin/vers/logo-symbole.png]
"""
import os
import sys
from PIL import Image, ImageChops, ImageDraw, ImageFilter

APP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(APP, "public", "img", "logo-full.png")
I = os.path.join(APP, "public", "icons")
BLANC = (255, 255, 255, 255)


def symbole():
    """Symbole (épingle + taxi) recadré au plus près, fond blanc rendu transparent."""
    im = Image.open(SRC).convert("RGB")
    fond = Image.new("RGB", im.size, (255, 255, 255))
    diff = ImageChops.difference(im, fond).convert("L").point(lambda v: 255 if v > 22 else 0)
    # Logo complet : on ne garde que le symbole, au-dessus de la première bande blanche
    # horizontale qui le sépare du texte « LE PASSEUR ».
    x0, y0, x1, y1 = diff.getbbox()
    vide = lambda y: diff.crop((0, y, im.width, y + 1)).getbbox() is None
    for y in range(y0 + 60, y1 - 8):
        if all(vide(y + k) for k in range(8)):
            y1 = y
            break
    im = im.crop(diff.crop((0, 0, im.width, y1)).getbbox())
    # Alpha : opaque là où il y a de l'encre, transition douce sur le blanc (anti-crénelage)
    gris = ImageChops.difference(im, Image.new("RGB", im.size, (255, 255, 255))).convert("L")
    alpha = gris.point(lambda v: min(255, v * 6))
    out = im.convert("RGBA")
    out.putalpha(alpha)
    return out


S = symbole()


def tuile(t, largeur=0.86, arrondi=0.22, plein=False):
    """Icône t×t : fond blanc, symbole centré occupant `largeur` de la largeur."""
    ss = 4 * t
    out = Image.new("RGBA", (ss, ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    if plein:
        d.rectangle([0, 0, ss, ss], fill=BLANC)
    else:
        d.rounded_rectangle([0, 0, ss - 1, ss - 1], radius=int(ss * arrondi), fill=BLANC)
    k = min(ss * largeur / S.width, ss * 0.80 / S.height)
    s = S.resize((round(S.width * k), round(S.height * k)), Image.LANCZOS)
    # léger décalage vers le haut : l'ombre de la route alourdit visuellement le bas
    out.alpha_composite(s, ((ss - s.width) // 2, (ss - s.height) // 2 - int(ss * 0.01)))
    return out.resize((t, t), Image.LANCZOS)


def nettete(img):
    return img.filter(ImageFilter.UnsharpMask(radius=1.2, percent=60, threshold=2))


def opt(img, path, rgb=False):
    img = nettete(img)
    if rgb:
        img = img.convert("RGB")
    img.save(path, optimize=True)


# Icônes « any » (navigateur, PWABuilder, Windows) : carré arrondi blanc, logo à 86 %
for n in (48, 72, 96, 128, 144, 152, 192, 256, 384, 512):
    opt(tuile(n), f"{I}/icon-{n}.png")

# Icônes « maskable » (Android) : le lanceur découpe un cercle de 80 % du côté.
# Symbole ≈ 1,66:1 → largeur max 0,68 pour que ses coins restent dans la zone sûre.
for n in (192, 512):
    opt(tuile(n, largeur=0.68, plein=True), f"{I}/icon-maskable-{n}.png", rgb=True)

# iOS (iOS arrondit lui-même les coins) et fiches des stores : carré plein blanc
opt(tuile(180, largeur=0.84, plein=True), f"{I}/apple-touch-icon.png", rgb=True)
opt(tuile(512, largeur=0.84, plein=True), f"{I}/icon-store-512.png", rgb=True)
opt(tuile(1024, largeur=0.84, plein=True), f"{I}/icon-store-1024.png", rgb=True)
print("icônes régénérées depuis", SRC, "— symbole", S.size)
