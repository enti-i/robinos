// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
//! Pure helpers for the AI overlay: prompt cleanup and event text.

/// Trims a prompt and returns `None` when nothing remains.
pub fn prompt(text: &str) -> Option<String> {
    let trimmed = text.trim();
    (!trimmed.is_empty()).then(|| trimmed.to_string())
}

/// Builds the context string sent with a question.
pub fn context(edition: &str, window_title: Option<&str>) -> String {
    let mut parts = vec![format!("edition={edition}")];
    if let Some(title) = window_title.map(str::trim).filter(|t| !t.is_empty()) {
        parts.push(format!("window_title={title}"));
    }
    parts.join("; ")
}

/// Human readable status for a `Done` signal.
pub fn done_status(status: &str) -> &'static str {
    match status {
        "ok" => "Done",
        "cancelled" => "Cancelled",
        _ => "Error",
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn prompts_and_context_are_cleaned() {
        assert_eq!(prompt("  Hallo  ").as_deref(), Some("Hallo"));
        assert_eq!(prompt("   "), None);
        assert_eq!(prompt(""), None);
        assert_eq!(context("min", None), "edition=min");
        assert_eq!(
            context("gin", Some("Dateien")),
            "edition=gin; window_title=Dateien"
        );
        assert_eq!(context("win", Some("  ")), "edition=win");
        assert_eq!(done_status("ok"), "Done");
        assert_eq!(done_status("cancelled"), "Cancelled");
        assert_eq!(done_status("boom"), "Error");
    }
}
