"""Custom drawing for gfx/system.tsv: title-screen subtractive underlay (5509_34) matching 5509_42."""
import numpy as np
from PIL import Image

import gfx


def underlay(im, row):
    """Rebuild the left 108 px of 5509_34 (the subtractive BG cutout under ©Takahiro Seguchi) from 5509_09 at (29, 204),
    masked to the exact non-transparent alpha of our redrawn 5509_42 placed at dx=1. Right half (©PANDORA BOX) stays."""
    recs = gfx.recipes("system")
    fg = gfx.draw("5509_42", recs["5509_42"])[0]
    mask = np.array(fg.getchannel("A")) > 0
    bg = np.array(gfx.picture("5509_09").convert("RGBA"))[204:220, 29:29 + 108]
    out = np.array(im.convert("RGBA"))
    out[:, :108] = (0, 0, 0, 0)
    out[:, 1:105][mask] = bg[:, 1:105][mask]
    return Image.fromarray(out, "RGBA")
