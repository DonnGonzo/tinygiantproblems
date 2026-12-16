# Junk in the fur: 24 silly finds hidden in Mossback's coat, plus the Guild
# House curio cabinet that shows off the collection.
# Run:  blender -b -P junk.py [-- render]
# Each item is authored in Unity-local metres (x right, y up, z forward),
# standing on y = 0 and about 1 m across; Unity scales it to the item's size.
# Objects are named  Junk_<Key>__<Mat>__<RRGGBB>_<smooth%>_<emission x10>.
import bpy, math, sys, os
sys.path.append(os.path.dirname(__file__))
import importlib, gh_lib
importlib.reload(gh_lib)
from gh_lib import *
from mathutils import Vector, Matrix

ROOT = "D:/Unity Games/tiny-giant-problems"
PALETTE.update({
    "Duck": ("FFD23F", .35, 0), "Beak": ("F28A1F", .35, 0), "White": ("F4F1EA", .3, 0), "Black": ("1C1C1F", .5, 0),
    "SockRed": ("D6453D", .1, 0), "SockCream": ("F0E3C4", .1, 0), "Silver": ("C9CED3", .8, 0),
    "Bread": ("E3B36B", .1, 0), "Crust": ("B07A3B", .1, 0), "Cheese": ("F5C842", .2, 0), "Pickle": ("6E9B3A", .3, 0),
    "BootLeather": ("6B4127", .3, 0), "Sole": ("2E2622", .2, 0), "KiteRed": ("E0453A", .2, 0), "KiteYellow": ("F6CF46", .2, 0),
    "KiteBlue": ("3F7FD1", .2, 0), "Sail": ("F7F3E6", .1, 0), "Hull": ("C2512F", .35, 0), "Porcelain": ("F7F6F2", .7, 0),
    "TeaBlue": ("3D6FB8", .6, 0), "Tea": ("7A4A1F", .6, 0), "TentOrange": ("EE8A2F", .15, 0), "TentDark": ("8F4A1A", .15, 0),
    "BottleGlass": ("6FB59A", .9, .05), "Cork": ("A6794B", .1, 0), "GnomeBlue": ("3A64B5", .3, 0), "GnomeRed": ("D63A33", .3, 0),
    "Skin": ("F2C29B", .25, 0), "Beard": ("F7F7F2", .1, 0), "BrassBright": ("E6B54A", .75, 0), "UmbrellaPink": ("E46CA0", .25, 0),
    "Frosting": ("FBE7EE", .3, 0), "CakePink": ("E98AAE", .25, 0), "Candle": ("8FD3F0", .3, 0), "Flame": ("FFB13B", .2, 2.0),
    "Water": ("7FC6E8", .9, .05), "Goldfish": ("FF8A2A", .5, 0), "ClockRed": ("CF3C35", .5, 0), "Royal": ("F2C53D", .85, 0),
    "Ruby": ("D11F45", .9, .2), "Sapphire": ("2E5BDB", .9, .2), "Velvet": ("6E2A7F", .1, 0), "MapPaper": ("E9D7A6", .1, 0),
    "Snow": ("FAFCFF", .3, 0), "GlobeGlass": ("BFE3F2", .95, .1), "EggShell": ("F1E9D2", .3, 0), "Speckle": ("8A6A4A", .2, 0),
    "SpeckleTeal": ("4E9C93", .2, 0), "LampBrass": ("B98A3C", .7, 0), "Moss": ("5E9A3A", .2, 0),
})


def sph(g, mat, c, r):
    blob(g, mat, c, (2 * r, 2 * r, 2 * r), 0, 2)


def ell(g, mat, c, size, sub=2):
    blob(g, mat, c, size, 0, sub)


def cone(g, mat, base, r1, r2, h, axis=(0, 1, 0), segs=16):
    cyl(g, mat, base, r1, h, segs, axis, r2)


def ring(g, mat, c, major, minor, axis=(0, 1, 0), segs=24):
    torus(g, mat, c, major, minor, axis, segs, 8)


def norm(v):
    l = math.sqrt(sum(x * x for x in v))
    return tuple(x / l for x in v)


