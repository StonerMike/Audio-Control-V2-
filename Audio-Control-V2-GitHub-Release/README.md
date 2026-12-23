# Audio Control V2

A fully customizable, hardware-integrated **Linux DJ Console, Dual-Deck Mixer & PipeWire/PulseAudio Suite** built with Python and PyQt6 — engineered for ultra-low CPU & GPU usage (~0.4%–0.5% GPU during playback) with native plug-and-play USB MIDI + LED support for the **Hercules DJ Console Mk4**.

---

## Screenshots

### Dual Pioneer Decks (`Neon Cyber Tron` & Custom `Hercules DJ Console Mk4` Skins)
![Dual Pioneer Decks - Neon Cyber Tron](docs/screenshots/10-pioneer-decks-neon-cyber.png)

![Dual Pioneer Decks - Hercules DJ Console Mk4 Skin](docs/screenshots/09-pioneer-decks-hercules-mk4-skin.png)

### Multi-Window Detachable Docks & 15 Deck Skins Menu
| Detachable Floating Docks Workspace | 15 Pioneer Deck Skins & Studio Menu |
| :---: | :---: |
| ![Detachable Docks Workspace](docs/screenshots/02-detachable-docks-workspace.png) | ![Pioneer Deck Skins Menu](docs/screenshots/07-pioneer-deck-skins-menu.png) |

### Hardware Mirror, Deck Volumes & Color Filter Sub
| Cross DJ Decks & Mk4 Hardware Mirror | Deck Volumes, Trim & Crossfader Contour |
| :---: | :---: |
| ![Cross DJ Decks Mk4 Mirror](docs/screenshots/03-cross-dj-decks-mk4-mirror.png) | ![Deck Volumes](docs/screenshots/04-deck-volumes-trim-contour.png) |

| Color Filter Sub (LPF / HPF Sweep & Sub Punch) | Dual-Deck Split Playlist View |
| :---: | :---: |
| ![Color Filter Sub](docs/screenshots/01-color-filter-sub-lpf-hpf.png) | ![Dual Playlist Split View](docs/screenshots/05-dual-playlist-split-view.png) |

### DJ Crate & Web Stream Playlist (Compact & Full-Screen)
| Compact Crate View | Full-Screen Crate & Web Stream View |
| :---: | :---: |
| ![DJ Crate Compact](docs/screenshots/08-dj-crate-playlist-compact.png) | ![DJ Crate Fullscreen](docs/screenshots/06-dj-crate-playlist-fullscreen.png) |

---

## Live Mix Video Demos (< 10 MB GitHub-Ready)

> **Tip for GitHub Inline Video Player:** Both demo clips in `docs/demos/` are optimized under **10 MB** (`8.2 MB` & `7.9 MB`). When editing `README.md` on GitHub.com, drag and drop both `.mp4` files from `docs/demos/` directly into the README editor to embed GitHub's native playable `<video>` players!

- **Demo 1 — Compact View & Classic Technics 1020 Theme (GTA 6 Mix, 720p):** [`docs/demos/Audio-Control-V2-Demo-1.mp4`](docs/demos/Audio-Control-V2-Demo-1.mp4)
- **Demo 2 — Desktop Full View & Obsidian Void Theme (Ambient DnB Mix, 720p):** [`docs/demos/Audio-Control-V2-Demo-2.mp4`](docs/demos/Audio-Control-V2-Demo-2.mp4)

### Traktor Kontrol S4 Deck Skin, Studio Broadcast Block Faders & YouTube Stream Playback
![Traktor Kontrol S4 & Studio Broadcast Block Faders](docs/screenshots/11-pioneer-decks-traktor-s4-studio-broadcast.png)

## Why Audio Control V2 Stands Out

- **Compact & Full-Screen Adaptive Across Every Tab:** Switch effortlessly between a compact desktop footprint and full-screen club console mode across every tab, including symmetrical full-screen Pioneer decks with saved Compact & Full-Screen drag-edge diameter memory.
- **Detachable Floating Docks:** Pop out **Side Deck Volumes**, **Deck Volumes**, **Waveform Console**, **Sample Pads**, **DJ Crate & Playlist**, or the **Spectrum MilkDrop Visualizer** into independent floating windows for multi-monitor or modular studio setups.
- **Seamless Uninterrupted Playback Across All Tabs:** Mix live, browse crates, trigger one-shot pads, adjust EQ isolators, or run full-screen visuals without interrupting audio playback.
- **24-Mode Spectrum MilkDrop Visualizer (Compact & Full-Screen):** Features 24 reactive visual modes, color palettes, Hyper Warp, Beat Pulse shockwaves, Auto-Cycle (15s), and adjustable frame rates (**24 FPS Eco**, **40 FPS Standard**, **60 FPS Pro**).
- **Dual Pioneer-Style Decks (`Deck A` & `Deck B`):** Zero-latency instant playback, sub-pixel rotating platters, live BPM/pitch control, waveform scrubbers, cue points, backspin, beat loops/rolls, and 1-click live mix recording (`REC`) with spinning platter indicator.
- **15 Custom Deck Platter Skins:** Includes `Default Pioneer CDJ`, custom `Hercules DJ Console Mk4` (brushed silver notched bezel + rotating concave finger dimple), `Cobalt Club Edition`, `Technics SL-1200 Classic Vinyl`, `Neon Cyber Tron`, and more.
- **Native Hercules DJ Console Mk4 Live USB Integration:** Full 44-control plug-and-play USB MIDI & LED feedback support (crossfader, upfaders, 3-band EQ, smooth relative pitch encoders, jog scratch/nudge, transport, headphone cue, and loop pads).
- **12 Fader & Crossfader Caps + 21 Scale & Rail Line Presets:** Customize channel faders, side deck volumes, and the crossfader with `Hercules Mk4 Club Scale`, `Neon Glass Pill`, `Pioneer DJM-A9 Concave`, and 41-tick studio rulers.
- **12-Pad Polyphonic One-Shot Sampler:** Built-in synthesized club samples (Airhorn, Club Siren, Sub Drop, Vinyl Stop, Laser Zap, Riser Sweep, Drums) + custom `.wav` sample assignment.
- **Crate & Dual-Deck Playlist Manager:** Drag-and-drop local tracks or `yt-dlp` web streams onto Deck A or Deck B, auto-BPM & duration detection, Dual Playlist split view with independent Left/Right track removal, and Audacious integration.
- **3-Band Isolator, Color Filter Sub & Ultra-Lightweight Footprint:** Full master & channel EQ/preamp control running smoothly on hybrid Intel/NVIDIA laptops at ~0.4%–0.5% GPU load.

## Installation

### Arch Linux / Garuda Linux / Debian / Ubuntu / Fedora

```bash
git clone https://github.com
cd Audio-Control-V2
chmod +x install.sh
./install.sh
```

Or using **fish** shell:

```fish
fish install.fish
```

### Launch

Open **Audio Control V2** from your desktop application menu, or run:

```bash
python3 ~/.local/bin/audio-control-v2.py
```

## Uninstall

```bash
./uninstall.sh
```

## License

MIT License
