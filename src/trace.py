"""เส้นขอบที่ AI ลากบนรูป (พิกัด 0-1000) <-> หน่วยโมเดล และวัดว่าเงาโมเดลตรงกับรูปแค่ไหน"""
from PIL import Image, ImageChops, ImageDraw

HEIGHT = 8          # ด้านยาวของรูป = 8 หน่วยโมเดล
SIDE = 250          # ย่อก่อนเทียบ พอสำหรับวัดเงา และ floodfill ไม่ช้า
GOOD = 0.75         # shortcut: เกณฑ์ตั้งจากการลากเส้นคาลิปเปอร์ตัวอย่างตัวเดียว ปรับเมื่อมีสินค้ามากขึ้น


def units(size):
    """หน่วยโมเดลต่อ 1 หน่วยรูป แนวนอนและแนวตั้ง"""
    w, h = size
    return HEIGHT * w / max(w, h) / 1000, HEIGHT * h / max(w, h) / 1000


def _mask(path):
    """เงาสินค้าจากรูปพื้นหลังขาว  พื้นหลังไม่ขาวคืน None"""
    im = Image.open(path).convert("RGB").resize((SIDE, SIDE))
    px = im.load()
    border = [(i, j) for i in range(SIDE) for j in (0, SIDE - 1)]
    border += [(j, i) for i, j in border]
    white = [p for p in border if min(px[p]) >= 235]
    if len(white) < 0.9 * len(border):
        return None
    for p in white:
        if px[p] != (255, 0, 255):
            ImageDraw.floodfill(im, p, (255, 0, 255), thresh=22)
    mask = Image.new("L", im.size)
    mask.putdata([0 if im.getpixel((x, y)) == (255, 0, 255) else 255
                  for y in range(SIDE) for x in range(SIDE)])
    return mask


def pick(images):
    """คืน (รูปเรียงให้รูปลากเส้นอยู่แรก, ขนาดรูปแรก, เงา หรือ None)"""
    for image in images:
        try:
            mask = _mask(image)
        except OSError:
            continue
        if mask:
            with Image.open(image) as im:
                return [image, *[i for i in images if i != image]], im.size, mask
    try:
        with Image.open(images[0]) as im:
            return images, im.size, None
    except OSError:
        return images, (1000, 1000), None


def _convert(parts, point):
    return [{**p, "size": [p["size"][0], [point(*q) for q in p["size"][1]]]}
            if p.get("shape") == "outline" else p for p in parts]


def to_units(parts, size):
    sx, sy = units(size)
    return _convert(parts, lambda u, v: [round((u - 500) * sx, 3), round((500 - v) * sy, 3)])


def to_image(model, size):
    """โมเดลที่บันทึกแล้ว -> พิกัดรูป สำหรับส่งกลับให้ AI แก้"""
    sx, sy = units(size)
    return {**model, "parts": _convert(model["parts"], lambda x, y: [round(x / sx + 500), round(500 - y / sy)])}


def match(mask, parts):
    """parts = พิกัดรูปตามที่ AI ตอบ  คืน (ซ้อนทับกัน, รูปที่ขาด, โมเดลที่เกิน) เป็นสัดส่วน 0-1"""
    drawn = Image.new("L", mask.size)
    draw = ImageDraw.Draw(drawn)
    for p in parts:
        if p.get("shape") == "outline" and not p.get("guessed"):
            draw.polygon([(u * SIDE / 1000, v * SIDE / 1000) for u, v in p["size"][1]], fill=255)
    area = lambda im: im.histogram()[255]
    both, union = area(ImageChops.darker(mask, drawn)), area(ImageChops.lighter(mask, drawn))
    if not union:
        return 0.0, 1.0, 0.0
    return both / union, (area(mask) - both) / union, (area(drawn) - both) / union