# ---------------------------------------------------------------- the junk
def sock(g):
    # Lying on its side: leg along x, foot turning toward z.
    cyl(g, "SockCream", (-.42, .15, 0), .15, .5, 16, (1, 0, 0))
    ell(g, "SockCream", (.13, .15, .12), (.3, .28, .42))
    ell(g, "SockRed", (.13, .15, .32), (.24, .24, .16))     # toe
    ell(g, "SockRed", (-.05, .15, -.02), (.22, .26, .22))   # heel
    for x in (-.36, -.22, -.08):
        ring(g, "SockRed", (x, .15, 0), .152, .025, (1, 0, 0))
    ring(g, "SockRed", (-.43, .15, 0), .15, .03, (1, 0, 0))


def duck(g):
    ell(g, "Duck", (0, .27, .05), (.6, .46, .8))
    ell(g, "Duck", (0, .42, .42), (.18, .24, .16))          # tail flick
    sph(g, "Duck", (0, .66, -.22), .21)
    ell(g, "Beak", (0, .62, -.45), (.2, .07, .18))
    for x in (-.1, .1):
        sph(g, "Black", (x, .72, -.38), .035)
        sph(g, "White", (x, .735, -.4), .012)
    for x in (-.27, .27):
        ell(g, "Duck", (x, .3, .08), (.1, .22, .4))         # wings


def spoon(g):
    ell(g, "Silver", (0, .06, -.32), (.28, .08, .38))
    beam(g, "Silver", (0, .07, -.14), (0, .24, .12), .07, .025, (0, 1, 0))
    beam(g, "Silver", (0, .24, .12), (.05, .08, .46), .08, .025, (0, 1, 0))
    ell(g, "Silver", (.06, .07, .48), (.11, .04, .12))


def sandwich(g):
    box(g, "Crust", (-.42, 0, -.42), (.42, .1, .42), .04)
    box(g, "Bread", (-.38, .1, -.38), (.38, .11, .38), 0)
    box(g, "Cheese", (-.44, .11, -.4), (.36, .16, .44), .01)
    for x, z in ((-.2, -.1), (.12, .15), (-.05, .28), (.2, -.22)):
        cyl(g, "Pickle", (x, .16, z), .1, .03, 12)
    ell(g, "Pickle", (.1, .19, -.05), (.5, .05, .45), 1)      # lettuce
    box(g, "Crust", (-.42, .2, -.42), (.42, .3, .42), .04)
    # Bite marks on the corner.
    for k in range(3):
        sph(g, "Bread", (.36 - k * .12, .15, .4 - k * .03), .07)


def boot(g):
    box(g, "Sole", (-.18, 0, -.48), (.18, .08, .28), .04)
    ell(g, "BootLeather", (0, .2, -.22), (.36, .3, .56))
    cyl(g, "BootLeather", (0, .06, .1), .19, .62, 16)
    ring(g, "Sole", (0, .66, .1), .19, .035)
    for y in (.3, .42, .54):
        beam(g, "SockCream", (-.17, y, -.04), (.17, y + .05, -.04), .025, .02, (0, 0, 1))
    box(g, "Sole", (-.18, 0, .02), (.18, .1, .28), .03)      # heel


def kite(g):
    # Diamond standing on its tip, two colours, crossed spars, bow-tie tail.
    prism_x(g, "KiteRed", -.012, .012, [(0, .05), (.32, .62), (0, 1.05)][::-1])
    prism_x(g, "KiteYellow", -.012, .012, [(0, .05), (0, 1.05), (-.32, .62)][::-1])
    beam(g, "TimberDark", (0, .05, 0), (0, 1.05, 0), .025, .03, (1, 0, 0))
    beam(g, "TimberDark", (0, .62, -.32), (0, .62, .32), .025, .03, (1, 0, 0))
    pts = [(0, .05, 0), (.05, .02, .2), (.15, .02, .38), (.3, .02, .5)]
    for a, b in zip(pts, pts[1:]):
        beam(g, "White", a, b, .012, .012, (0, 1, 0))
    for p, m in zip(pts[1:], ("KiteBlue", "KiteRed", "KiteBlue")):
        prism_x(g, m, p[0] - .01, p[0] + .01, [(p[2] - .07, .0), (p[2] + .07, .0), (p[2], .06)][::-1])


