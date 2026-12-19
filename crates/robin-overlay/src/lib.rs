// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
//! Pure helpers for the AI overlay: prompt cleanup, event text and request matching.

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

/// Extracts a non-empty request id from the raw string of an `Ask` reply.
///
/// The D-Bus method returns the signature `(s)`; an empty reply is invalid and
/// must never be stored as the running request.
pub fn request_id(reply: &str) -> Option<String> {
    let trimmed = reply.trim();
    (!trimmed.is_empty()).then(|| trimmed.to_string())
}

/// Tracks the running AI request so `Token` and `Done` match the right request.
#[derive(Debug, Default, PartialEq, Eq)]
pub struct Pending {
    id: Option<String>,
}

impl Pending {
    /// Starts a request from the raw `Ask` reply. Returns false for empty ids.
    pub fn start(&mut self, reply: &str) -> bool {
        self.id = request_id(reply);
        self.id.is_some()
    }

    /// Forgets the running request without a matching `Done` signal.
    pub fn clear(&mut self) {
        self.id = None;
    }

    /// Request id of the running request, if any.
    pub fn id(&self) -> Option<&str> {
        self.id.as_deref()
    }

    /// True while a request is waiting for `Token` and `Done` signals.
    pub fn is_active(&self) -> bool {
        self.id.is_some()
    }

    /// True when the signal id belongs to the running request.
    pub fn matches(&self, id: &str) -> bool {
        !id.trim().is_empty() && self.id.as_deref() == Some(id)
    }

    /// Accepts a `Token` signal and returns its text for a matching request.
    pub fn token(&mut self, id: &str, token: &str) -> Option<String> {
        self.matches(id).then(|| token.to_string())
    }

    /// Accepts a `Done` signal for a matching request and returns the status text.
    pub fn done(&mut self, id: &str, status: &str) -> Option<&'static str> {
        if !self.matches(id) {
            return None;
        }
        self.id = None;
        Some(done_status(status))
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

    #[test]
    fn request_ids_are_trimmed_and_empty_replies_rejected() {
        assert_eq!(request_id("  req-1 \n").as_deref(), Some("req-1"));
        assert_eq!(request_id(""), None);
        assert_eq!(request_id("   "), None);

        let mut pending = Pending::default();
        assert!(!pending.start(""));
        assert!(!pending.is_active());
        assert_eq!(pending.id(), None);
        assert!(!pending.start("   "));
        assert!(!pending.is_active());
        assert!(pending.start(" req-1 "));
        assert_eq!(pending.id(), Some("req-1"));
    }

    #[test]
    fn token_and_done_match_only_the_running_request() {
        let mut pending = Pending::default();
        assert!(!pending.start(""));
        assert_eq!(pending.token("", "leer"), None);
        assert_eq!(pending.done("", "ok"), None);

        assert!(pending.start("req-1"));
        assert!(!pending.matches("req-2"));
        assert_eq!(pending.token("req-2", "fremd"), None);
        assert_eq!(pending.done("req-2", "ok"), None);
        assert!(pending.is_active());
        assert_eq!(pending.token("", "leer"), None);

        assert_eq!(pending.token("req-1", "Hal").as_deref(), Some("Hal"));
        assert_eq!(pending.token("req-1", "lo").as_deref(), Some("lo"));
        assert_eq!(pending.done("req-1", "ok"), Some("Done"));
        assert!(!pending.is_active());
        assert_eq!(pending.done("req-1", "ok"), None);
        assert_eq!(pending.token("req-1", "spaet"), None);
    }

    #[test]
    fn a_second_request_replaces_the_first_and_clear_stops_matching() {
        let mut pending = Pending::default();
        assert!(pending.start("req-1"));
        assert!(pending.start("req-2"));
        assert_eq!(pending.id(), Some("req-2"));
        assert_eq!(pending.token("req-1", "alt"), None);
        assert_eq!(pending.done("req-1", "ok"), None);
        assert!(pending.is_active());
        assert_eq!(pending.token("req-2", "neu").as_deref(), Some("neu"));

        pending.clear();
        assert!(!pending.is_active());
        assert_eq!(pending.done("req-2", "ok"), None);
        assert_eq!(pending.token("req-2", "weg"), None);

        assert!(!pending.start(""));
        assert!(!pending.is_active());
    }
}
