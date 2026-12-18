"""Build compact, deterministic display assets for the original HELIOS brand."""

from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates

ASSETS = Path(__file__).resolve().parents[1] / "assets"


def logo_assets():
    source = Image.open(ASSETS / "Helios.png").convert("RGBA")
    rgba = np.asarray(source).copy()
    alpha = rgba[:, :, 3]
    yy, xx = np.where(alpha >= 48)
    bounds = (max(0, xx.min() - 7), max(0, yy.min() - 9),
              min(source.width, xx.max() + 8), min(source.height, yy.max() + 10))
    red, green, blue = (rgba[:, :, index].astype(float) for index in range(3))
    coordinates = np.arange(source.width)[None, :]
    # Only the original navy lettering is lightened. The sun and amber star retain their colors.
    letters = (coordinates >= 500) & (blue > 1.10 * red) & (blue > green) & (red < 115)
    contrast = np.clip((blue - red - 4) / 15, 0, 1) * letters
    for channel, color in enumerate((238, 243, 251)):
        rgba[:, :, channel] = np.rint(rgba[:, :, channel] * (1 - contrast) + color * contrast).astype("uint8")
    light_wordmark = source.crop(bounds)
    light_wordmark.thumbnail((550, 240), Image.Resampling.LANCZOS)
    light_wordmark.save(ASSETS / "helios-light.webp", lossless=True, method=6)
    wordmark = Image.fromarray(rgba).crop(bounds)
    wordmark.thumbnail((550, 240), Image.Resampling.LANCZOS)
    wordmark.save(ASSETS / "helios-dark.webp", lossless=True, method=6)
    symbol = source.crop((0, bounds[1], 494, bounds[3]))
    symbol.thumbnail((100, 100), Image.Resampling.LANCZOS)
    symbol.save(ASSETS / "helios-symbol.webp", lossless=True, method=6)


def solar_asset():
    """Procedural photosphere illustration with a corona and directional strands."""
    rng = np.random.default_rng(38)
    extent = np.linspace(-1.38, 1.38, 700)
    x, y = np.meshgrid(extent, extent)
    radius = np.hypot(x, y)
    angle = np.arctan2(y, x)
    z = np.sqrt(np.maximum(0, 1 - np.minimum(radius, 1) ** 2))
    longitude = np.arctan2(x, z + .001) / np.pi + .5
    latitude = np.arcsin(np.clip(y, -.999, .999)) / np.pi + .5
    noise = np.zeros_like(x)
    for frequency, amplitude in ((8, .45), (26, .25), (70, .16), (150, .10), (290, .04)):
        sampled = map_coordinates(rng.random((frequency, frequency)),
                                  [latitude * (frequency - 1), longitude * (frequency - 1)],
                                  order=3, mode="reflect")
        noise += amplitude * sampled
    warp = (longitude * 30 + 2.1 * np.sin(latitude * 19 + noise*15)) * np.pi
    strands = np.maximum(0, np.cos(warp)) ** 8
    clumps = np.exp(-((x+.31)**2 + (y+.21)**2)/.09) + .7*np.exp(-((x-.28)**2+(y-.37)**2)/.09)
    granules = np.random.default_rng(98).normal(0, .021, x.shape)
    surface = np.clip(.22 + .71*noise + .11*strands*clumps + .10*clumps + granules, 0, 1)
    surface *= .37 + .63 * z**.35
    surface += .24 * np.exp(-((radius-.992)/.016)**2)
    angular = np.clip(.5 + .18 * np.sin(5*angle + .8) + .13 * np.sin(17*angle + 1)
                      + .10 * np.sin(47*angle + 4*radius) + .06 * np.sin(111*angle + 18*radius), .05, 1)
    corona = .72 * np.exp(-13*np.maximum(radius-1, 0)) * angular**1.45
    corona += .55 * np.exp(-((radius-1)/.012)**2)
    luminosity = np.where(radius <= 1, surface, corona)
    palette = np.array([[19, 3, 8], [91, 18, 9], [177, 50, 12], [237, 101, 24],
                        [253, 157, 53], [255, 220, 123], [255, 247, 217]])
    stops = [0, .13, .29, .43, .62, .81, 1]
    rgb = np.stack([np.interp(luminosity, stops, palette[:, i]) for i in range(3)], axis=2)
    falloff = np.clip((1.38 - radius)/.19, 0, 1)
    opacity = np.where(radius < 1, 1, np.clip(corona*2.7, 0, 1)*falloff)
    image = Image.fromarray(np.dstack([rgb, opacity * 255]).astype("uint8"))
    image.save(ASSETS / "solar-illustration.webp", quality=87, method=6)


if __name__ == "__main__":
    logo_assets()
    solar_asset()