def boat(g):
    prism_x(g, "Hull", -.16, .16, [(-.5, .18), (.5, .2), (.38, 0), (-.34, 0)][::-1], .02)
    box(g, "Plank", (-.14, .17, -.42), (.14, .2, .42), .01)
    cyl(g, "TimberDark", (0, .19, .02), .02, .72, 8)
    prism_x(g, "Sail", -.01, .01, [(.04, .27), (.04, .88), (.38, .27)][::-1])
    prism_x(g, "Sail", -.01, .01, [(-.02, .32), (-.02, .78), (-.3, .32)][::-1])
    prism_x(g, "KiteRed", -.006, .006, [(.02, .88), (.02, .98), (.16, .93)][::-1])


def teacup(g):
    cyl(g, "Porcelain", (0, 0, 0), .44, .05, 24)                    # saucer
    ring(g, "TeaBlue", (0, .045, 0), .38, .015)
    cyl(g, "Porcelain", (0, .05, 0), .2, .34, 24, (0, 1, 0), .3)
    ring(g, "TeaBlue", (0, .3, 0), .285, .02)
    cyl(g, "Tea", (0, .33, 0), .27, .03, 24)
    ring(g, "Porcelain", (0, .39, 0), .29, .025)
    ring(g, "Porcelain", (.32, .22, 0), .09, .028, (0, 0, 1))      # handle
    box(g, "Tea", (-.31, .34, -.06), (-.26, .4, .02), .01)          # the chip


def tent(g):
    prism_x(g, "TentOrange", -.5, .5, [(-.48, 0), (.48, 0), (0, .66)][::-1], .01)
    prism_x(g, "TentDark", -.52, -.5, [(-.2, 0), (.2, 0), (0, .4)][::-1])
    cyl(g, "TimberDark", (-.53, 0, 0), .02, .76, 8)
    cyl(g, "TimberDark", (.53, 0, 0), .02, .76, 8)
    beam(g, "TimberDark", (-.53, .7, 0), (.53, .7, 0), .025, .025, (0, 1, 0))
    prism_x(g, "KiteYellow", -.004, .004, [(0, .74), (0, .86), (.14, .8)][::-1])
    beam(g, "Cream", (-.53, .6, 0), (-.75, 0, -.3), .01, .01, (0, 0, 1))   # guy rope
    beam(g, "Cream", (.53, .6, 0), (.75, 0, .3), .01, .01, (0, 0, 1))
    ell(g, "TentDark", (-.85, .05, .2), (.22, .1, .3))             # sleeping bag


def bottle(g):
    cyl(g, "BottleGlass", (-.35, .16, 0), .16, .52, 20, (1, 0, 0))
    cyl(g, "BottleGlass", (.17, .16, 0), .16, .1, 20, (1, 0, 0), .07)
    cyl(g, "BottleGlass", (.27, .16, 0), .065, .14, 16, (1, 0, 0))
    cyl(g, "Cork", (.4, .16, 0), .07, .09, 12, (1, 0, 0), .06)
    cyl(g, "MapPaper", (-.28, .2, 0), .075, .4, 12, (1, 0, 0))   # the message, showing through
    ring(g, "KiteRed", (-.08, .2, 0), .078, .012, (1, 0, 0))


def gnome(g):
    for x in (-.09, .09):
        ell(g, "TimberDark", (x, .05, -.05), (.14, .1, .22))
    cone(g, "GnomeBlue", (0, .06, 0), .22, .15, .38)
    sph(g, "Skin", (0, .55, 0), .14)
    ell(g, "Beard", (0, .45, -.1), (.26, .3, .16))
    sph(g, "Skin", (0, .54, -.15), .05)
    for x in (-.06, .06):
        sph(g, "Black", (x, .6, -.12), .02)
    cone(g, "GnomeRed", (0, .62, 0), .17, .0, .44)
    ring(g, "GnomeRed", (0, .64, 0), .16, .03)
    for x in (-.2, .2):
        ell(g, "GnomeBlue", (x, .3, -.02), (.09, .22, .1))


