"""Decoder for Google's encoded polyline format.

Valhalla returns route geometry as an encoded polyline with 1e-6 precision
(six decimal places), not the 1e-5 used by Google Maps. Getting this wrong
produces routes that are visibly "shrunk" toward the origin by a factor of
ten -- a classic gotcha, hence the dedicated module and tests.

Reference: https://valhalla.github.io/valhalla/decoding/
"""


def decode_polyline6(encoded: str) -> list[list[float]]:
    """Decode an encoded polyline into [lon, lat] pairs (GeoJSON order)."""
    coords: list[list[float]] = []
    index = lat = lon = 0
    length = len(encoded)

    while index < length:
        for is_lon in (False, True):
            shift = result = 0
            while True:
                byte = ord(encoded[index]) - 63
                index += 1
                result |= (byte & 0x1F) << shift
                shift += 5
                if byte < 0x20:
                    break
            delta = ~(result >> 1) if result & 1 else result >> 1
            if is_lon:
                lon += delta
            else:
                lat += delta
        coords.append([lon / 1e6, lat / 1e6])

    return coords
