// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
use gtk::prelude::*;
use layer::{Edge, KeyboardMode, Layer, LayerShell};
use robin_osd::{Kind, icon_name, is_muted, kind, label, parse_level};
use robin_ui_kit::{Result, apply_icons, config, gtk, icon, layer, output, run, tr};
use std::env;

fn current(kind: Kind) -> (u8, bool) {
    match kind {
        Kind::Volume => match output("wpctl", &["get-volume", "@DEFAULT_AUDIO_SINK@"]) {
            Some(text) => (parse_level(&text).unwrap_or(0), is_muted(&text)),
            None => (0, false),
        },
        Kind::Brightness => match output("brightnessctl", &["info", "-m"]) {
            Some(text) => {
                let level = text.split(',').nth(2).and_then(parse_level).unwrap_or(50);
                (level, false)
            }
            None => (50, false),
        },
    }
}

fn main() -> Result<()> {
    let args: Vec<String> = env::args().skip(1).collect();
    let Some(kind) = args.first().and_then(|name| kind(name)) else {
        return Err("usage: robin-osd volume|brightness [level|muted]".into());
    };
    let (level, muted) = match args.get(1).map(String::as_str) {
        Some("muted") => (current(kind).0, true),
        Some(value) => match parse_level(value) {
            Some(level) => (level, false),
            None => return Err(format!("invalid level: {value}").into()),
        },
        None => current(kind),
    };
    let (name, _, theme) = config()?;
    let window = theme.window("robin-osd")?;
    let _ = theme.publish(&name);
    apply_icons(&window, &name);
    let gap = i32::from(theme.spacing);
    window.set_layer(Layer::Overlay);
    window.set_keyboard_mode(KeyboardMode::None);
    window.set_anchor(Edge::Bottom, true);
    window.set_anchor(Edge::Left, false);
    window.set_anchor(Edge::Right, false);
    LayerShell::set_margin(&window, Edge::Bottom, gap * 6);
    let card = gtk::Box::new(gtk::Orientation::Vertical, gap);
    card.add_css_class("osd");
    let heading = gtk::Box::new(gtk::Orientation::Horizontal, gap * 2);
    heading.append(&icon(icon_name(kind, level, muted), 28));
    let title = gtk::Label::new(Some(&tr(label(kind))));
    title.add_css_class("title");
    title.set_hexpand(true);
    title.set_halign(gtk::Align::Start);
    heading.append(&title);
    heading.append(&gtk::Label::new(Some(&format!("{level}%"))));
    card.append(&heading);
    let bar = gtk::ProgressBar::new();
    bar.set_fraction(if muted { 0.0 } else { f64::from(level) / 100.0 });
    bar.add_css_class("level");
    card.append(&bar);
    window.set_child(Some(&card));
    let win = window.downgrade();
    gtk::glib::timeout_add_seconds_local(2, move || {
        if let Some(window) = win.upgrade() {
            window.close();
        }
        gtk::glib::ControlFlow::Break
    });
    run(&window);
    Ok(())
}