def trumpet(g):
    y = .16
    cone(g, "BrassBright", (0, y, -.1), .045, .2, .32, (0, 0, -1))
    cyl(g, "BrassBright", (0, y, -.1), .04, .5, 12, (0, 0, 1))
    ring(g, "BrassBright", (0, y, .4), .1, .035, (1, 0, 0))
    cyl(g, "BrassBright", (0, y - .2, .4), .04, .3, 12, (0, 0, -1))
    for z in (.08, .17, .26):
        cyl(g, "BrassBright", (0, y, z), .035, .18, 10)
        cyl(g, "Porcelain", (0, y + .18, z), .04, .03, 10)
    cone(g, "Silver", (0, y, .4), .025, .05, .12, (0, 0, 1))


def umbrella(g):
    beam(g, "TimberDark", (0, .04, .3), (0, .78, -.1), .04, .04, (1, 0, 0))
    ring(g, "TimberDark", (0, .06, .43), .1, .025, (1, 0, 0))
    cone(g, "UmbrellaPink", (0, .62, -.02), .06, .52, .42)
    for k in range(8):
        a = k * math.pi / 4
        beam(g, "Black", (0, .66, -.02), (.5 * math.cos(a), 1.04, -.02 + .5 * math.sin(a)), .015, .015, (0, 1, 0))
        sph(g, "Black", (.52 * math.cos(a), 1.05, -.02 + .52 * math.sin(a)), .022)


def cake(g):
    cyl(g, "Porcelain", (0, 0, 0), .5, .04, 28)
    cyl(g, "CakePink", (0, .04, 0), .38, .14, 28)
    cyl(g, "Frosting", (0, .18, 0), .38, .12, 28)
    ring(g, "CakePink", (0, .3, 0), .37, .03)
    for k in range(10):
        a = k * math.pi / 5
        ell(g, "Frosting", (.37 * math.cos(a), .26, .37 * math.sin(a)), (.07, .1, .07))
    for k in range(3):
        a = k * 2 * math.pi / 3 + .4
        p = (.17 * math.cos(a), .3, .17 * math.sin(a))
        cyl(g, "Candle", p, .025, .2, 8)
        ell(g, "Flame", (p[0], .53, p[2]), (.05, .09, .05), 1)
    sph(g, "KiteRed", (0, .33, 0), .05)


def fishbowl(g):
    ell(g, "Water", (0, .3, 0), (.76, .62, .76))
    ring(g, "GlobeGlass", (0, .58, 0), .22, .035)
    # Gerald, mid-leap.
    ell(g, "Goldfish", (.05, .8, .02), (.12, .14, .24))
    prism_x(g, "Goldfish", .04, .06, [(.1, .82), (.24, .92), (.22, .72)][::-1])
    sph(g, "Black", (.11, .84, -.08), .015)
    sph(g, "Water", (-.12, .66, .1), .03)
    sph(g, "Water", (-.06, .72, .14), .02)


def clock(g):
    cyl(g, "ClockRed", (0, .34, .07), .27, .14, 24, (0, 0, -1))
    cyl(g, "Porcelain", (0, .34, -.075), .22, .01, 24, (0, 0, -1))
    beam(g, "Black", (0, .34, -.09), (0, .5, -.09), .025, .01, (0, 0, 1))
    beam(g, "Black", (0, .34, -.09), (.12, .3, -.09), .025, .01, (0, 0, 1))
    for x in (-.17, .17):
        ell(g, "BrassBright", (x, .62, 0), (.2, .14, .2))
        beam(g, "TimberDark", (x * .8, .1, 0), (x * 1.1, 0, 0), .04, .04, (0, 0, 1))
    beam(g, "Silver", (0, .62, 0), (0, .7, 0), .03, .03, (1, 0, 0))
    ell(g, "Silver", (0, .72, 0), (.08, .05, .05))
    for k in range(4):                                            # it is ringing
        a = k * math.pi / 2 + .5
        beam(g, "KiteYellow", (.34 * math.cos(a), .34 + .34 * math.sin(a), 0), (.44 * math.cos(a), .34 + .44 * math.sin(a), 0), .02, .02, (0, 0, 1))


