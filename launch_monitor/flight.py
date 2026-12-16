"""Ball-flight model: carry distance from ball speed, launch angle and (assumed) spin."""
from __future__ import annotations

import math

MASS = 0.04593          # kg
DIAMETER = 0.04267      # m
RADIUS = DIAMETER / 2
AREA = math.pi * RADIUS**2
RHO = 1.225             # kg/m^3, sea level 15 C
G = 9.81
M_TO_YD = 1.09361
MPH_TO_MS = 0.44704

# Typical tour backspin (rpm) by club, used because a single camera cannot measure spin.
DEFAULT_SPIN = {
    "driver": 2700, "3w": 3650, "5w": 4350, "hybrid": 4450,
    "3i": 4650, "4i": 4850, "5i": 5350, "6i": 6250, "7i": 7000,
    "8i": 7950, "9i": 8650, "pw": 9300, "gw": 9800, "sw": 10200,
}


def _coeffs(v: float, omega: float) -> tuple[float, float]:
    """Drag and lift coefficients from spin factor S = r*omega/v."""
    s = RADIUS * omega / max(v, 1e-6)
    # Fitted to TrackMan PGA Tour averages (driver/3w/7i/PW carries within ~6 yd).
    cd = 0.16 + 0.30 * s
    cl = 2.0 * s / (1 + 7.0 * s)
    return cd, cl


def simulate(ball_speed_ms: float, launch_deg: float, spin_rpm: float,
             dt: float = 0.002, spin_decay_s: float = 25.0) -> dict:
    """2-D RK4 flight in the vertical plane. Returns carry (m), apex (m), flight time (s)."""
    a = math.radians(launch_deg)
    state = [0.0, 0.0, ball_speed_ms * math.cos(a), ball_speed_ms * math.sin(a)]
    omega0 = spin_rpm * 2 * math.pi / 60
    k = 0.5 * RHO * AREA / MASS

    def deriv(t, s):
        _, _, vx, vy = s
        v = math.hypot(vx, vy)
        cd, cl = _coeffs(v, omega0 * math.exp(-t / spin_decay_s))
        # Drag opposes velocity; lift (backspin) is perpendicular, rotated +90 deg.
        ax = -k * v * (cd * vx + cl * vy)
        ay = -k * v * (cd * vy - cl * vx) - G
        return [vx, vy, ax, ay]

    t, apex = 0.0, 0.0
    prev = state
    while state[1] >= 0 or t == 0:
        prev = state
        k1 = deriv(t, state)
        k2 = deriv(t + dt / 2, [s + dt / 2 * d for s, d in zip(state, k1)])
        k3 = deriv(t + dt / 2, [s + dt / 2 * d for s, d in zip(state, k2)])
        k4 = deriv(t + dt, [s + dt * d for s, d in zip(state, k3)])
        state = [s + dt / 6 * (a1 + 2 * a2 + 2 * a3 + a4)
                 for s, a1, a2, a3, a4 in zip(state, k1, k2, k3, k4)]
        t += dt
        apex = max(apex, state[1])
        if t > 20:
            break
    # Interpolate landing point at y = 0.
    frac = prev[1] / (prev[1] - state[1]) if prev[1] != state[1] else 0
    carry = prev[0] + frac * (state[0] - prev[0])
    return {"carry_m": carry, "apex_m": apex, "flight_time_s": t - dt * (1 - frac)}


def carry_yards(ball_speed_mph: float, launch_deg: float, spin_rpm: float) -> float:
    return simulate(ball_speed_mph * MPH_TO_MS, launch_deg, spin_rpm)["carry_m"] * M_TO_YD
