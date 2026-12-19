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
        if self.font != "Inter"
            || !(32..=96).contains(&self.panel_height)
            || self.curve.iter().any(|v| !(0.0..=1.0).contains(v))
        {
            return Err("invalid theme tokens".into());
        }
        let [a, b, c, d] = self.curve;
        let radius = self.radius;
        let duration = if reduced { 0 } else { self.duration_ms };
        Ok(format!(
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
        "#
        ))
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
    pub fn window(&self, namespace: &str) -> Result<gtk::Window> {
        gtk::init()?;
        if !layer::is_supported() {
            return Err("Wayland layer shell is required".into());
        }
        let window = gtk::Window::new();
        window.init_layer_shell();
        window.set_namespace(Some(namespace));
        let provider = gtk::CssProvider::new();
        let mode = env::var("ROBIN_MODE").unwrap_or_else(|_| "dark".into());
        let reduced = env::var_os("ROBIN_REDUCED_MOTION").is_some()
            || !window.settings().is_gtk_enable_animations();
        provider.load_from_data(&self.css(&mode, reduced)?);
        gtk::style_context_add_provider_for_display(
            &WidgetExt::display(&window),
            &provider,
            gtk::STYLE_PROVIDER_PRIORITY_APPLICATION,
        );
        Ok(window)
    }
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
