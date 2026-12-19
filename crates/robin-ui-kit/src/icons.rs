// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
//! Icon names required from the ro.bin icon themes.

/// Returns the icon theme name for an edition.
pub fn theme_name(edition: &str) -> Option<String> {
    match edition {
        "min" | "win" | "gin" => Some(format!("robin-{edition}")),
        _ => None,
    }
}

/// All icon names the shell and apps expect in the active icon theme.
/// Every name exists as `<name>.svg` in the edition theme. Names from the
/// actions, status and places groups also have a `-symbolic` variant.
pub const REQUIRED_ICONS: &[&str] = &[
    // Applications
    "robin-ai", "robin-browser", "robin-camera", "robin-document", "robin-editor", "robin-files",
    "robin-installer", "robin-music", "robin-settings", "robin-snapshots", "robin-start", "robin-terminal",
    "robin-viewer",
    // Actions
    "add", "back", "chevron-right", "close", "collapse", "copy",
    "delete", "down", "download", "edit", "expand", "forward",
    "grid", "list", "lock", "logout", "maximize", "menu",
    "minimize", "move", "open", "overflow", "pause", "pin",
    "play", "power", "refresh", "remove", "restart", "restore",
    "save", "search", "skip-next", "skip-previous", "up", "upload",
    "volume-down", "volume-mute", "volume-up", "zoom-in", "zoom-out",
    // Status
    "airplane-mode", "battery-charging", "battery-full", "battery-good", "battery-low", "bluetooth",
    "brightness", "dark-mode", "light-mode", "microphone", "network-offline", "network-wifi",
    "network-wired", "notifications", "updates", "volume-high", "volume-low", "volume-muted",
    // Places
    "computer", "folder", "folder-documents", "folder-download", "folder-music", "folder-pictures",
    "folder-videos", "home", "network", "recent", "trash",
    // MIME types
    "archive", "audio", "executable", "generic", "image", "pdf",
    "text", "video",
];
