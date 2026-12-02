"""Fit datums in mm. X is from the host nose, Y from center, Z from the base top."""
BASE = (112, 43.8, 1.6)  # Maximum envelope at the guide lands.
BODY_WIDTH = 41.6
RAIL_RELIEFS = ((15, 47), (56, 98))  # Circular relief ends, radius (rail width − body width)/2.
UP = (47, 98, 2.4, 36.4)
FOOT_X = (55, 95)
FOOT_Y = 4.1
BRACKET_HALF_WIDTH = 6.2
BRACKET = [(x,y) for x in FOOT_X for y in (-FOOT_Y,FOOT_Y)]
FEET = [(x,y) for x in (54,96) for y in (-10.5,10.5)]
UP_SCREWS = [(60,4.55),(90,4.55)]
FAR = (104,110, -17.8,-11.8)
# Positive Y appears to the right looking hostward with Z up.
STATIONS = [(1,65,-1,8.3785),(2,65,1,6.8551),(3,85,-1,7.9375),(4,85,1,0.0)]

def upper_leads(x, side):
    return [(x+4.5*side+dx,32.1) for dx in (-2,0,2)]

def lower_landing(x, side):
    """X, Y center and Y direction from red anode to cathode. Ceramic faces +Z."""
    toward_web = 1 if x == 65 else -1
    return x + 8.2*toward_web, 10.55*side, toward_web

# The existing detector plane stays on its datums. Only the solder tongue seats at Z=0.
TOE = (61.25, 88.75)
EAR = (98, 104, 23.5, 30.5)
UPPER_FIXINGS = ((50, 27), (101, 27))  # Round first; 2.8 × 2.2 horizontal slot second.
SEAM_X = tuple(62.25 + 1.5*i for i in range(18))
TOOL_TIP = (-1.15, 0.65)  # Y and Z in the installed frame.
# Elevation from horizontal and yaw toward positive X from negative Y, degrees.
TOOL_ANGLES = ((18,36),(19,-8),(19,-20),(18,-32),(20,8),(20,0),
               (20,-16),(20,-16),(19,-24),(19,24),(20,12),(20,12),
               (20,12),(20,-12),(18,32),(18,20),(20,4),(19,-20))
TOOL_PROFILE = ((0,.30),(4,.70),(8,1.15),(18,1.15),(26,3.0),(50,3.0))
TOOL_MARGIN = .25
