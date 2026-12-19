// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
use gtk::{gio, glib, prelude::*};
use layer::{Edge, Layer, LayerShell};
use robin_ui_kit::{Layout, Result, config, gtk, layer, run, tr};
use std::{env, fs, process::Command};

fn battery() -> Option<String> {
    for item in fs::read_dir("/sys/class/power_supply").ok()?.flatten() {
        if fs::read_to_string(item.path().join("type")).is_ok_and(|s| s.trim() == "Battery") {
            let capacity = fs::read_to_string(item.path().join("capacity")).ok()?;
            return Some(format!("{}%", capacity.trim()));
        }
    }
    None
}

fn main() -> Result<()> {
    let (name, edition, theme) = config()?;
    let window = theme.window("robin-panel")?;
    theme.publish(&name)?;
    let height = i32::from(theme.panel_height);
    let gap = i32::from(theme.spacing);
    let pill = edition.layout == Layout::Pill;
    let bottom = edition.layout == Layout::Bottom;
    window.set_layer(Layer::Top);
    window.set_anchor(if bottom { Edge::Bottom } else { Edge::Top }, true);
    window.set_anchor(Edge::Right, true);
    window.set_anchor(Edge::Left, !pill);
    if pill {
        LayerShell::set_margin(&window, Edge::Top, gap);
        LayerShell::set_margin(&window, Edge::Right, gap);
    } else {
        window.set_exclusive_zone(height);
    }
    let row = gtk::Box::new(gtk::Orientation::Horizontal, gap);
    row.set_height_request(height);
    row.add_css_class("panel");
    if !pill {
        row.add_css_class("bar");
    }
    let start = gtk::Button::with_label(&tr(if bottom { "Start" } else { "ro.bin" }));
    start.add_css_class("brand");
    start.set_margin_start(5);
    start.set_margin_top(4);
    start.set_margin_bottom(4);
    start.set_tooltip_text(Some(&tr("Applications")));
    let executable = env::current_exe()?.with_file_name("robin-launcher");
    start.connect_clicked(
        move |_| match Command::new(&executable).arg(&name).spawn() {
            Ok(mut child) => {
                std::thread::spawn(move || {
                    let _ = child.wait();
                });
            }
            Err(error) => eprintln!("robin-launcher: {error}"),
        },
    );
    row.append(&start);
    if !pill {
        let spacer = gtk::Box::new(gtk::Orientation::Horizontal, 0);
        spacer.set_hexpand(true);
        row.append(&spacer);
    }
    let network = gio::NetworkMonitor::default();
    let status = gtk::Label::new(None);
    let clock = gtk::Label::new(None);
    clock.add_css_class("clock");
    clock.set_margin_end(18);
    row.append(&status);
    row.append(&clock);
    let update = move || {
        let mut text = tr(if network.is_network_available() {
            "Online"
        } else {
            "Offline"
        })
        .to_string();
        if let Some(level) = battery() {
            text.push_str(&format!("   {level}"));
        }
        status.set_label(&text);
        if let Ok(now) = glib::DateTime::now_local()
            .and_then(|d| d.format(if bottom { "%H:%M   %d.%m." } else { "%H:%M" }))
        {
            clock.set_label(&now);
        }
        glib::ControlFlow::Continue
    };
    let _ = update();
    glib::timeout_add_seconds_local(5, update);
    window.set_child(Some(&row));
    run(&window);
    Ok(())
}
