# config.py

# -----------------------
# Drone Config (dynamic)
# -----------------------
TELLO_IPS = {}      # will be updated from the interface: name -> ip
IP_TO_NAME = {}     # will be updated from the interface: ip -> name

TELLO_PORT = 8889
LOCAL_PORT = 9000

# -----------------------
# Formation definitions
# -----------------------
formations = {
    # Coordinates: (X, Y, Z). X: (+)right/(-)left, Y: (+)forward/(-)backward, Z: (+)up/(-)down (cm)
    "Square_xy": [
        (70, -65, 0),
        (0, 0, 0),
        (0, 0, 0),
        (70, 65, 0),
    ],
    # Up 100cm
    "up_100": [
        (0, 0, 100),
        (0, 0, 100),
        (0, 0, 100),
        (0, 0, 100),
    ],
    # Return to Line Formation after performing "Square_xy"
    "line": [
        (-70, 65, 0),
        (0, 0, 0), 
        (0, 0, 0), 
        (-70, -65, 0),
    ]
}

def build_go_cmds_for_formation(formation_name):
    """Build a list of 'go' commands for a specific formation."""
    coords = formations.get(formation_name, [])
    cmds = {}
    # The 'zip' command assigns coordinates in the alphabetical order of the drone names
    for (name, ip), (x, y, z) in zip(sorted(TELLO_IPS.items()), coords):
        cmds[ip] = f"go {x} {y} {z} 50"
    return cmds