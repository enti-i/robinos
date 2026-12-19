// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
//! Notification queue behind `org.freedesktop.Notifications`.

/// Maximum number of visible notifications; the oldest is dropped first.
pub const LIMIT: usize = 50;

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Notification {
    pub id: u32,
    pub app: String,
    pub summary: String,
    pub body: String,
    pub timeout_ms: i32,
}

#[derive(Debug, Default)]
pub struct Store {
    next: u32,
    items: Vec<Notification>,
}

impl Store {
    pub fn new() -> Self {
        Self {
            next: 1,
            items: Vec::new(),
        }
    }

    /// Adds a notification and returns its id; a known `replaces` id updates in place.
    pub fn notify(
        &mut self,
        app: &str,
        replaces: u32,
        summary: &str,
        body: &str,
        timeout_ms: i32,
    ) -> u32 {
        if replaces != 0
            && let Some(existing) = self.items.iter_mut().find(|n| n.id == replaces)
        {
            existing.app = app.into();
            existing.summary = summary.into();
            existing.body = body.into();
            existing.timeout_ms = timeout_ms;
            return replaces;
        }
        let id = self.next;
        self.next += 1;
        self.items.push(Notification {
            id,
            app: app.into(),
            summary: summary.into(),
            body: body.into(),
            timeout_ms,
        });
        if self.items.len() > LIMIT {
            self.items.remove(0);
        }
        id
    }

    pub fn close(&mut self, id: u32) -> bool {
        if let Some(index) = self.items.iter().position(|n| n.id == id) {
            self.items.remove(index);
            true
        } else {
            false
        }
    }

    pub fn items(&self) -> &[Notification] {
        &self.items
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn ids_increase_and_replacement_updates_in_place() {
        let mut store = Store::new();
        let first = store.notify("app", 0, "Hallo", "Welt", 5000);
        let second = store.notify("app", 0, "Zwei", "", -1);
        assert_eq!((first, second), (1, 2));
        assert_eq!(store.notify("other", first, "Neu", "Text", 100), first);
        assert_eq!(store.items().len(), 2);
        assert_eq!(store.items()[0].summary, "Neu");
        assert_eq!(store.items()[0].app, "other");
        assert_eq!(store.notify("app", 99, "Drei", "", 0), 3);
    }

    #[test]
    fn closing_unknown_ids_is_safe_and_the_queue_is_bounded() {
        let mut store = Store::new();
        assert!(!store.close(42));
        for index in 0..(LIMIT + 5) {
            store.notify("app", 0, &format!("n{index}"), "", 1000);
        }
        assert_eq!(store.items().len(), LIMIT);
        assert_eq!(store.items()[0].summary, "n5");
        let id = store.items()[2].id;
        assert!(store.close(id));
        assert!(!store.close(id));
    }
}
