// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
//! On-screen display for volume and brightness levels.

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Kind {
    Volume,
    Brightness,
}

/// Maps a command line kind to the OSD kind.
pub fn kind(name: &str) -> Option<Kind> {
    match name {
        "volume" => Some(Kind::Volume),
        "brightness" => Some(Kind::Brightness),
        _ => None,
    }
}

/// Reads a level from "42", "42%", a raw 0..=1 factor or `wpctl get-volume` output.
pub fn parse_level(text: &str) -> Option<u8> {
    let text = text.trim();
    if let Some(rest) = text.strip_prefix("Volume:") {
        let number: String = rest
            .trim_start()
            .chars()
            .take_while(|c| c.is_ascii_digit() || *c == '.')
            .collect();
        let value: f64 = number.parse().ok()?;
        return Some(((value * 100.0).round() as i32).clamp(0, 100) as u8);
    }
    let digits: String = text.chars().take_while(|c| c.is_ascii_digit()).collect();
    let value: i32 = digits.parse().ok()?;
    Some(value.clamp(0, 100) as u8)
}

/// True when `wpctl get-volume` reports a muted sink.
pub fn is_muted(text: &str) -> bool {
    text.contains("[MUTED]")
}

/// Icon name from the ro.bin icon theme for an OSD state.
pub fn icon_name(kind: Kind, level: u8, muted: bool) -> &'static str {
    match kind {
        Kind::Brightness => "brightness",
        Kind::Volume if muted || level == 0 => "volume-muted",
        Kind::Volume if level < 34 => "volume-low",
        Kind::Volume if level < 67 => "volume-high",
        Kind::Volume => "volume-high",
    }
}

/// Localised label for the OSD title.
pub fn label(kind: Kind) -> &'static str {
    match kind {
        Kind::Volume => "Volume",
        Kind::Brightness => "Brightness",
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn levels_from_arguments_and_wpctl() {
        assert_eq!(parse_level("40"), Some(40));
        assert_eq!(parse_level("40%"), Some(40));
        assert_eq!(parse_level(" 150 "), Some(100));
        assert_eq!(parse_level("-4"), None);
        assert_eq!(parse_level("Volume: 0.40 [MUTED]"), Some(40));
        assert_eq!(parse_level("Volume: 1.00"), Some(100));
        assert_eq!(parse_level("loud"), None);
        assert!(is_muted("Volume: 0.40 [MUTED]"));
        assert!(!is_muted("Volume: 0.40"));
    }

    #[test]
    fn kinds_and_icons() {
        assert_eq!(kind("volume"), Some(Kind::Volume));
        assert_eq!(kind("brightness"), Some(Kind::Brightness));
        assert_eq!(kind("other"), None);
        assert_eq!(icon_name(Kind::Volume, 40, true), "volume-muted");
        assert_eq!(icon_name(Kind::Volume, 20, false), "volume-low");
        assert_eq!(icon_name(Kind::Volume, 60, false), "volume-high");
        assert_eq!(icon_name(Kind::Brightness, 10, false), "brightness");
        assert_eq!(label(Kind::Volume), "Volume");
    }
}
