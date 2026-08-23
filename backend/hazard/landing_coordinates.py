from backend.geospatial.paired_data import LROCFootprint


FOOTPRINT = LROCFootprint(
    upper_left_lat=-2.21,
    upper_left_lon=3.13,
    upper_right_lat=-2.21,
    upper_right_lon=3.26,
    lower_right_lat=-3.60,
    lower_right_lon=3.33,
    lower_left_lat=-3.61,
    lower_left_lon=3.20,
)

LROC_LINES = 52224
LROC_SAMPLES = 5064
SR_SIZE = 80


def lroc_pixel_to_geographic(
    row,
    col,
    footprint,
    lines=LROC_LINES,
    samples=LROC_SAMPLES,
):
    """
    Convert an LROC image pixel into
    approximate lunar latitude and longitude.
    """

    if not (0 <= row <= lines - 1):
        raise ValueError("LROC row is outside the image.")

    if not (0 <= col <= samples - 1):
        raise ValueError("LROC column is outside the image.")

    u = col / (samples - 1)
    v = row / (lines - 1)

    latitude = (
        (1 - u) * (1 - v) * footprint.upper_left_lat
        + u * (1 - v) * footprint.upper_right_lat
        + u * v * footprint.lower_right_lat
        + (1 - u) * v * footprint.lower_left_lat
    )

    longitude = (
        (1 - u) * (1 - v) * footprint.upper_left_lon
        + u * (1 - v) * footprint.upper_right_lon
        + u * v * footprint.lower_right_lon
        + (1 - u) * v * footprint.lower_left_lon
    )

    return float(latitude), float(longitude)


def sr_pixel_to_lroc_pixel(
    sr_row,
    sr_col,
    sr_size=SR_SIZE,
    lines=LROC_LINES,
    samples=LROC_SAMPLES,
):
    """
    Convert an 80x80 super-resolution pixel
    into the corresponding LROC pixel.
    """

    if not (0 <= sr_row <= sr_size - 1):
        raise ValueError("SR row is outside the SR image.")

    if not (0 <= sr_col <= sr_size - 1):
        raise ValueError("SR column is outside the SR image.")

    lroc_row = (
        sr_row / (sr_size - 1)
    ) * (lines - 1)

    lroc_col = (
        sr_col / (sr_size - 1)
    ) * (samples - 1)

    return float(lroc_row), float(lroc_col)


def landing_zone_coordinates(
    sr_row,
    sr_col,
):
    """
    Convert an SR landing-zone center
    into approximate lunar coordinates.
    """

    lroc_row, lroc_col = sr_pixel_to_lroc_pixel(
        sr_row,
        sr_col,
    )

    latitude, longitude = lroc_pixel_to_geographic(
        lroc_row,
        lroc_col,
        FOOTPRINT,
    )

    return latitude, longitude


def main():
    # Current best landing-zone center
    sr_row = 25.5
    sr_col = 72.5

    lroc_row, lroc_col = sr_pixel_to_lroc_pixel(
        sr_row,
        sr_col,
    )

    latitude, longitude = landing_zone_coordinates(
        sr_row,
        sr_col,
    )

    print("LANDING ZONE COORDINATES")
    print("------------------------")
    print(
        f"SR PIXEL:     ({sr_row:.1f}, {sr_col:.1f})"
    )
    print(
        f"LROC PIXEL:   ({lroc_row:.2f}, {lroc_col:.2f})"
    )
    print(
        f"LATITUDE:     {latitude:.8f}"
    )
    print(
        f"LONGITUDE:    {longitude:.8f}"
    )


if __name__ == "__main__":
    main()