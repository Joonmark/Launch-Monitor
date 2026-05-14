# Pi Launch Monitor

A DIY golf launch monitor built on a Raspberry Pi 5. Measures ball speed, launch angle, and estimated carry distance using a Doppler radar sensor and camera-based computer vision. Features a built-in 7" touchscreen for on-device display and control. Designed for portability — runs off a battery bank at the driving range with no phone or internet required.

---

## Features

- **Ball speed** via OmniPreSense OPS243-A Doppler radar (USB serial)
- **Launch angle** via Raspberry Pi Camera Module 3 + OpenCV ball tracking
- **Estimated carry distance** via physics engine (projectile motion + Magnus lift, club-based spin presets)
- **Device leveling correction** via MPU-6050 IMU over I2C
- **Shot history** logged to on-device SQLite database
- **7" touchscreen UI** built with Kivy — fullscreen, touch-native, no phone required
- **Mobile dashboard** also available via Pi hotspot for phone viewing

---

## Hardware

| Component | Purpose | Est. Cost |
|---|---|---|
| Raspberry Pi 5 (4GB) | Main compute | ~$60 |
| 32GB microSD (Class A2) | OS + storage | ~$10 |
| Pi 5 active cooler | Thermal management | ~$5 |
| 30W USB-C PD battery bank (10,000mAh+) | Portable power | ~$30 |
| OmniPreSense OPS243-A | Ball + club speed (radar) | ~$50 |
| Raspberry Pi Camera Module 3 | Launch angle + ball path | ~$25 |
| MPU-6050 IMU breakout | Device leveling | ~$5 |
| Raspberry Pi 7" Touchscreen Display | On-device UI, DSI connection | ~$80 |
| Weatherproof enclosure (250mm × 160mm+) | Houses Pi, screen, radar, camera | ~$20 |
| Cables, jumper wires, breadboard | Misc wiring | ~$10 |

**Estimated total: ~$295**

---

## Software Stack

- **OS:** Raspberry Pi OS Lite (64-bit, headless)
- **Language:** Python 3.11+
- **Key packages:** `pyserial`, `opencv-python`, `numpy`, `scipy`, `fastapi`, `uvicorn`, `kivy`
- **Database:** SQLite (built-in)
- **Touchscreen UI:** Kivy (fullscreen, runs natively on the 7" DSI display)
- **Mobile UI:** React (served by FastAPI over hotspot, optional phone access)

---

## Project Structure

```
pi-launch-monitor/
├── README.md
├── requirements.txt
├── config.py                  # Club spin presets, sensor calibration values
├── sensors/
│   ├── radar.py               # OPS243-A serial reader + speed filtering
│   ├── camera.py              # OpenCV ball detection + launch angle calc
│   └── imu.py                 # MPU-6050 tilt correction
├── physics/
│   └── trajectory.py          # Carry distance + ball flight model
├── api/
│   └── main.py                # FastAPI server + shot endpoints
├── ui/
│   ├── app.py                 # Kivy app entry point
│   ├── screens/
│   │   ├── shot_view.py       # Main shot metrics screen
│   │   ├── history.py         # Shot history swipe panel
│   │   └── settings.py        # Club selector + calibration
│   └── assets/                # Fonts, icons
├── frontend/
│   └── ...                    # React dashboard (optional mobile view)
├── data/
│   └── shots.db               # SQLite shot history (auto-created)
└── scripts/
    ├── setup.sh               # Dependency install + system config
    └── start.sh               # Launch all services on boot
```

---

## Build Phases

### Phase 1 — Radar
Get the OPS243-A reading ball speeds over USB serial. Filter for golf-ball-range speeds (50–200 mph). Validate sensor output before building further.

### Phase 2 — Camera + launch angle
Mount the Pi Camera, implement OpenCV background subtraction to detect and track the ball for the first 10–15 frames post-impact. Calculate vertical departure angle from the tracked path.

### Phase 3 — Physics engine
Combine ball speed (radar) and launch angle (camera) into a trajectory model. Use club-based spin presets to estimate Magnus lift. Output estimated carry distance.

### Phase 4 — Touchscreen UI
Build the Kivy app with three screens: shot view (large metrics display), history panel, and settings (club selector + calibration). Configure Kivy to launch fullscreen on boot via `systemd`. The 7" DSI display requires no additional drivers on Pi OS.

### Phase 5 — Hotspot + mobile view
Stand up FastAPI + React dashboard as an optional secondary display. Configure Pi as a Wi-Fi hotspot (`hostapd` + `dnsmasq`) so phones can connect at the range.

---

## Club Spin Presets

Spin rate is estimated by club selection since no spin sensor is used. These defaults can be tuned in `config.py`.

| Club | Backspin (RPM) |
|---|---|
| Driver | 2,600 |
| 3-wood | 3,500 |
| 5-iron | 5,000 |
| 7-iron | 6,500 |
| Pitching wedge | 8,500 |

---

## Setup

> Full setup instructions will be added as each phase is completed.

```bash
git clone https://github.com/yourusername/pi-launch-monitor.git
cd pi-launch-monitor
chmod +x scripts/setup.sh
./scripts/setup.sh
```

---

## Known Limitations

- **No spin sensor** — backspin is estimated from club presets, not measured. Carry accuracy is within ~5–8 yards for typical swing speeds.
- **Outdoor lighting variance** — camera-based ball tracking requires tuning for different lighting conditions. Works best in daylight.
- **Single-plane tracking** — launch angle is measured in the vertical plane only. Horizontal direction (left/right) requires a second camera angle.

---

## Roadmap

- [ ] Phase 1: Radar speed reading
- [ ] Phase 2: Camera launch angle
- [ ] Phase 3: Carry distance physics
- [ ] Phase 4: Touchscreen UI (Kivy)
- [ ] Phase 5: Hotspot + mobile dashboard
- [ ] Phase 6 (future): 3D printed enclosure
- [ ] Phase 7 (future): Second camera for horizontal direction
- [ ] Phase 8 (future): Strobed IR camera for spin detection

---

## License

MIT
