"""Turn the original figures into matching 4:3 images for the collaborations pages.

Originals live in _masters/ (not in git). Each recipe says which original is
used and how it is framed, so every image can be rebuilt the same way.
A retouched version in _masters/restyled/ with the same name is used instead.

    python tools/prepare_images.py            build all
    python tools/prepare_images.py zhi spoor  build only names containing these
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
MASTERS = ROOT / "_masters"
OUT = ROOT / "assets" / "collab"
RESTYLED = MASTERS / "restyled"
W, H = 1200, 900
PAPER = (246, 243, 237)  # warm paper tone used behind drawings and CAD views

# output name: (mode, original(s), options)
#   photo    fill the frame    box=(left, top, right, bottom) fractions, at=(x, y) crop centre
#   cad      drawing on white, placed on the paper tone
#            white=level that counts as white, fade=soften the edges (fraction), erase=label areas to clear
#   freecad  same, after removing the vertical gradient of the CAD viewport
#   dark     whole image visible on its own dark background
#   stack    two images above each other
RECIPES = {
    "rihards-belinskis-1": ("photo", "belinskis-box", {}),
    "rihards-belinskis-2": ("photo", "belinskis-boards", {}),
    "rihards-belinskis-3": ("cad", "belinskis-encoder", {}),
    "morteza-mojarradi-1": ("photo", "mojarradi-prototype", {}),
    "morteza-mojarradi-2": ("cad", "mojarradi-v1", {"erase": [(0.3667, 0.1120, 0.4983, 0.1509), (0.4000, 0.1462, 0.4267, 0.2134), (0.4267, 0.1462, 0.4583, 0.1922), (0.1942, 0.5259, 0.3283, 0.6439), (0.3900, 0.4210, 0.4208, 0.4788), (0.4208, 0.4104, 0.5358, 0.4788), (0.3000, 0.6840, 0.5000, 0.7689), (0.8317, 0.5590, 1.0000, 0.5967), (0.8317, 0.5967, 1.0000, 0.6392)]}),
    "tim-slangen-1": ("photo", "slangen-pneuact2", {}),
    "tim-slangen-2": ("photo", "slangen-cnc", {}),
    "tim-slangen-3": ("photo", "slangen-rig", {"box": (0, 0.08, 1, 0.72)}),
    "roeland-heeres-1": ("photo", "heeres-height", {"box": (0, 0, 1, 0.86)}),
    "roeland-heeres-2": ("photo", "heeres-cylinders", {}),
    "roeland-heeres-3": ("photo", "pneuact-inside", {}),
    "damian-gonzalez-gonzalez-1": ("photo", "gonzalez-bench", {"at": (0.62, 0.5)}),
    "damian-gonzalez-gonzalez-2": ("photo", "gonzalez-motor", {}),
    "ana-sofia-rafael-1": ("photo", "rafael-bench", {"at": (0.4, 0.5)}),
    "ana-sofia-rafael-2": ("cad", "rafael-wiring", {}),
    "atakan-zeybek-1": ("photo", "zeybek-cage-cad", {}),
    "atakan-zeybek-2": ("photo", "zeybek-cage", {"at": (0.5, 0.55)}),
    "atakan-zeybek-3": ("photo", "zeybek-chamber-restyled", {}),
    "ayhan-alp-aydeniz-1": ("stack", ("aydeniz-map-before", "aydeniz-map-after"), {"box": (0.08, 0.1, 0.87, 0.97), "bg": (0, 0, 0)}),
    "ayhan-alp-aydeniz-2": ("stack", ("aydeniz-sem-before", "aydeniz-sem-after"), {"box": (0, 0.14, 1, 0.86), "fill": True}),
    "ayhan-alp-aydeniz-3": ("photo", "aydeniz-filter", {"at": (0.5, 0.45)}),
    "uthvag-sakthivel-1": ("photo", "sakthivel-cubes", {}),
    "abhishek-patel-1": ("photo", "patel-fans", {}),
    "ruud-spoor-1": ("photo", "spoor-tilted", {"at": (0.62, 0.5)}),
    "ruud-spoor-2": ("photo", "spoor-upright", {"at": (0.38, 0.5)}),
    "ruud-spoor-3": ("freecad", "spoor-cad", {}),
    "charalambos-rossides-1": ("photo", "rossides-bench", {}),
    "charalambos-rossides-2": ("freecad", "rossides-encoder", {}),
    "charalambos-rossides-3": ("dark", "rossides-ct", {"box": (0.03, 0.08, 0.97, 0.97), "bg": (0, 0, 0)}),
    "robert-van-der-wal-1": ("photo", "wal-joystick", {"at": (0.55, 0.5)}),
    "robert-van-der-wal-2": ("photo", "wal-setup", {}),
    "mohamed-issa-1": ("photo", "issa-setup", {}),
    "mohamed-issa-2": ("photo", "issa-overlay", {}),
    "mohamed-issa-3": ("cad", "issa-arm", {}),
    "jur-eekelder-1": ("stack", ("eekelder-plain", "eekelder-lesion"), {"bg": PAPER, "multiply": True}),
    "anne-schrader-1": ("photo", "schrader-prototypes", {}),
    "anne-schrader-2": ("dark", "schrader-mri", {}),
    "anne-schrader-3": ("photo", "schrader-phantom", {}),
    "dinah-kleiboer-1": ("photo", "kleiboer-prototype", {"levels": True}),
    "dinah-kleiboer-2": ("cad", "kleiboer-cad", {}),
    "dinah-kleiboer-3": ("photo", "kleiboer-bench", {}),
    "soheila-rouhidehkordi-1": ("cad", "roohi-bladder", {}),
    "gerjanne-dekker-1": ("cad", "dekker-cad", {"white": 222}),
    "gerjanne-dekker-2": ("cad", "dekker-drone", {"white": 222}),
    "gerjanne-dekker-3": ("photo", "dekker-joint", {}),
    "xiaolong-zhi-1": ("photo", "zhi-mcrobot", {}),
    "xiaolong-zhi-2": ("photo", "zhi-motor", {}),
    "xiaolong-zhi-3": ("dark", "zhi-mri", {}),
    "rob-kers-1": ("photo", "kers-restyled", {}),
    "rob-kers-2": ("photo", "kers-robot", {"at": (0.5, 0.42)}),
    "rob-kers-3": ("dark", "kers-view", {}),
    "djarek-van-den-hoogen-1": ("photo", "hoogen-patient", {"at": (0.5, 0.0)}),
    "djarek-van-den-hoogen-2": ("cad", "hoogen-robot", {}),
    "djarek-van-den-hoogen-3": ("cad", "hoogen-base", {}),
    "jeroen-graafmans-1": ("cad", "graafmans-fea2", {}),
    "jeroen-graafmans-2": ("cad", "graafmans-cell", {}),
    "jeroen-graafmans-3": ("cad", "graafmans-fea", {}),
    "siamak-hajizadeh-farkoush-1": ("photo", "farkoush-prototype", {"box": (0, 0, 0.569, 1)}),
    "siamak-hajizadeh-farkoush-2": ("photo", "farkoush-worn", {}),
    "amirhossein-salimi-1": ("cad", "asalimi-geometry", {"fade": 0.025}),
    "amirhossein-salimi-2": ("cad", "asalimi-top", {"fade": 0.035}),
    "hashem-yousefi-1": ("photo", "yousefi-rig", {"at": (0.5, 0.36)}),
    "mohammad-hossein-salimi-1": ("photo", "mohammad-hossein-salimi-1", {}),
    "hosseinali-ramezanpour-chari-1": ("photo", "hosseinali-ramezanpour-chari-1", {}),
    "yasaman-ganji-1": ("photo", "ganji-needle", {}),
    "maida-ranjbar-1": ("dark", "ranjbar-detection", {}),
    "maida-ranjbar-2": ("dark", "ranjbar-markers", {}),
}

# homepage pictures: retouched version, file in assets/, size
HOME = {
    "home-pneuact": ("pneuact", (1200, 900)),
    "home-pneuarmm": ("pneuarmm", (1200, 900)),
    "home-murab": ("murab_concept", (1200, 900)),
    "home-amirkabir": ("mcrobot", (1200, 900)),
    **{f"work-{n}": (f"work/work-{n}", (1200, 900)) for n in
       ("cables", "mould", "flexure", "shield", "tester", "cooling", "coupons", "emulator")},
}


def load(name):
    hits = sorted(MASTERS.glob(name + ".*"))
    if not hits:
        raise SystemExit(f"no original called {name} in {MASTERS}")
    im = ImageOps.exif_transpose(Image.open(hits[0]))
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        im = Image.alpha_composite(Image.new("RGBA", im.size, "white"), im)
    return im.convert("RGB")


def crop(im, box):
    if not box:
        return im
    w, h = im.size
    return im.crop((int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h)))


def contain(im, w, h):
    k = min(w / im.width, h / im.height)
    return im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)


def centred(im, bg):
    canvas = Image.new("RGB", (W, H), bg)
    canvas.paste(im, ((W - im.width) // 2, (H - im.height) // 2))
    return canvas


def trim(im, tolerance=14):
    ink = (255 - np.asarray(im).astype(int).min(axis=2)) > tolerance
    ys, xs = np.where(ink)
    return im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)) if len(xs) else im


def on_paper(im):
    a = np.asarray(im).astype(float) / 255 * np.array(PAPER)
    return Image.fromarray(a.round().astype("uint8"))


def drop_gradient(im):
    """Make the vertical background gradient of a CAD viewport white."""
    a = np.asarray(im).astype(float)
    edge = np.concatenate([a[:, 1:6], a[:, -6:-1]], axis=1)
    background = np.median(edge, axis=1, keepdims=True)
    distance = np.abs(a - background).max(axis=2, keepdims=True)
    alpha = np.clip((distance - 5) / 14, 0, 1)
    return Image.fromarray((255 * (1 - alpha) + a * alpha).round().astype("uint8"))


def soften_edges(im, part):
    a = np.asarray(im).astype(float)
    h, w, _ = a.shape
    x = np.minimum(np.arange(w), np.arange(w)[::-1]) / (part * w)
    y = np.minimum(np.arange(h), np.arange(h)[::-1]) / (part * h)
    keep = np.clip(np.minimum(x[None, :], y[:, None]), 0, 1)[..., None]
    return Image.fromarray((255 * (1 - keep) + a * keep).round().astype("uint8"))


def stack(source, opt):
    ims = [crop(load(s), opt.get("box")) for s in source]
    fill = opt.get("fill")
    if fill:
        ims = [ImageOps.fit(i, (W, (H - 8) // 2), Image.LANCZOS) for i in ims]
    else:
        ims = [contain(i, W * 0.92, (H - 60) / 2) for i in ims]
    if opt.get("multiply"):
        ims = [on_paper(i) for i in ims]
    out = Image.new("RGB", (W, H), opt.get("bg", PAPER))
    gap = 8 if fill else (H - sum(i.height for i in ims)) // 3
    y = 0 if fill else gap
    for i in ims:
        out.paste(i, ((W - i.width) // 2, y))
        y += i.height + gap
    return out


def restyled(name, size):
    hits = sorted(RESTYLED.glob(name + ".*"))
    return ImageOps.fit(Image.open(hits[0]).convert("RGB"), size, Image.LANCZOS) if hits else None


def build(name):
    done = restyled(name, (W, H))
    if done:
        return done
    mode, source, opt = RECIPES[name]
    if mode == "stack":
        return stack(source, opt)
    im = crop(load(source), opt.get("box"))
    if mode == "photo":
        im = ImageOps.fit(im, (W, H), Image.LANCZOS, centering=opt.get("at", (0.5, 0.5)))
        return ImageOps.autocontrast(im, cutoff=1, preserve_tone=True) if opt.get("levels") else im
    if mode == "dark":
        corner = np.median(np.asarray(im)[2:12, 2:12].reshape(-1, 3), axis=0)
        return centred(contain(im, W, H), opt.get("bg", tuple(int(v) for v in corner)))
    if mode == "freecad":
        im = drop_gradient(im)
    for box in opt.get("erase", ()):
        im.paste("white", tuple(round(v * n) for v, n in zip(box, im.size * 2)))
    if opt.get("white"):
        im = im.point(lambda v: min(255, round(v * 255 / opt["white"])))
    if opt.get("fade"):
        im = soften_edges(im, opt["fade"])
    return on_paper(centred(contain(trim(im), W * 0.84, H * 0.82), "white"))


def main(wanted):
    OUT.mkdir(parents=True, exist_ok=True)
    for name in RECIPES:
        if wanted and not any(w in name for w in wanted):
            continue
        image = build(name)
        image.save(OUT / f"{name}.jpg", quality=84, optimize=True, progressive=True)
        if name.endswith("-1"):  # the picture on the overview card
            (OUT / "small").mkdir(exist_ok=True)
            image.resize((640, 480), Image.LANCZOS).save(OUT / "small" / f"{name}.jpg", quality=82, optimize=True, progressive=True)

    for name, (target, size) in HOME.items():
        image = restyled(name, size) if not wanted or any(w in name for w in wanted) else None
        if image:
            (ROOT / "assets" / target).parent.mkdir(exist_ok=True)
            image.save(ROOT / "assets" / f"{target}.jpg", quality=84, optimize=True, progressive=True)


if __name__ == "__main__":
    main(sys.argv[1:])
