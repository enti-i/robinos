// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
//! Settings sections and the snapshot list format of `robin-rollback list`.

/// Section keys and their English titles, in sidebar order.
pub const SECTIONS: &[(&str, &str)] = &[
    ("appearance", "Appearance"),
    ("display", "Display"),
    ("network", "Network"),
    ("sound", "Sound"),
    ("input", "Input"),
    ("snapshots", "Snapshots"),
    ("ai", "AI"),
    ("about", "About"),
];

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Snapshot {
    pub id: u32,
    pub date: String,
    pub kind: String,
    pub description: String,
}

/// Parses tab separated `ID<TAB>DATE<TAB>TYPE<TAB>DESCRIPTION` lines.
pub fn parse_snapshots(text: &str) -> Vec<Snapshot> {
    text.lines()
        .filter_map(|line| {
            let mut parts = line.split('\t');
            let id: u32 = parts.next()?.trim().parse().ok()?;
            let date = parts.next()?.trim().to_string();
            let kind = parts.next()?.trim().to_string();
            let description = parts.next().unwrap_or("").trim().to_string();
            if date.is_empty() || kind.is_empty() {
                return None;
            }
            Some(Snapshot {
                id,
                date,
                kind,
                description,
            })
        })
        .collect()
}

/// Validates a `#rrggbb` accent color.
pub fn valid_accent(value: &str) -> bool {
    let value = value.trim();
    value.len() == 7 && value.starts_with('#') && value[1..].bytes().all(|c| c.is_ascii_hexdigit())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn snapshots_parse_and_skip_broken_lines() {
        let text = "1\t2026-12-19 10:00:00\t single\tFresh install\n\
                    2\t2026-12-19 11:00:00\tpre\tpacman -Syu\n\
                    kaputt\tzeile\n\
                    3\t\tpost\tfehlt\n";
        let snapshots = parse_snapshots(text);
        assert_eq!(
            snapshots,
            [
                Snapshot {
                    id: 1,
                    date: "2026-12-19 10:00:00".into(),
                    kind: "single".into(),
                    description: "Fresh install".into(),
                },
                Snapshot {
                    id: 2,
                    date: "2026-12-19 11:00:00".into(),
                    kind: "pre".into(),
                    description: "pacman -Syu".into(),
                }
            ]
        );
        assert!(parse_snapshots("").is_empty());
    }

    #[test]
    fn accents_and_sections_are_checked() {
        assert!(valid_accent("#64e2c6"));
        assert!(valid_accent(" #ABCDEF "));
        assert!(!valid_accent("64e2c6"));
        assert!(!valid_accent("#64e2c"));
        assert!(!valid_accent("#64e2cg"));
        assert_eq!(SECTIONS.len(), 8);
        assert_eq!(SECTIONS[0].0, "appearance");
    }
}
