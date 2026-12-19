<!-- SPDX-FileCopyrightText: 2026 ro.bin contributors -->
<!-- SPDX-License-Identifier: GPL-3.0-or-later -->
# Design / Themes

`edition.toml` wählt das Layout. `theme.toml` liefert Farben und Geometrie.
Alle Längen sind logische Pixel, Zeiten Millisekunden. `curve` enthält die vier Kontrollwerte einer kubischen Bézierkurve.
Die Gruppen `light`, `dark` und `contrast` definieren Fläche, Text, Akzent und Akzenttext als RGB-Hexwerte.
`ROBIN_MODE` wählt eine Gruppe. `ROBIN_REDUCED_MOTION=1` deaktiviert Übergänge.
Der Compositor speichert Radius, Schatten und Blur-Parameter über `set-theme`. Die Shader folgen in M3.

The layout is selected in `edition.toml`. Geometry and color tokens live in `theme.toml`.
Lengths are logical pixels and durations are milliseconds. The four values of `curve` control a cubic Bézier transition.
Set `ROBIN_MODE` to `dark`, `light` or `contrast` for the corresponding surface, text, accent and on-accent RGB hex colors.
Set `ROBIN_REDUCED_MOTION=1` to disable transitions. The compositor stores corner, shadow and blur parameters via `set-theme`. Shader rendering is planned for M3.

[Schema](../editions/theme.schema.json) · [ro.min](../editions/min/theme.toml) · [ro.win](../editions/win/theme.toml) · [ro.gin](../editions/gin/theme.toml)

Die Icon-Presets je Edition stehen in `editions/<edition>/icon-style.toml` und werden gegen [icon-style.schema.json](../editions/icon-style.schema.json) geprüft.
Siehe [ICONS.md](ICONS.md) für Kachelform, Palette, symbolische Varianten und die Generatoren.
The per-edition icon presets live in `editions/<edition>/icon-style.toml` and are checked against [icon-style.schema.json](../editions/icon-style.schema.json).
See [ICONS.md](ICONS.md) for tile shape, palette, symbolic variants and the generators.
