"""Author the garment blocks. Generate the same measured control sections for both runtimes.

Lengths are cm. These are illustrative finished dimensions, not a sizing table.
Each style has one independent graded measurement. The two ends of its grade
interval have identical topology. Interpolate every moving drafting point.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

GROUPS = {
    "tops": ("基础上衣", "Tops"),
    "shirts": ("衬衫罩衫", "Shirts"),
    "knits": ("针织卫衣", "Knitwear"),
    "outerwear": ("外套大衣", "Outerwear"),
    "skirts": ("半裙", "Skirts"),
    "dresses": ("连衣裙", "Dresses"),
    "pants": ("长裤短裤", "Trousers"),
    "onepiece": ("连体裤", "One-pieces"),
}

# Independent measurement, English name, number of equal changes on the net block.
MEASURES = {
    "chest": ("胸围", "Chest", 4), "hem": ("下摆围", "Hem", 4),
    "leg": ("单腿脚口围", "Leg opening", 2), "cuff": ("袖口围", "Cuff", 2),
    "waist": ("腰围", "Waist", 4), "length": ("衣长", "Length", 1),
    "inseam": ("内长", "Inseam", 1), "skirt": ("裙长", "Skirt length", 1),
    "sleeve": ("袖长", "Sleeve length", 1),
}
# Sleeve (upper arm, opening, profile). All numbers in this file are illustrative.
SLEEVES = {
    "tee": (35, 32, "straight"), "drop": (46, 44, "straight"),
    "fitted": (30, 19, "straight"), "shirt": (39, 23, "band"),
    "coat": (45, 33, "straight"), "suit": (38, 27, "straight"),
    "sweat": (45, 22, "band"), "puff": (49, 27, "puff"),
    "bishop": (47, 21, "bishop"), "bell": (36, 69, "bell"),
    "wide": (52, 56, "straight"), "cap": (31, 32, "straight"),
    "rib": (34, 18, "band"), "balloon": (56, 24, "puff"),
}
# waist, hip, rise, thigh, knee, leg opening, inseam, shape
LEGS = {
    "straight": (76, 100, 28, 61, 49, 45, 76, "crease"),
    "jeans": (74, 97, 26, 58, 43, 39, 78, "denim"),
    "wide": (76, 109, 31, 72, 74, 78, 74, "wide"),
    "flare": (72, 96, 28, 56, 39, 69, 80, "flare"),
    "taper": (76, 106, 33, 69, 52, 34, 66, "crease"),
    "cargo": (80, 112, 32, 72, 61, 49, 73, "cargo"),
    "jogger": (74, 107, 30, 67, 49, 24, 71, "rib"),
    "shorts": (76, 102, 28, 64, 62, 64, 12, "short"),
    "bermuda": (78, 106, 32, 69, 65, 63, 27, "crease"),
    "culottes": (74, 112, 32, 78, 85, 98, 45, "wide"),
    "leggings": (69, 89, 25, 51, 33, 21, 66, "sport"),
    "biker": (68, 90, 24, 52, 40, 39, 22, "sport"),
}
STYLES = {}


def style(group, slug, zh, en, param, low, base, high, *, body=None,
          sleeve=None, neck="crew", trim="", bottom=None, skirt=None, aliases=()):
    assert slug not in STYLES and low < base < high
    STYLES[slug] = dict(group=group, zh=zh, en=en, param=param, low=low, base=base, high=high,
                        body=body, sleeve=sleeve, neck=neck, trim=trim, bottom=bottom, skirt=skirt,
                        aliases=aliases)


# Body = chest, waist, hem, length. Skirt = waist, hip, hem, length, construction.
def designs():
    g = "tops"
    style(g, "t-shirt", "圆领短袖", "Crew tee", "chest", 88, 100, 128, body=(100, 98, 100, 65), sleeve=("tee", 21), aliases=("tee", "tshirt", "T恤", "短袖T恤"))
    style(g, "v-neck-tee", "V 领长袖", "V-neck tee", "sleeve", 32, 57, 68, body=(94, 86, 96, 62), sleeve=("fitted", 57), neck="v")
    style(g, "oversized-tee", "落肩宽衫", "Oversized tee", "chest", 104, 124, 152, body=(124, 121, 122, 74), sleeve=("drop", 30), trim="drop")
    style(g, "crop-top", "短款上衣", "Crop top", "length", 32, 42, 54, body=(92, 81, 82, 42), sleeve=("cap", 13), neck="square")
    style(g, "tank-top", "工字背心", "Tank top", "chest", 76, 88, 106, body=(88, 79, 92, 59), neck="tank", aliases=("tank",))
    style(g, "camisole", "细带吊衫", "Camisole", "hem", 85, 110, 145, body=(90, 89, 110, 54), neck="strap", aliases=("cami",))
    style(g, "polo-shirt", "翻领球衫", "Polo shirt", "chest", 88, 104, 132, body=(104, 100, 104, 68), sleeve=("tee", 25), neck="polo", trim="polo", aliases=("polo",))
    style(g, "peplum-top", "荷叶摆衫", "Peplum", "hem", 108, 158, 214, body=(94, 74, 158, 59), sleeve=("cap", 15), neck="square", trim="peplum")

    g = "shirts"
    style(g, "shirt", "长袖衬衫", "Button shirt", "chest", 92, 108, 136, body=(108, 102, 110, 73), sleeve=("shirt", 60), neck="shirt", trim="button", aliases=("button-down", "衬衫"))
    style(g, "camp-shirt", "古巴领衬衫", "Camp shirt", "length", 50, 66, 80, body=(116, 114, 116, 66), sleeve=("drop", 24), neck="lapel", trim="button")
    style(g, "tunic", "长款罩衫", "Tunic", "length", 69, 86, 108, body=(111, 112, 131, 86), sleeve=("wide", 42), neck="stand", trim="split")
    style(g, "blouse", "灯笼袖衫", "Bishop blouse", "cuff", 17, 22, 38, body=(103, 98, 107, 63), sleeve=("bishop", 60), neck="stand", trim="button", aliases=("bishop-blouse",))
    style(g, "puff-blouse", "泡泡袖衫", "Puff blouse", "cuff", 22, 28, 41, body=(96, 78, 90, 52), sleeve=("puff", 28), neck="square", aliases=("puff-sleeve-blouse", "泡泡袖上衣"))
    style(g, "bell-blouse", "喇叭袖衫", "Bell blouse", "cuff", 38, 69, 98, body=(100, 91, 108, 60), sleeve=("bell", 49), neck="boat")
    style(g, "wrap-top", "裹身上衣", "Wrap top", "waist", 62, 76, 98, body=(96, 76, 104, 55), sleeve=("fitted", 46), neck="v", trim="wrap")
    style(g, "smock", "宽摆罩衣", "Smock", "hem", 132, 184, 242, body=(114, 140, 184, 77), sleeve=("balloon", 43), neck="round", trim="yoke")

    g = "knits"
    style(g, "hoodie", "连帽卫衣", "Hoodie", "chest", 96, 120, 150, body=(120, 117, 98, 69), sleeve=("sweat", 63), neck="hood", trim="pouch", aliases=("pullover-hoodie", "卫衣"))
    style(g, "zip-hoodie", "拉链卫衣", "Zip hoodie", "length", 46, 64, 83, body=(114, 110, 96, 64), sleeve=("sweat", 60), neck="hood", trim="zip")
    style(g, "sweatshirt", "圆领卫衣", "Sweatshirt", "hem", 78, 97, 126, body=(116, 112, 97, 65), sleeve=("sweat", 61), trim="rib")
    style(g, "turtleneck", "高领毛衫", "Turtleneck", "chest", 78, 96, 120, body=(96, 83, 94, 63), sleeve=("rib", 60), neck="roll", trim="rib")
    style(g, "sweater", "落肩毛衣", "Pullover", "sleeve", 34, 54, 69, body=(125, 117, 103, 61), sleeve=("balloon", 54), neck="boat", trim="rib", aliases=("pullover", "毛衣"))
    style(g, "cardigan", "V 领开衫", "Cardigan", "length", 44, 63, 95, body=(104, 100, 91, 63), sleeve=("rib", 59), neck="v", trim="button", aliases=("针织开衫",))
    style(g, "sweater-vest", "针织背心", "Sweater vest", "hem", 72, 88, 116, body=(101, 96, 88, 57), neck="v", trim="rib")
    style(g, "poncho", "披肩斗篷", "Poncho", "hem", 175, 254, 328, body=(148, 194, 254, 72), neck="roll", trim="cape", aliases=("cape",))

    g = "outerwear"
    style(g, "blazer", "西装外套", "Blazer", "waist", 74, 90, 115, body=(105, 90, 109, 72), sleeve=("suit", 60), neck="lapel", trim="tailored", aliases=("suit-jacket", "西服", "西装"))
    style(g, "trench-coat", "系带风衣", "Trench coat", "length", 80, 112, 139, body=(116, 96, 163, 112), sleeve=("coat", 62), neck="lapel", trim="belt", aliases=("trench", "风衣"))
    style(g, "overcoat", "双排扣大衣", "Overcoat", "chest", 103, 121, 147, body=(121, 114, 137, 115), sleeve=("coat", 63), neck="lapel", trim="double", aliases=("coat", "大衣"))
    style(g, "bomber-jacket", "飞行夹克", "Bomber", "hem", 77, 93, 122, body=(128, 125, 93, 59), sleeve=("balloon", 62), neck="stand", trim="zip", aliases=("bomber", "夹克", "jacket"))
    style(g, "denim-jacket", "牛仔夹克", "Denim jacket", "length", 41, 57, 76, body=(113, 108, 103, 57), sleeve=("shirt", 59), neck="shirt", trim="denim")
    style(g, "parka", "连帽派克服", "Parka", "hem", 108, 138, 176, body=(125, 119, 138, 87), sleeve=("coat", 65), neck="hood", trim="field")
    style(g, "puffer-jacket", "绗缝棉服", "Puffer jacket", "chest", 104, 129, 158, body=(129, 124, 114, 69), sleeve=("balloon", 64), neck="roll", trim="quilt", aliases=("puffer", "羽绒服"))
    style(g, "waistcoat", "西装马甲", "Waistcoat", "waist", 71, 84, 108, body=(96, 84, 94, 55), neck="v", trim="tailored", aliases=("vest", "马甲"))

    g = "skirts"
    for slug, zh, en, measure, lo, mid, hi, dims, aliases in [
        ("a-line-skirt", "A 字裙", "A-line skirt", "hem", 110, 156, 234, (72, 99, 156, 67, "a"), ("aline-skirt", "A字裙", "skirt", "半身裙")),
        ("pencil-skirt", "铅笔裙", "Pencil skirt", "hem", 77, 91, 112, (72, 97, 91, 64, "pencil"), ("直筒裙",)),
        ("pleated-skirt", "百褶裙", "Pleated skirt", "skirt", 34, 68, 94, (72, 112, 213, 68, "pleat"), ("pleats-skirt",)),
        ("circle-skirt", "圆摆裙", "Circle skirt", "skirt", 32, 55, 86, (72, 0, 0, 55, "circle"), ("太阳裙",)),
        ("tiered-skirt", "蛋糕裙", "Tiered skirt", "hem", 185, 264, 356, (74, 114, 264, 85, "tier"), ("层叠裙",)),
        ("mermaid-skirt", "鱼尾裙", "Mermaid skirt", "hem", 124, 187, 274, (72, 99, 187, 92, "mermaid"), ("fishtail-skirt",)),
        ("wrap-skirt", "裹身裙", "Wrap skirt", "waist", 60, 74, 92, (74, 106, 148, 71, "wrap"), ("一片裙",)),
        ("mini-skirt", "短裙", "Mini skirt", "skirt", 29, 41, 53, (74, 101, 118, 41, "mini"), ("miniskirt",)),
    ]:
        style(g, slug, zh, en, measure, lo, mid, hi, skirt=dims, aliases=aliases)

    g = "dresses"
    style(g, "a-line-dress", "A 字连衣裙", "A-line dress", "hem", 125, 178, 274, body=(94, 77, 178, 106), neck="round", trim="a", aliases=("aline-dress", "dress", "连衣裙"))
    style(g, "shirt-dress", "衬衫裙", "Shirt dress", "length", 80, 107, 136, body=(105, 88, 156, 107), sleeve=("shirt", 55), neck="shirt", trim="button")
    style(g, "wrap-dress", "裹身连衣裙", "Wrap dress", "waist", 58, 73, 94, body=(93, 73, 164, 111), sleeve=("fitted", 44), neck="v", trim="wrap")
    style(g, "puff-dress", "泡泡袖裙", "Puff dress", "cuff", 21, 29, 40, body=(96, 75, 202, 98), sleeve=("puff", 30), neck="square", trim="gather", aliases=("puff-sleeve-dress",))
    style(g, "slip-dress", "吊带裙", "Slip dress", "length", 76, 117, 145, body=(91, 81, 144, 117), neck="strap", trim="bias")
    style(g, "sheath-dress", "修身筒裙", "Sheath dress", "waist", 61, 76, 93, body=(93, 76, 99, 102), sleeve=("cap", 12), neck="boat", trim="sheath", aliases=("bodycon-dress",))
    style(g, "maxi-dress", "长摆连衣裙", "Maxi dress", "hem", 174, 247, 343, body=(95, 80, 247, 139), sleeve=("bell", 37), neck="v", trim="tier")
    style(g, "mermaid-dress", "鱼尾礼服", "Mermaid gown", "hem", 134, 209, 308, body=(93, 73, 209, 145), neck="strap", trim="mermaid", aliases=("gown", "礼服"))
    style(g, "qipao", "立领旗袍", "Qipao", "length", 91, 119, 143, body=(94, 77, 100, 119), sleeve=("cap", 17), neck="stand", trim="qipao", aliases=("cheongsam", "旗袍"))
    style(g, "sweater-dress", "针织连衣裙", "Knit dress", "chest", 82, 99, 122, body=(99, 90, 109, 100), neck="roll", sleeve=("rib", 59), trim="rib")

    g = "pants"
    for slug, zh, en, shape, param, low, high, aliases in [
        ("straight-pants", "直筒西裤", "Straight pants", "straight", "leg", 34, 61, ("trousers", "pants", "西裤", "直筒裤")),
        ("jeans", "直筒牛仔裤", "Jeans", "jeans", "inseam", 56, 91, ("denim-pants", "牛仔裤")),
        ("wide-leg-pants", "阔腿裤", "Wide-leg pants", "wide", "leg", 52, 109, ("wide-pants", "palazzo", "wide-leg-trousers")),
        ("flare-pants", "喇叭裤", "Flared pants", "flare", "leg", 46, 98, ("bell-bottoms",)),
        ("tapered-pants", "锥形裤", "Tapered pants", "taper", "leg", 24, 48, ("carrot-pants",)),
        ("cargo-pants", "工装裤", "Cargo pants", "cargo", "leg", 32, 76, ("cargo",)),
        ("joggers", "束脚裤", "Joggers", "jogger", "leg", 18, 35, ("sweatpants", "运动裤")),
        ("shorts", "短裤", "Shorts", "shorts", "inseam", 5, 24, ("短裤",)),
        ("bermuda-shorts", "百慕大裤", "Bermuda shorts", "bermuda", "inseam", 18, 37, ("bermudas",)),
        ("culottes", "裙裤", "Culottes", "culottes", "leg", 72, 133, ("裤裙",)),
        ("leggings", "运动紧身裤", "Leggings", "leggings", "inseam", 47, 81, ("瑜伽裤",)),
        ("bike-shorts", "骑行短裤", "Bike shorts", "biker", "inseam", 12, 30, ("cycling-shorts",)),
    ]:
        style(g, slug, zh, en, param, low, LEGS[shape][6 if param == "inseam" else 5], high, bottom=shape, aliases=aliases)

    g = "onepiece"
    style(g, "jumpsuit", "长袖连体裤", "Jumpsuit", "leg", 31, 45, 65, body=(103, 76, 76, 42), sleeve=("shirt", 59), neck="shirt", trim="button", bottom="straight", aliases=("连体裤",))
    style(g, "romper", "连体短裤", "Romper", "inseam", 5, 12, 26, body=(96, 76, 76, 41), sleeve=("puff", 22), neck="square", bottom="shorts")
    style(g, "wide-jumpsuit", "吊带连体裤", "Wide jumpsuit", "leg", 58, 78, 111, body=(94, 76, 76, 41), neck="strap", bottom="wide")
    style(g, "coverall", "工装连体服", "Coverall", "inseam", 56, 73, 89, body=(115, 80, 80, 46), sleeve=("coat", 61), neck="shirt", trim="field", bottom="cargo", aliases=("boiler-suit",))
    style(g, "playsuit", "无袖连身裤", "Playsuit", "waist", 62, 78, 100, body=(98, 78, 78, 40), neck="v", trim="wrap", bottom="bermuda")
    style(g, "unitard", "运动连体衣", "Unitard", "chest", 72, 84, 104, body=(84, 69, 69, 39), neck="tank", bottom="leggings")


def ring(y, circumference, depth=.68, *, x=0, z=0, ripple=0, tilt=0, drop=0, gap=0, band=0):
    """A horizontal section. Circumference controls material length before an opening.
    Tilt raises the outside of sleeves. Drop lowers the front of a neckline.
    Band is the material of the strip ending here.
    """
    return [y, circumference, depth, x, z, ripple, tilt, drop, gap, band]


def block(name, points, count=1):
    return [name, count, points]


def body_block(chest, waist, hem, length, shoulder, nw, nd, wy, lower, neck, back):
    arm = min(22, length * .48)
    n = min(nd, 2) if back else nd
    if neck in ("strap", "square", "tank"):
        top = [(-nw, n), (nw, n)]
    elif neck in ("v", "lapel") and not back:
        top = [(-nw, 0), (0, n), (nw, 0)]
    else:
        top = [(-nw, 0), (-nw*.74, n*.73), (0, n), (nw*.74, n*.73), (nw, 0)]
    side = [(nw, 0), (shoulder, 2), (shoulder-1, arm*.57),
            (chest/4-3, arm-2), (chest/4, arm), (waist/4, wy)]
    side += [(c/4, y) for y, c in lower]
    if side[-1] != (hem/4, length):
        side.append((hem/4, length))
    # Keep one outline for each complete front and back panel.
    if top[-1] == side[0]:
        top = top[1:-1]
    return block("back" if back else "front", top + side + [(-x, y) for x, y in reversed(side)])


def make_frame(s, arg):
    parts, blocks, dims = [], [], {}
    param, trim, neck = s["param"], s["trim"], s["neck"]
    pick = lambda key, fixed: arg if key == param else fixed
    focus = None
    waist_y = 0
    if s["body"]:
        c, w, h, length = s["body"]
        c, w, h, length = pick("chest", c), pick("waist", w), pick("hem", h), pick("length", length)
        if s["bottom"]:
            h = w
        wy = length if s["bottom"] else min(41, length*.75)
        waist_y = length
        dims.update(chest=c, waist=w, length=length)
        if not s["bottom"]:
            dims.update(hem=h)
        nw, nd = {"v": (8.6, 19), "round": (9.2, 10), "square": (10.5, 12),
                  "boat": (13, 5), "strap": (12.5, 17), "stand": (7, 5),
                  "lapel": (8, 20), "tank": (9.2, 14)}.get(neck, (7.7, 6))
        sh = nw + 1.9 if neck == "strap" else (14.7 if neck == "tank" else min(26, c*.19))
        arm = min(22, length*.48)
        gap = .40 if neck == "lapel" else (.08 if trim in ("zip", "field") else 0)
        # A partially open neck narrows into the placket. The shoulder and cap overlap deliberately.
        rows = [ring(0, nw*5.3, .79, drop=min(nd, 8), gap=gap, z=-.3),
                ring(3, sh*4.82, .39, drop=min(nd*.78, 8), gap=gap, band=1 if neck == "boat" else 0),
                ring(arm*.6, c*.95, .57, drop=max(0, nd-12), gap=gap*.52),
                ring(arm, c, gap=gap*.13)]
        if neck in ("square", "v", "lapel"):
            # Open yoke edges follow the front neckline. Keep the back yoke
            # continuous, without the folded strip caused by inverted rows.
            square = neck == "square"
            rows[:3] = [
                ring(0, nw*5.3, .79, gap=1.38, z=-.3),
                ring(3, sh*4.82, .39, gap=.47 if square else .33),
                ring(min(arm*.62, nd-.7), c*.95, .57, gap=.43 if square else .14),
                ring(min(arm*.95, nd), c*.97, .61, gap=.012 if square else 0),
            ]
            rows[-1][8] = 0
        if neck in ("strap", "tank"):
            # Two separate straps meet the front and back of a low yoke.
            wide = neck == "tank"
            strap = 10 if wide else 3.4
            x = 11.3 if wide else 12.5
            height = 12 if wide else 16
            rows[:3] = [ring(height, c*.88, .62, drop=2), ring(height+2, c*.94, .65, drop=1)]
            arch = [ring(y, strap, .31, x=x, z=z) for y,z in
                    [(height+1, c*.082), (6, 6), (1, 3.5), (0, 0), (1, -3.5), (6, -6), (height+1, -c*.082)]]
            parts.append(["strap", 0, "", arch])
        if trim == "cape":
            rows[1] = ring(4, 96, .53)
            rows[2] = ring(13, 123, .56, ripple=.4)
        if trim == "quilt":
            rows = rows[:2] + [ring(3+(length-3)*i/20, (c if i < 8 else c+(h-c)*(i-8)/12)
                                    + (4 if i % 2 else -4), .76, band=2 if i % 2 == 0 else 0)
                               for i in range(1, 21)]
        elif wy > arm:
            rows.append(ring(wy, w, .73, ripple=.35 if trim in ("gather", "peplum") else .1))
        lower = []
        if s["group"] == "dresses" or trim in ("belt", "double"):
            lower.append((wy+18, max(99, w+21)))
            if trim == "mermaid":
                lower.append((length*.71, 93))
            if trim == "tier":
                lower.append((length*.68, h*.7))
        rip = min(5, max(0, (h-w)*.026))
        waves = 12 if trim in ("peplum", "gather", "tier") else 8
        if trim != "quilt" and not s["bottom"]:
            for y, girth in lower:
                rows.append(ring(y, girth, .74, ripple=.4 if trim != "tier" else 1.5))
            if trim in ("rib", "zip", "pouch"):
                rows.append(ring(length-5, w+(h-w)*.46, ripple=.5))
            rows.append(ring(length, h, .72, ripple=rip, gap=.18 if trim == "split" else 0,
                             band=1 if trim in ("rib", "zip", "pouch") else 0))
        parts.append(["body", waves, trim, rows])
        chest_row = 2 if neck in ("strap", "tank") else 4 if neck in ("square", "v", "lapel") else 3
        focus = ["body", {"chest": chest_row, "waist": chest_row+1}.get(param, len(rows)-1)]
        if trim == "quilt":
            focus = ["body", 7]
        for back in (False, True):
            blocks.append(body_block(c, w, h, length, sh, nw, nd, wy, lower, neck, back))
        if neck in ("roll", "stand", "shirt", "polo", "lapel"):
            roll = {"roll": 13, "stand": 4, "shirt": 5.2, "polo": 4.5, "lapel": 5}[neck]
            front = neck in ("shirt", "polo", "lapel")
            collar = [ring(-roll, 44, .8, gap=.18 if front else .02),
                      ring(-1, 46, .77, drop=3, gap=.13 if front else .02, band=1)]
            if front:
                collar.append(ring(3, 64 if neck == "lapel" else 59, .72, gap=.12, drop=6, band=2))
            parts.append(["collar", 0, "", collar])
            blocks.append(block("collar", [(0, 0), (42, 0), (44, roll), (-2, roll)]))
        elif neck == "hood":
            parts.append(["hood", 0, "", [
                ring(-27, 7, 1, z=-6, gap=.12), ring(-24, 51, 1.1, z=-5, gap=.65),
                ring(-17, 81, 1.2, z=-4, gap=.84), ring(-6, 89, 1.2, z=-4, gap=.83),
                ring(3, 70, 1.1, z=-4, gap=.44), ring(6, 49, 1, z=-3, gap=.13, band=1)]])
            blocks.append(block("hood", [(0, 0), (19, 0), (26, 5), (28, 15), (24, 31), (0, 33)], 2))
        if s["sleeve"]:
            cut, length = s["sleeve"]
            upper, cuff, shape = SLEEVES[cut]
            length, cuff = pick("sleeve", length), pick("cuff", cuff)
            dims.update(sleeve=length, cuff=cuff)
            spread = .49 if length <= 32 else .25
            # Axial distance from shoulder, section circumference, fold depth.
            arm_rows = [(0, 5, 0), (.065, upper*.54, .12), (.18, upper*.89, .24), (.32, upper, .4)]
            if shape in ("puff", "bishop"):
                arm_rows += [(.56, upper*(1.13 if shape == "puff" else .94), .85),
                             (.80, upper*1.04, .76), (.89, cuff*1.29, .66), (.93, cuff, .04)]
            elif shape == "band":
                arm_rows += [(.78, upper*.82, .32), (.91, cuff, 0)]
            elif shape == "bell":
                arm_rows += [(.56, upper*.96, .23), (.84, upper+(cuff-upper)*.53, .89)]
            arm_rows.append((1, cuff, 1.32 if shape == "bell" else .08))
            sleeve_rows = []
            for f, circumference, ripple in arm_rows:
                offset = sh-1 + spread*f*length
                sleeve_rows.append(ring(2+f*length*(1-spread**2)**.5, circumference, .96,
                                        x=offset, tilt=-(1-f)*min(4, length*.14)*min(1, f*6) - .6 if f else 0,
                                        ripple=ripple, band=int(f == 1 and shape in ("band", "puff", "bishop"))))
            parts.append(["sleeve", 8, trim, sleeve_rows])
            if param in ("sleeve", "cuff"):
                focus = ["sleeve", len(sleeve_rows)-1]
            cap = min(length*.4, 13)
            hand = [(0, 0), (upper*.19, cap*.14), (upper*.35, cap*.74), (upper*.5, cap)]
            hand += [(g/2, f*length) for f, g, _ in arm_rows[4:] if f < .92]
            hand.append(((upper if shape in ("bishop", "puff", "band") else cuff)/2, length))
            blocks.append(block("sleeve", hand+[(-x, y) for x, y in reversed(hand[1:])], 2))
            if shape in ("puff", "bishop", "band"):
                blocks.append(block("cuff", [(0, 0), (cuff, 0), (cuff, 4), (0, 4)], 2))

    if s["skirt"]:
        from math import cos, pi, sin
        w, hip, h, length, cut = s["skirt"]
        w, h, length = pick("waist", w), pick("hem", h), pick("skirt", length)
        dims.update(waist=w, skirt=length, hem=h)
        rows = [ring(0, w), ring(3.5, w+1, band=1)]
        if cut == "circle":
            radius = w/(2*pi)
            h = dims["hem"] = w+2*pi*length
            rows += [ring(length*f, w+2*pi*length*f, .83, ripple=length*f*.138) for f in (.3, .63, 1)]
            arc = [(r*cos(i*pi/30), r*sin(i*pi/30)) for r, seq in
                   [(radius+length, range(31)), (radius, range(30, -1, -1))] for i in seq]
            blocks.append(block("half_circle", arc, 2))
        else:
            mid_y = min(length*.52, 20)
            rows.append(ring(mid_y, hip, .74, ripple=1.3 if cut == "pleat" else .25))
            if cut == "mermaid":
                rows.append(ring(length*.65, 92, .72, ripple=.18))
            if cut == "tier":
                for f, girth in ((.42, h*.55), (.7, h*.76)):
                    rows.extend([ring(f*length-1, girth*.95, ripple=1.65),
                                 ring(f*length, girth, ripple=2, band=1)])
            ripple = {"tier": 4.7, "mermaid": 3.1, "pleat": 2.4, "a": 1.2, "wrap": .9}.get(cut, .2)
            rows.append(ring(length, h, .74, ripple=ripple, gap=.15 if cut == "pencil" else 0))
            if cut == "tier":
                for i, (width, height) in enumerate(((h*.55, .42), (h*.76, .28), (h, .3))):
                    blocks.append(block(f"tier_{i+1}", [(0, 0), (width/2, 0), (width/2, height*length), (0, height*length)], 2))
            else:
                pts = [(c/4, y) for y, c, *_ in rows]
                if cut == "pleat":
                    pts = [(h/4, 0), (h/4, length)]
                blocks.append(block("skirt_panel", pts+[(-x, y) for x, y in reversed(pts)], 2))
        blocks.append(block("waistband", [(0, 0), (w, 0), (w, 3.5), (0, 3.5)]))
        parts.append(["skirt", 24 if cut == "pleat" else 12 if cut == "tier" else 9, cut, rows])
        focus = ["skirt", 2 if param == "waist" else len(rows)-1]

    if s["bottom"]:
        w, hip, rise, thigh, knee, hem, inseam, cut = LEGS[s["bottom"]]
        w, hem, inseam = pick("waist", w), pick("leg", hem), pick("inseam", inseam)
        dims.update(waist=w, hip=hip, rise=rise, leg=hem, inseam=inseam)
        top = waist_y
        # Both legs share the centre seam above the crotch. Each half-seat
        # becomes a complete leg below the rise, without overlapping tubes.
        seat = [ring(top, w), ring(top+4, w+1, band=1), ring(top+rise*.59, hip, .73)]
        def leg(f, girth, band=0):
            return ring(top+rise+f*inseam, girth, 1.04, x=girth*.159+f*1.3,
                        ripple=.17 if cut != "wide" else .24+f*.66, band=band)
        legs = [leg(0, thigh)]
        if s["bottom"] not in ("biker", "shorts", "bermuda"):
            legs.append(leg(.54, knee if cut != "wide" else (thigh+hem)/2))
        if cut == "rib":
            legs += [leg(.88, knee*.89), leg(.93, hem)]
        elif cut in ("denim", "short"):
            legs.append(leg(.94, hem+.5))
        legs.append(leg(1, hem, int(cut in ("rib", "short", "denim"))))
        parts.append(["leg", 6, cut, seat+legs])
        if param != "chest":
            focus = ["leg", 2 if param == "waist" else len(seat+legs)-1]
        for back in (False, True):
            adjust = 1.5 if back else -1.5
            width = w/4+adjust
            pts = [(0, 0), (width, 0), (hip/4+adjust, rise*.62), (hip/4+adjust, rise)]
            pts += [(hip/8+(r[1]/2+adjust)/2, r[0]-top) for r in legs[1:]]
            pts += [(hip/8-(r[1]/2+adjust)/2, r[0]-top) for r in reversed(legs[1:])]
            pts += [(hip/4-thigh/2, rise), (-1.4 if back else -.7, rise*.85), (0, rise*.61)]
            blocks.append(block("back_leg" if back else "front_leg", pts, 2))
        blocks.append(block("waistband", [(0, 0), (w, 0), (w, 4), (0, 4)]))
    return parts, blocks, dims, focus


def grade(a, b):
    if isinstance(a, (list, tuple)):
        assert len(a) == len(b)
        return [grade(x, y) for x, y in zip(a, b)]
    if isinstance(a, dict):
        assert a.keys() == b.keys()
        return {k: grade(v, b[k]) for k, v in a.items()}
    if isinstance(a, str):
        assert a == b
        return a
    def q(x):
        return int(x) if round(x, 4) == int(x) else round(x, 4)
    return q(a) if q(a) == q(b) else [q(a), q(b)]


def compile_catalog():
    if not STYLES:
        designs()
    data = {}
    for name, s in STYLES.items():
        low, high = s["low"], s["high"]
        a, b = make_frame(s, low), make_frame(s, high)
        assert a[3] == b[3] and s["param"] in a[2]
        data[name] = dict(group=s["group"], label=s["zh"], en=s["en"], measure=s["param"],
                          default=s["base"], sweep=[low, round((low+s["base"])/2), s["base"], high],
                          aliases=s["aliases"], parts=grade(a[0], b[0]), pieces=grade(a[1], b[1]),
                          cm=grade(a[2], b[2]), focus=a[3])
    return {"groups": GROUPS, "measures": MEASURES, "styles": data}


if __name__ == "__main__":
    output = Path(__file__).resolve().parents[1]/"src/check_garment/assets/wardrobe.json"
    catalog = compile_catalog()
    raw = json.dumps(catalog, ensure_ascii=False, separators=(",", ":")) + "\n"
    if "--check" in sys.argv:
        if output.read_text(encoding="utf-8") != raw:
            raise SystemExit("Run python3 tools/build_wardrobe.py to refresh the catalog")
    else:
        output.write_text(raw, encoding="utf-8")
    print(len(catalog["styles"]), "garments.", len(raw.encode()), "bytes")