def crown(g):
    cyl(g, "Velvet", (0, .02, 0), .25, .16, 20)
    ell(g, "Velvet", (0, .2, 0), (.48, .22, .48))
    cyl(g, "Royal", (0, 0, 0), .28, .2, 24, (0, 1, 0), .31, 0, False)
    ring(g, "Royal", (0, .02, 0), .285, .03)
    for k in range(6):
        a = k * math.pi / 3
        p = (.3 * math.cos(a), .18, .3 * math.sin(a))
        cone(g, "Royal", p, .07, .0, .22, (0, 1, 0), 8)
        sph(g, "Royal", (p[0], .42, p[2]), .03)
        sph(g, "Ruby" if k % 2 else "Sapphire", (.3 * math.cos(a + .52), .1, .3 * math.sin(a + .52)), .04)


def telescope(g):
    d = norm((0, .3, 1))
    p = (0, .12, -.5)
    for r, L, m in ((.12, .4, "LampBrass"), (.095, .35, "BootLeather"), (.075, .32, "LampBrass")):
        cyl(g, m, p, r, L, 16, d)
        ring(g, "BrassBright", (p[0] + d[0] * L, p[1] + d[1] * L, p[2] + d[2] * L), r, .02, d)
        p = (p[0] + d[0] * (L - .04), p[1] + d[1] * (L - .04), p[2] + d[2] * (L - .04))
    cyl(g, "GlobeGlass", (0, .12, -.5), .11, .015, 16, (0, -.3, -1))


def treasure_map(g):
    box(g, "MapPaper", (-.42, 0, -.32), (.42, .02, .26), .005)
    cyl(g, "MapPaper", (-.42, .07, .3), .07, .84, 14, (1, 0, 0))
    for a, b in (((-.1, -.15), (.1, .05)), ((.1, -.15), (-.1, .05))):
        beam(g, "KiteRed", (a[0], .025, a[1]), (b[0], .025, b[1]), .04, .006, (0, 1, 0), 0)
    for k in range(7):
        sph(g, "TimberDark", (-.32 + k * .035, .025, -.25 + k * .03 + .02 * math.sin(k)), .012)
    ell(g, "Moss", (.28, .03, -.18), (.12, .02, .1), 1)
    ell(g, "Moss", (-.25, .03, .1), (.15, .02, .1), 1)
    cyl(g, "Ruby", (.32, .02, .16), .05, .02, 12)


def snowglobe(g):
    cyl(g, "TimberDark", (0, 0, 0), .3, .16, 20, (0, 1, 0), .26, .02)
    ring(g, "BrassBright", (0, .15, 0), .26, .02)
    ell(g, "GlobeGlass", (0, .44, 0), (.56, .56, .56))
    # A tiny Mossback on the top, as if the snow had buried the inside one.
    ell(g, "Moss", (0, .76, 0), (.2, .1, .24))
    sph(g, "Moss", (0, .8, -.11), .05)
    for k in range(10):
        a = k * 2.4
        sph(g, "Snow", (.27 * math.cos(a), .44 + .2 * math.sin(k * 1.7), .27 * math.sin(a)), .025)


def toothbrush(g):
    beam(g, "Royal", (-.48, .05, 0), (.3, .07, 0), .08, .05, (0, 1, 0))
    box(g, "Royal", (.28, .03, -.05), (.48, .08, .05), .015)
    box(g, "Beard", (.3, .08, -.045), (.46, .16, .045), .01)
    sph(g, "Ruby", (-.2, .09, 0), .03)
    sph(g, "Sapphire", (0, .09, 0), .03)


