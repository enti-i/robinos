// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
//! Dock configuration: pinned applications in `~/.config/robin/dock.toml`.

/// Applications pinned when no configuration file exists.
pub const DEFAULT_PINNED: &[&str] = &[
    "robin-files.desktop",
    "robin-settings.desktop",
    "foot.desktop",
    "firefox.desktop",
];

fn push_items(list: &str, out: &mut Vec<String>) {
    for raw in list.split(',') {
        let item = raw.trim().trim_matches('"').trim_matches('\'').trim();
        if !item.is_empty() {
            out.push(item.to_string());
        }
    }
}

/// Parses a minimal `pinned = [...]` TOML document, single or multi line.
pub fn parse(text: &str) -> Vec<String> {
    let mut pinned = Vec::new();
    let mut open = false;
    for raw in text.lines() {
        let line = raw.split('#').next().unwrap_or("").trim();
        if line.is_empty() {
            continue;
        }
        if open {
            if let Some(end) = line.find(']') {
                push_items(&line[..end], &mut pinned);
                open = false;
            } else {
                push_items(line, &mut pinned);
            }
            continue;
        }
        let Some((key, rest)) = line.split_once('=') else {
            continue;
        };
        if key.trim() != "pinned" {
            continue;
        }
        let rest = rest.trim();
        let Some(body) = rest.strip_prefix('[') else {
            continue;
        };
        match body.find(']') {
            Some(end) => push_items(&body[..end], &mut pinned),
            None => {
                push_items(body, &mut pinned);
                open = true;
            }
        }
    }
    pinned
}

/// Normalises a pinned entry to a desktop file name.
pub fn desktop_id(pin: &str) -> String {
    let pin = pin.trim();
    if pin.ends_with(".desktop") {
        pin.to_ascii_lowercase()
    } else {
        format!("{}.desktop", pin.to_ascii_lowercase())
    }
}

/// Orders available applications by the pinned list; duplicates are dropped.
pub fn order(pinned: &[String], available: &[(String, String)]) -> Vec<(String, String)> {
    let mut result: Vec<(String, String)> = Vec::new();
    for pin in pinned {
        let id = desktop_id(pin);
        if result.iter().any(|(existing, _)| existing == &id) {
            continue;
        }
        if let Some((_, name)) = available
            .iter()
            .find(|(candidate, _)| candidate.eq_ignore_ascii_case(&id))
        {
            result.push((id, name.clone()));
        }
    }
    result
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn single_and_multi_line_lists_parse() {
        let single = "# comment\npinned = [\"robin-files\", \"robin-settings.desktop\"]\n";
        assert_eq!(parse(single), ["robin-files", "robin-settings.desktop"]);
        let multi =
            "pinned = [\n  'robin-files.desktop', # files\n  \"foot.desktop\",\n]\nother = 1\n";
        assert_eq!(parse(multi), ["robin-files.desktop", "foot.desktop"]);
        assert!(parse("pinned = []\n").is_empty());
        assert!(parse("").is_empty());
        assert!(parse("unknown = [\"a\"]").is_empty());
    }

    #[test]
    fn ordering_follows_pins_and_skips_missing() {
        let available = vec![
            ("foot.desktop".to_string(), "Foot".to_string()),
            ("robin-files.desktop".to_string(), "Dateien".to_string()),
            ("firefox.desktop".to_string(), "Firefox".to_string()),
        ];
        let pinned = vec![
            "robin-files".to_string(),
            "missing".to_string(),
            "firefox.desktop".to_string(),
            "robin-files.desktop".to_string(),
        ];
        let ordered = order(&pinned, &available);
        assert_eq!(
            ordered,
            [
                ("robin-files.desktop".to_string(), "Dateien".to_string()),
                ("firefox.desktop".to_string(), "Firefox".to_string())
            ]
        );
        assert_eq!(desktop_id("Foot"), "foot.desktop");
    }
}
