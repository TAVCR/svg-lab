import cv2
import numpy as np
from pipeline.isolated import ring, isolated_layers


def test_round_only_when_supported():
    for radius, expected in [(80, True), (60, False)]:
        mask = np.zeros((200, 200), "uint8")
        cv2.ellipse(mask, (100, 100), (80, radius), 0, 0, 360, 1, 10)
        result = ring(mask, 4, np.array([30, 80, 90]))
        assert (result is not None) == expected
        if expected:
            assert result.get("fill-rule") == "evenodd"


def test_disconnected_inks_keep_their_edges():
    src = np.full((100, 160, 4), 255, "uint8")
    src[10:90, 10:65, :3] = [12, 30, 50]
    src[10:90, 90:150, :3] = [10, 170, 210]
    src[10:90, 65, :3] = [134, 143, 153]
    mask = src[:, :, 0] < 200
    palette = np.array([[12, 30, 50], [10, 170, 210]])

    def layers():
        return isolated_layers(src[:, :, :3].astype(float), mask, palette, src)

    a, b = layers()
    assert 0.45 < a[1][30, 65] < 0.55
    assert b[1][30, 65] == 0
    src[30:50, 30:50, :3] = palette[1]
    assert layers() is None