def trophy(g):
    box(g, "TimberDark", (-.24, 0, -.24), (.24, .18, .24), .02)
    box(g, "BrassBright", (-.14, .06, -.245), (.14, .13, -.24), 0)      # name plate
    cyl(g, "Royal", (0, .18, 0), .09, .06, 16)
    cyl(g, "Royal", (0, .24, 0), .04, .22, 12)
    cyl(g, "Royal", (0, .46, 0), .1, .32, 24, (0, 1, 0), .26)
    for x in (-.26, .26):
        ring(g, "Royal", (x, .62, 0), .09, .025, (0, 0, 1))
    sph(g, "Moss", (0, .86, 0), .1)                                        # a little Mossback on top
    ell(g, "Moss", (0, .84, .1), (.16, .12, .2))


def egg(g):
    ell(g, "EggShell", (0, .38, 0), (.56, .76, .56))
    for k in range(16):
        a = k * 2.39; y = .14 + (k % 8) * .07
        r = .27 * math.sin(math.pi * (y / .76)) + .01
        sph(g, "Speckle" if k % 3 else "SpeckleTeal", (r * math.cos(a), y, r * math.sin(a)), .03 + .01 * (k % 2))
    pts = [(-.14, .55), (-.07, .6), (0, .54), (.07, .61), (.14, .56)]
    for a, b in zip(pts, pts[1:]):
        beam(g, "Black", (a[0], a[1], -.265), (b[0], b[1], -.265), .015, .01, (0, 0, 1), 0)
    ell(g, "Crust", (0, .03, 0), (.7, .08, .7), 1)


def lamp(g):
    cyl(g, "LampBrass", (0, 0, 0), .16, .05, 16)
    ell(g, "LampBrass", (0, .14, 0), (.56, .22, .36))
    beam(g, "LampBrass", (.2, .16, 0), (.46, .26, 0), .07, .05, (0, 0, 1))
    ell(g, "LampBrass", (.47, .26, 0), (.06, .04, .05))
    ring(g, "LampBrass", (-.3, .16, 0), .09, .025, (0, 0, 1))
    cyl(g, "LampBrass", (0, .24, 0), .1, .05, 14, (0, 1, 0), .05)
    sph(g, "BrassBright", (0, .31, 0), .04)
    for k in range(3):                                                     # a hopeful puff of smoke
        ell(g, "Snow", (.5 + k * .06, .34 + k * .1, 0), (.07 + k * .03, .06 + k * .03, .07 + k * .03), 1)


JUNK = [("Sock", sock), ("RubberDuck", duck), ("BentSpoon", spoon), ("Sandwich", sandwich), ("HikerBoot", boot),
        ("Kite", kite), ("ToyBoat", boat), ("Teacup", teacup), ("Tent", tent), ("BottleMessage", bottle),
        ("Gnome", gnome), ("Trumpet", trumpet), ("Umbrella", umbrella), ("Cake", cake), ("Fishbowl", fishbowl),
        ("AlarmClock", clock), ("Crown", crown), ("Telescope", telescope), ("TreasureMap", treasure_map),
        ("SnowGlobe", snowglobe), ("Toothbrush", toothbrush), ("Trophy", trophy), ("SpeckledEgg", egg), ("OilLamp", lamp)]

# ---------------------------------------------------------------- cabinet
# Faces -z. 6 columns x 4 rows of cubbies; Unity reads the same numbers (CurioCabinet.cs).
CW, CD, CH = 4.2, .62, 3.3
COLS, ROWS, PITCH_X, ROW_Y0, PITCH_Y = 6, 4, .66, .32, .7


