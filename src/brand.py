"""Shared artwork for the window, taskbar and executable."""
from PIL import Image, ImageDraw


def icon(size=64):
    im = Image.new("RGBA", (512, 512))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((8,8,504,504), 122, "#102942")
    d.rounded_rectangle((120,66,362,450), 100, "#f2f8ff")
    d.ellipse((157,105,325,273), fill="#107468")
    d.ellipse((202,150,280,228), fill="#b2ffde")
    for y in (324,374):
        d.rounded_rectangle((180,y,300,y+22),11,"#102942")
    d.ellipse((288,272,493,477), fill="#102942")
    d.ellipse((304,288,477,461), fill="#58edb9")
    d.rounded_rectangle((336,359,445,390),12,"#102942")
    d.rounded_rectangle((375,320,406,429),12,"#102942")
    return im.resize((size,size),Image.Resampling.LANCZOS)
