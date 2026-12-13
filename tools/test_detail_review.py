from PIL import Image, ImageDraw
from pipeline.detail_review import locate


def test_small_difference_is_located():
    original = Image.new('RGB', (240, 120), 'white')
    generated = original.copy()
    ImageDraw.Draw(generated).rectangle((90, 40, 98, 47), fill='red')
    regions = locate(original, generated)
    assert regions
    x1, y1, x2, y2 = regions[0]['box']
    assert x1 <= 90 < 98 <= x2 and y1 <= 40 < 47 <= y2


def test_identical_images_have_no_differences():
    image = Image.new('RGB', (100, 100), 'white')
    assert locate(image, image) == []
