// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
//! Parsers for the command output the quick settings panel reads.

/// Parses `nmcli radio wifi` ("enabled" or "disabled").
pub fn wifi_enabled(text: &str) -> Option<bool> {
    match text.trim() {
        "enabled" => Some(true),
        "disabled" => Some(false),
        _ => None,
    }
}

/// Parses `bluetoothctl show` for the `Powered:` line.
pub fn bluetooth_powered(text: &str) -> Option<bool> {
    text.lines().find_map(|line| {
        line.trim()
            .strip_prefix("Powered:")
            .map(|value| value.trim() == "yes")
    })
}

/// True when `wpctl get-volume` reports a muted sink.
pub fn muted(text: &str) -> bool {
    text.contains("[MUTED]")
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn radio_and_power_states_parse() {
        assert_eq!(wifi_enabled("enabled\n"), Some(true));
        assert_eq!(wifi_enabled("disabled"), Some(false));
        assert_eq!(wifi_enabled("unavailable"), None);
        let show =
            "Controller 00:11:22:33:44:55\n\tName: test\n\tPowered: yes\n\tDiscoverable: no\n";
        assert_eq!(bluetooth_powered(show), Some(true));
        assert_eq!(bluetooth_powered("\tPowered: no"), Some(false));
        assert_eq!(bluetooth_powered("Controller 00:11"), None);
        assert!(muted("Volume: 0.30 [MUTED]"));
        assert!(!muted("Volume: 0.30"));
    }
}
