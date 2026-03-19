import ezdxf
import argparse
import numpy as np
import matplotlib.pyplot as plt
from math import ceil

# Constants
INDEX = 1.53  # Refractive index
FOCAL_LENGTH = 40  # [mm]
DIAMETER = 25.4  # [mm]
NUM_SEGMENTS = 4  # Lens segmentations
RADIUS_OF_CURVATURE = FOCAL_LENGTH * (INDEX - 1)
THICKNESS = 0.5  # [mm]
LDA = 0.299792  # [mm], (1 THz)

OUTPUT_PNG="lens.png"
OUTPUT_DXF="lens_profile.dxf"

parser = argparse.ArgumentParser(
    formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    description="Fresnel lens profile generator",
)
parser.add_argument("-i", type=float, default=INDEX,
                    metavar="INDEX", dest="index",
                    help="Refractive index of the lens material")
parser.add_argument("-fl", type=float, default=FOCAL_LENGTH,
                    help="Focal length in mm")
parser.add_argument("-d", type=float, default=DIAMETER,
                    help="Lens diameter in mm")
parser.add_argument("-n", type=int, default=NUM_SEGMENTS,
                    help="Number of Fresnel segments")
parser.add_argument("-t", type=float, default=THICKNESS,
                    help="Lens center thickness in mm")
parser.add_argument("-lda", type=float, default=LDA,
                    help="Wavelength in mm")
parser.add_argument("-op", "--png-file", type=str, default=OUTPUT_PNG,
                    metavar="FILE",
                    help="Path of generated profile preview")
parser.add_argument("-od", "--dxf-file", type=str, default=OUTPUT_DXF,
                    metavar="FILE",
                    help="Path of generated DXF output")
opts = parser.parse_args()


def compute_lens_profile():
    radius = np.linspace(0, opts.d / 2 + 0.1, 1000)
    radius_of_curvature = opts.fl * (opts.index - 1)
    y = radius**2 / (2 * radius_of_curvature)
    y = y[-1] - y
    d = opts.lda / opts.index
    y = y[::-1]
    indices = np.arange(0, len(y), ceil(len(y) / opts.n))

    for i in indices:
        y[i:] -= d * (y[i] // d)
    y = y[::-1]
    y += opts.t
    return radius, y, indices


def plot_lens_profile(radius, y, diameter):
    fig, ax = plt.subplots(figsize=(diameter, y.max()))
    ax.fill_between(
        np.concatenate([-radius[::-1], radius]), np.concatenate([y[::-1], y]), alpha=0.2
    )
    for pos in ["top", "right", "left", "bottom"]:
        ax.spines[pos].set_visible(False)
    ax.set(xticks=[], yticks=[], xticklabels=[], yticklabels=[])
    fig.savefig(opts.png_file, dpi=320)
    plt.show()


def save_lens_profile(radius, y, indices):
    doc = ezdxf.new(dxfversion="R2010")
    msp = doc.modelspace()

    indices = np.concatenate((indices, [len(y) - 1]))
    slices = [slice(indices[i], indices[i + 1] - 2) for i in range(len(indices) - 1)]
    connecting_points = [
        (radius[indices[i + 1]], y[indices[i + 1]]) for i in range(len(indices) - 1)
    ]
    spline_coords = [[(x, y) for x, y in zip(radius[s], y[s])] for s in slices]

    for i in range(len(spline_coords)):
        msp.add_spline(spline_coords[i])
        msp.add_line(spline_coords[i][-1], connecting_points[i])

    msp.add_line(connecting_points[-1], (radius[-1], 0))
    msp.add_line((radius[-1], 0), (0, 0))
    msp.add_line((0, 0), (0, y[0]))

    # Set document units to mm
    doc.header["$INSUNITS"] = 4

    # Save the DXF document to a file
    doc.saveas(opts.dxf_file)


if __name__ == "__main__":
    radius, y, indices = compute_lens_profile()
    if opts.png_file: plot_lens_profile(radius, y, opts.d)
    if opts.dxf_file: save_lens_profile(radius, y, indices)
