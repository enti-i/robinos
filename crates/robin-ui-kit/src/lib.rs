// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
use gtk::prelude::*;
pub use gtk4 as gtk;
pub use gtk4_layer_shell as layer;
use layer::LayerShell;
use serde::Deserialize;
use std::{env, fs, path::PathBuf};

pub mod icons;

pub type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;

#[derive(Clone, Copy, Debug, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "lowercase")]
pub enum Layout {
    Top,
    Bottom,
    Pill,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Edition {
    pub layout: Layout,
    pub components: Vec<String>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Palette {
    surface: String,
    text: String,
    accent: String,
    on_accent: String,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Theme {
    dark: Palette,
    light: Palette,
    contrast: Palette,
    pub font: String,
    pub mono: String,
    pub shape: String,
    pub radius: u8,
    pub spacing: u8,
    pub shadow: u8,
    pub blur_radius: u8,
    pub blur_passes: u8,
    pub panel_height: u8,
    pub dock_size: u8,
    pub dock_zoom: f64,
    pub duration_ms: u16,
    pub curve: [f64; 4],
}

pub fn config() -> Result<(String, Edition, Theme)> {
    let name = env::args()
        .nth(1)
        .or_else(|| fs::read_to_string("/etc/robin/edition").ok())
        .unwrap_or_else(|| "min".into());
    let name = name.trim();
    if !matches!(name, "min" | "win" | "gin") {
        return Err("edition must be min, win or gin".into());
    }
    let root = env::var_os("ROBIN_EDITIONS")
        .map(PathBuf::from)
        .unwrap_or_else(|| {
            let installed = PathBuf::from("/usr/share/robin/editions");
            if installed.exists() {
                installed
            } else {
                PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../editions")
            }
        })
        .join(name);
    Ok((
        name.into(),
        toml::from_str(&fs::read_to_string(root.join("edition.toml"))?)?,
        toml::from_str(&fs::read_to_string(root.join("theme.toml"))?)?,
    ))
}

impl Theme {
    pub fn css(&self, mode: &str, reduced: bool) -> Result<String> {
        let p = match mode {
            "dark" => &self.dark,
            "light" => &self.light,
            "contrast" => &self.contrast,
            _ => return Err("unknown color mode".into()),
        };
        for token in [&p.surface, &p.text, &p.accent, &p.on_accent] {
            if token.len() != 7
                || !token.starts_with('#')
                || !token[1..].bytes().all(|c| c.is_ascii_hexdigit())
            {
                return Err("invalid palette color".into());
            }
        }
        let Palette {
            surface,
            text,
            accent,
            on_accent,
        } = p;
        let accent = accent_override().unwrap_or_else(|| accent.clone());
        if self.font != "Inter"
            || !(32..=96).contains(&self.panel_height)
            || self.curve.iter().any(|v| !(0.0..=1.0).contains(v))
        {
            return Err("invalid theme tokens".into());
        }
        let [a, b, c, d] = self.curve;
        let radius = self.radius;
        let duration = if reduced { 0 } else { self.duration_ms };
        let mut css = format!(
            r#"
            window {{ background:transparent; color:{text}; font: 14px "Inter", sans-serif; }}
            .panel, .search {{ background:{surface}; border-radius:{radius}px; }}
            .bar {{ border-radius:0; }}
            .brand {{ font-weight:800; letter-spacing:1px; }}
            button {{ background:transparent; color:{text}; border:0; box-shadow:none; padding:0 12px; min-height:24px;
                border-radius:{radius}px; transition:background-color {duration}ms cubic-bezier({a},{b},{c},{d}); }}
            button:hover {{background:alpha({accent},0.18);}}
            button:focus-visible {{outline:2px solid {accent}; outline-offset:-3px;}}
            button.brand {{background:{accent};color:{on_accent};}}
            .clock {{ font-weight:700; font-feature-settings:"tnum"; }}
            .search {{padding:18px;}}
            .search list, .search row, .search viewport {{background:{surface};color:{text};}}
            .search entry, .search searchentry {{background:alpha({text},0.09);color:{text};border-radius:{radius}px;}}
            .search text, .search placeholder, .search image {{color:{text};}}
            .search button {{min-height:48px;}}
            .card, .osd, .lock, .greeter, .overlay, .quick, .dock, .notify, .files, .settings {{ background:{surface}; color:{text}; border-radius:{radius}px; }}
            .card {{ padding:14px; }}
            .title {{ font-size:20px; font-weight:700; }}
            .muted {{ color:alpha({text},0.65); }}
            .tile {{ min-width:128px; min-height:88px; padding:12px; }}
            button.active {{ background:alpha({accent},0.32); }}
            .dock {{ padding:6px; border-radius:{radius}px; }}
            .dock button {{ min-width:52px; min-height:52px; padding:4px; }}
            .dock button.zoom {{ min-width:66px; min-height:66px; }}
            .dot {{ background:{accent}; min-width:6px; min-height:6px; border-radius:3px; }}
            entry, textview {{ background:alpha({text},0.09); color:{text}; border:0; border-radius:{radius}px; padding:8px 12px; }}
            .pill entry {{ padding:12px 18px; }}
            .danger {{ background:alpha(#e5484d,0.3); }}
            .osd {{ padding:14px 22px; min-width:300px; }}
            .lock, .greeter {{ padding:28px; min-width:340px; }}
            .sidebar row {{ border-radius:{radius}px; padding:6px 10px; }}
            .overlay {{ padding:18px; }}
            .overlay textview {{ background:transparent; }}
        "#
        );
        if let Ok(extra) = fs::read_to_string(config_dir().join("colors.css")) {
            css.push('\n');
            css.push_str(&extra);
        }
        Ok(css)
    }
    pub fn publish(&self, edition: &str) -> Result<()> {
        use serde_json::{Value, json};
        use std::{io::Write, os::unix::net::UnixStream, time::Duration};
        let path = PathBuf::from(env::var("XDG_RUNTIME_DIR")?).join("robin-comp.sock");
        let mut connection = UnixStream::connect(path)?;
        connection.set_read_timeout(Some(Duration::from_secs(2)))?;
        let effects = robin_ipc::Effects {
            squircle: self.shape == "squircle",
            radius: self.radius,
            shadow: self.shadow,
            blur_radius: self.blur_radius,
            blur_passes: self.blur_passes,
        };
        writeln!(
            connection,
            "{}",
            json!({"command":"set-theme","edition":edition,"effects":effects})
        )?;
        let response: Value = serde_json::from_reader(connection)?;
        if response["ok"] != true {
            return Err("theme rejected".into());
        }
        Ok(())
    }
    fn styled(&self, window: &gtk::Window) -> Result<()> {
        let provider = gtk::CssProvider::new();
        let reduced = env::var_os("ROBIN_REDUCED_MOTION").is_some()
            || !window.settings().is_gtk_enable_animations();
        provider.load_from_data(&self.css(&mode(), reduced)?);
        gtk::style_context_add_provider_for_display(
            &WidgetExt::display(window),
            &provider,
            gtk::STYLE_PROVIDER_PRIORITY_APPLICATION,
        );
        Ok(())
    }
    pub fn window(&self, namespace: &str) -> Result<gtk::Window> {
        gtk::init()?;
        if !layer::is_supported() {
            return Err("Wayland layer shell is required".into());
        }
        let window = gtk::Window::new();
        window.init_layer_shell();
        window.set_namespace(Some(namespace));
        self.styled(&window)?;
        Ok(window)
    }
    /// Regular application window managed by the compositor as a toplevel.
    pub fn app_window(&self, title: &str) -> Result<gtk::Window> {
        gtk::init()?;
        let window = gtk::Window::new();
        window.set_title(Some(title));
        window.set_default_size(940, 640);
        self.styled(&window)?;
        Ok(window)
    }
}

/// Base directory for ro.bin configuration (`~/.config/robin`).
pub fn config_dir() -> PathBuf {
    let base = env::var_os("XDG_CONFIG_HOME")
        .map(PathBuf::from)
        .or_else(|| env::var_os("HOME").map(|h| PathBuf::from(h).join(".config")))
        .unwrap_or_else(|| PathBuf::from("/tmp"));
    base.join("robin")
}

/// Per-application state directory (`~/.local/state/<app>`).
pub fn state_dir(app: &str) -> PathBuf {
    let base = env::var_os("XDG_STATE_HOME")
        .map(PathBuf::from)
        .or_else(|| env::var_os("HOME").map(|h| PathBuf::from(h).join(".local/state")))
        .unwrap_or_else(|| PathBuf::from("/tmp"));
    base.join(app)
}

/// Runs a helper command and returns its trimmed standard output on success.
pub fn output(program: &str, args: &[&str]) -> Option<String> {
    let out = std::process::Command::new(program)
        .args(args)
        .output()
        .ok()?;
    out.status
        .success()
        .then(|| String::from_utf8_lossy(&out.stdout).trim().to_string())
}

/// Starts a helper command in the background without waiting for it.
pub fn spawn(program: &str, args: &[&str]) -> bool {
    std::process::Command::new(program)
        .args(args)
        .stdout(std::process::Stdio::null())
        .stderr(std::process::Stdio::null())
        .spawn()
        .is_ok()
}

/// Creates an icon image sized for shell controls from the active icon theme.
pub fn icon(name: &str, size: i32) -> gtk::Image {
    let image = gtk::Image::from_icon_name(name);
    image.set_pixel_size(size);
    image
}

/// Selects the edition icon theme for a window when it exists.
pub fn apply_icons(window: &gtk::Window, edition: &str) {
    if let Some(theme) = icons::theme_name(edition) {
        window.settings().set_gtk_icon_theme_name(Some(&theme));
    }
}

fn setting_value(text: &str, key: &str) -> Option<String> {
    for line in text.lines() {
        let line = line.split('#').next().unwrap_or("").trim();
        let Some((name, value)) = line.split_once('=') else {
            continue;
        };
        if name.trim() == key {
            return Some(value.trim().trim_matches('"').to_string());
        }
    }
    None
}

/// Replaces or appends a string key in a flat TOML settings document.
pub fn set_setting(text: &str, key: &str, value: &str) -> String {
    let line = format!("{key} = \"{value}\"");
    let mut lines: Vec<String> = text.lines().map(str::to_string).collect();
    let mut found = false;
    for existing in &mut lines {
        let stripped = existing.split('#').next().unwrap_or("").trim();
        if let Some((name, _)) = stripped.split_once('=')
            && name.trim() == key
        {
            *existing = line.clone();
            found = true;
        }
    }
    if !found {
        lines.push(line);
    }
    let mut joined = lines.join("\n");
    joined.push('\n');
    joined
}

/// Current color mode: `ROBIN_MODE`, then `settings.toml`, then dark.
pub fn mode() -> String {
    if let Ok(mode) = env::var("ROBIN_MODE") {
        return mode;
    }
    fs::read_to_string(config_dir().join("settings.toml"))
        .ok()
        .and_then(|text| setting_value(&text, "mode"))
        .filter(|m| matches!(m.as_str(), "dark" | "light" | "auto"))
        .unwrap_or_else(|| "dark".into())
}

/// Accent override from `settings.toml`, if it is a valid `#rrggbb` color.
pub fn accent_override() -> Option<String> {
    let value = fs::read_to_string(config_dir().join("settings.toml"))
        .ok()
        .and_then(|text| setting_value(&text, "accent"))?;
    let valid = value.len() == 7
        && value.starts_with('#')
        && value[1..].bytes().all(|c| c.is_ascii_hexdigit());
    valid.then_some(value)
}

/// Writes the color mode into `~/.config/robin/settings.toml`.
pub fn set_mode(value: &str) -> std::io::Result<()> {
    if !matches!(value, "dark" | "light" | "auto") {
        return Err(std::io::Error::other("unknown color mode"));
    }
    let dir = config_dir();
    fs::create_dir_all(&dir)?;
    let path = dir.join("settings.toml");
    let text = fs::read_to_string(&path).unwrap_or_default();
    fs::write(path, set_setting(&text, "mode", value))
}

pub fn run(window: &gtk::Window) {
    let main = gtk::glib::MainLoop::new(None, false);
    let handle = main.clone();
    window.connect_hide(move |_| handle.quit());
    let close = main.clone();
    window.connect_close_request(move |_| {
        close.quit();
        gtk::glib::Propagation::Proceed
    });
    window.present();
    main.run();
}

pub fn tr(text: &str) -> gtk::glib::GString {
    gtk::glib::dgettext(Some("robin"), text)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn setting_round_trip_keeps_other_keys() {
        let text = set_setting("accent = \"teal\"\nmode = \"dark\"\n", "mode", "light");
        assert_eq!(setting_value(&text, "mode").as_deref(), Some("light"));
        assert_eq!(setting_value(&text, "accent").as_deref(), Some("teal"));
        let added = set_setting("", "mode", "auto");
        assert_eq!(setting_value(&added, "mode").as_deref(), Some("auto"));
        assert_eq!(setting_value("# mode = \"dark\"\n", "mode"), None);
    }
}
