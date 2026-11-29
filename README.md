# HTML, JavaScript, and Python Mini Projects

A small collection of independent beginner-friendly projects: a browser calculator, a browser-based location tracker, and a desktop music player built with Python. Each project runs on its own; there is no shared application or build system.

## Projects

### `calculator.html`
A basic calculator with number, arithmetic, clear, and equals buttons. Its JavaScript is embedded in the HTML file and evaluates the expression shown in the display.

**Run:** Open `calculator.html` in a modern web browser. Enter an expression using the on-screen buttons, press `=`, or press `C` to clear it.

### `location_tracking.html`
A browser geolocation demo that displays the current latitude, longitude, and accuracy, then uses OpenStreetMap's Nominatim reverse-geocoding service to show an approximate locality. Use the start and stop buttons to control tracking.

**Run:** Serve the repository over `https://` or from `localhost` (browsers generally restrict geolocation on other insecure origins), then open `location_tracking.html` and grant location permission. An internet connection is needed for locality lookup. Location is sensitive data: only enable tracking when you are comfortable sharing it with your browser and making reverse-geocoding requests to Nominatim.

### `music_app_file.py`
A Tkinter desktop music player. Select an MP3 or WAV file, then play, pause/unpause, or stop playback. Audio playback is handled by Pygame.

**Requirements:** Python 3, Tkinter, and Pygame. Tkinter is included with many Python installations; on some Linux distributions it must be installed separately.

**Run:**

```bash
python -m pip install pygame
python music_app_file.py
```

On systems where `python` points to Python 2 or is unavailable, use `python3` instead.

## Repository layout

```text
.
├── calculator.html        # Browser calculator (HTML, CSS, embedded JavaScript)
├── location_tracking.html # Geolocation and reverse-geocoding demo
├── music_app_file.py      # Tkinter/Pygame desktop music player
└── README.md              # Project guide
```

## Notes

- The HTML projects have no package-install or build step.
- `location_tracking.html` relies on browser location permission and the external Nominatim service; availability and usage are subject to that service's policies.
- The calculator uses JavaScript `eval()` on its display expression. This is a learning demo, not a pattern to reuse for untrusted input in production software.