def cabinet():
    g = "Cabinet"
    hw = CW / 2
    box(g, "Timber", (-hw, 0, 0), (hw, CH, CD), .03)                       # body (front face at z = 0 is covered below)
    box(g, "TimberDark", (-hw - .08, CH, -.08), (hw + .08, CH + .16, CD + .04), .03, 2)
    box(g, "TimberDark", (-hw - .04, 0, -.06), (hw + .04, .22, CD + .02), .02)
    # Open the cubbies: dark backs, shelves and dividers in front of the body.
    x0 = -PITCH_X * COLS / 2
    for r in range(ROWS):
        y = ROW_Y0 + r * PITCH_Y
        box(g, "TimberDark", (-hw + .08, y, -.02), (hw - .08, y + PITCH_Y - .06, .0), 0)
        box(g, "PlankLight", (-hw + .06, y - .06, -.3), (hw - .06, y, .0), .015)
        for c in range(COLS + 1):
            x = x0 + c * PITCH_X
            box(g, "Plank", (x - .035, y, -.3), (x + .035, y + PITCH_Y - .06, 0), .01)
        # Brass label plate under each cubby.
        for c in range(COLS):
            x = x0 + (c + .5) * PITCH_X
            box(g, "Brass", (x - .14, y - .055, -.305), (x + .14, y - .015, -.3), 0)
    box(g, "PlankLight", (-hw + .06, ROW_Y0 + ROWS * PITCH_Y - .06, -.3), (hw - .06, ROW_Y0 + ROWS * PITCH_Y, 0), .015)
    # Carved crest with a little leaf on top.
    box(g, "TimberDark", (-.8, CH + .16, .1), (.8, CH + .42, .3), .04, 2)
    ell(g, "Moss", (0, CH + .6, .1), (.36, .2, .2))
    ell(g, "Moss", (0, CH + .7, .1), (.14, .26, .1))
    for x in (-hw - .02, hw + .02):
        cyl(g, "TimberDark", (x, 0, -.1), .07, CH, 10)


def lay_out_preview(objs):
    """Spread the junk in a 6 x 4 grid for the preview render."""
    for o in objs:
        key = o.name.split("__")[0][5:]
        i = [k for k, _ in JUNK].index(key)
        o.location = Vector((((i % 6) - 2.5) * 1.35, -((i // 6) - 1.5) * 1.35, 0))


def render(path):
    scn = bpy.context.scene
    scn.render.engine = 'CYCLES'
    scn.cycles.device = 'GPU'
    scn.cycles.samples = 64
    scn.render.resolution_x, scn.render.resolution_y = 1600, 1100
    scn.view_settings.view_transform = 'AgX'
    world = bpy.data.worlds.new("w"); scn.world = world; world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (.75, .85, .95, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = .9
    bpy.ops.mesh.primitive_plane_add(size=40)
    floor = bpy.context.object
    fm = bpy.data.materials.new("floor"); fm.use_nodes = True
    fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.32, .45, .22, 1)
    floor.data.materials.append(fm)
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", 'SUN'))
    sun.data.energy = 3.5; sun.rotation_euler = (math.radians(50), 0, math.radians(30))
    scn.collection.objects.link(sun)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    scn.collection.objects.link(cam); scn.camera = cam
    cam.data.lens = 50
    cam.location = (0, -10.5, 8.2)
    cam.rotation_euler = (math.radians(52), 0, 0)
    scn.render.filepath = path
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for key, fn in JUNK:
        fn("Junk_" + key)
    junk = build_objects("Junk")
    cabinet()
    cab = build_objects("Cabinet")
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in junk + cab)
    print("junk objects", len(junk), "cabinet", len(cab), "tris", tris)
    os.makedirs(ROOT + "/SourceAssets/Junk", exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=ROOT + "/SourceAssets/Junk/Junk.blend")
    out = ROOT + "/Assets/_TinyGiantProblems/Resources/JunkArt/"
    os.makedirs(out, exist_ok=True)
    for colname, fname in (("Junk", "Junk.fbx"), ("Cabinet", "CurioCabinet.fbx")):
        bpy.ops.object.select_all(action='DESELECT')
        for o in bpy.data.collections[colname].objects:
            o.select_set(True)
        bpy.ops.export_scene.fbx(filepath=out + fname, use_selection=True, apply_scale_options='FBX_SCALE_ALL',
                                 axis_forward='-Z', axis_up='Y', object_types={'MESH'}, mesh_smooth_type='OFF',
                                 use_mesh_modifiers=True, add_leaf_bones=False, bake_space_transform=False)
    print("exported")
    if "render" in sys.argv:
        bpy.data.collections["Cabinet"].hide_render = True
        lay_out_preview(junk)
        render(ROOT + "/tmp/junk_sheet.png")
