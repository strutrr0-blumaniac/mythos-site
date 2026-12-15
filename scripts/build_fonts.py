"""Mission 003 font build: instance and subset OFL variable fonts to the Mythos Learn character set.

Usage: python3 scripts/build_fonts.py <dir with source TTFs> assets/fonts
Sources (not committed): Fraunces, Fraunces-Italic, SourceSerif4, SourceSerif4-Italic and IBM Plex Sans
variable TTFs from github.com/google/fonts (ofl/fraunces, ofl/sourceserif4, ofl/ibmplexsans), saved as
Fraunces.ttf, Fraunces-Italic.ttf, SourceSerif4.ttf, SourceSerif4-Italic.ttf, Plex.ttf. Needs fontTools and brotli."""
import sys, os
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools import subset

SRC, OUT = sys.argv[1], sys.argv[2]
CORE = ("U+0020-007E,U+00A0-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,"
        "U+2009-200A,U+2010-2015,U+2018-201A,U+201C-201E,U+2020-2022,U+2026,U+202F,U+2030,U+2032-2033,U+2039-203A,U+2044,U+20AC,"
        "U+2116,U+2122,U+2190-2193,U+2197,U+2212,U+2215,U+FEFF,U+FFFD")
EXT = ("U+0100-0130,U+0132-0151,U+0154-017F,U+018F,U+01EA-01EB,U+0218-021B,U+0259,U+02BE-02BF,U+02C7,U+02D8-02D9,U+02DB,U+02DD,"
       "U+0300-0304,U+0306-0308,U+030A-030C,U+0323,U+0327-0328,U+032E,U+0331,"
       "U+1E0C-1E0F,U+1E24-1E25,U+1E2A-1E2B,U+1E32-1E33,U+1E36-1E37,U+1E42-1E47,U+1E5A-1E5B,U+1E62-1E63,U+1E6C-1E6F,U+1E92-1E93,U+1E96")
D = {"SOFT": 0, "WONK": 0, "opsz": 100}
JOBS = [
    ("Fraunces.ttf", "fraunces-display", dict(D, wght=(300, 600)), "kern,liga,case"),
    ("Fraunces-Italic.ttf", "fraunces-display-italic", dict(D, wght=360), "kern,liga,case"),
    ("SourceSerif4.ttf", "source-serif-4-text", {"wght": (400, 600), "opsz": 16}, "kern,liga,case,onum,lnum,pnum,tnum,sups,ccmp,locl"),
    ("SourceSerif4-Italic.ttf", "source-serif-4-text-italic", {"wght": 400, "opsz": 16}, "kern,liga,case,onum,lnum,ccmp,locl"),
    ("Plex.ttf", "ibm-plex-sans", {"wdth": 100, "wght": (400, 600)}, "kern,liga,case,lnum,tnum,ccmp,locl"),
]
JOBS = [(s_, o + sfx + ".woff2", l, f_, u) for (s_, o, l, f_) in JOBS for (sfx, u) in (("", CORE), ("-ext", EXT))]
print("CORE", CORE); print("EXT", EXT)
for src, out, limits, feats, UNI in JOBS:
    f = TTFont(os.path.join(SRC, src), lazy=False)
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = feats.split(",") + ["mark", "mkmk", "rvrn"]
    opts.name_IDs = [0, 1, 2, 3, 4, 5, 6, 13, 14]
    opts.notdef_outline = True
    opts.hinting = False
    opts.desubroutinize = True
    sub = subset.Subsetter(opts)
    sub.populate(unicodes=subset.parse_unicodes(UNI))
    sub.subset(f)
    tmp = os.path.join(OUT, "_tmp.ttf"); f.flavor = None; f.save(tmp)
    f = instancer.instantiateVariableFont(TTFont(tmp, lazy=False), limits)
    os.remove(tmp)
    f.flavor = "woff2"
    p = os.path.join(OUT, out)
    f.save(p)
    cov = set(f.getBestCmap().keys())
    test = "ĀāĒēĪīŌōŪūÞþÐðÆæØøǪǫÁáÉéÍíÓóÚúÝýḤḥḪḫŠšṮṯḎḏʿʾ–—‘’“”…→←↗×"
    missing = [c for c in test if ord(c) not in cov]
    print(out, os.path.getsize(p), "glyphs", len(f.getGlyphOrder()), "axes", [(a.axisTag, a.minValue, a.maxValue) for a in f["fvar"].axes] if "fvar" in f else "static", "missing:", "".join(missing))
