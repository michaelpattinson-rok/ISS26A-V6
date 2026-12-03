"""Pixel layouts shared by the gallery's camera builder and exporter."""

LONG_EDGE = 7680
HALF_EDGE = 3840
CONNECTOR_CANVAS = (1860, 1112)

# Camera names, captions, panel coordinates on an 1860 by 1112 canvas,
# source boards, target, viewing direction, orthographic span and up axis.
CONNECTOR_PANELS = (
    ('Detail host pin keys', 'Host and card pin keys / Motherboard underside',
     (44,186,1018,818), 'Motherboard', (25.5,0,-1.59), (0,0,-1), 58, (0,1,0)),
    ('Detail SD socket', 'Factory fitted J4 / Motherboard front',
     (1092,186,286,244), 'Motherboard', (36.5,-13.15,0), (0,0,1), 18.5, (0,1,0)),
    ('Detail motherboard seam', 'Seam J2 / Motherboard underside',
     (1092,510,538,220), 'Motherboard', (75,0,-1.59), (0,0,-1), 31.5, (0,1,0)),
    ('Detail daughterboard seam', 'Seam J1 / Upright front',
     (1092,810,546,242), 'Daughterboard', (75,-.8,5.38), (0,-1,0), 34, (0,0,1)),
)


def scaled_size(size, reference, long_edge=LONG_EDGE):
    return tuple(round(n * long_edge / reference) for n in size)
