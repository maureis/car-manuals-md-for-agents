"""The palette of an exported figure keeps small coloured parts."""

import io

from PIL import Image, ImageDraw

from kb import figures


def shaded_drawing():
    return Image.linear_gradient("L").resize((800, 400)).convert("RGB")


def test_small_pink_arrow_stays_pink():
    im = shaded_drawing()
    ImageDraw.Draw(im).rectangle((300, 200, 330, 215), fill=(240, 150, 180))
    data, _ = figures.webp_bytes(im)
    r, g, b = Image.open(io.BytesIO(data)).convert("RGB").getpixel((315, 207))
    assert r - g > 60


def test_grey_drawing_loses_no_colour():
    im = shaded_drawing()
    assert not figures.loses_colour(im, im.quantize(16).convert("RGB"))


def test_colour_turned_grey_is_noticed():
    for colour in ((240, 150, 180), (255, 0, 0)):
        im = Image.new("RGB", (100, 100), colour)
        assert figures.loses_colour(im, im.convert("L").convert("RGB"))
