// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
use gtk::prelude::*;
use layer::{Edge, KeyboardMode, Layer, LayerShell};
use robin_quick::{bluetooth_powered, muted, wifi_enabled};
use robin_ui_kit::{
    Layout, Result, apply_icons, config, gtk, icon, layer, mode, output, run, set_mode, spawn, tr,
};
use std::{env, rc::Rc};

fn set_active(button: &gtk::Button, active: bool) {
    if active {
        button.add_css_class("active");
    } else {
        button.remove_css_class("active");
    }
}

fn tile(icon_name: &str, title: &str) -> gtk::Button {
    let button = gtk::Button::new();
    button.add_css_class("tile");
    let content = gtk::Box::new(gtk::Orientation::Vertical, 6);
    content.set_halign(gtk::Align::Center);
    content.set_valign(gtk::Align::Center);
    content.append(&icon(icon_name, 28));
    content.append(&gtk::Label::new(Some(&tr(title))));
    button.set_child(Some(&content));
    button
}

fn wifi() -> Option<bool> {
    wifi_enabled(&output("nmcli", &["radio", "wifi"])?)
}

fn bluetooth() -> Option<bool> {
    bluetooth_powered(&output("bluetoothctl", &["show"])?)
}

fn volume_muted() -> bool {
    output("wpctl", &["get-volume", "@DEFAULT_AUDIO_SINK@"]).is_some_and(|text| muted(&text))
}

fn main() -> Result<()> {
    let (name, edition, theme) = config()?;
    let window = theme.window("robin-quick")?;
    let _ = theme.publish(&name);
    apply_icons(&window, &name);
    let gap = i32::from(theme.spacing);
    let pill = edition.layout == Layout::Pill;
    window.set_layer(Layer::Overlay);
    window.set_keyboard_mode(KeyboardMode::OnDemand);
    window.set_anchor(Edge::Top, true);
    window.set_anchor(Edge::Right, true);
    LayerShell::set_margin(
        &window,
        Edge::Top,
        if pill {
            i32::from(theme.panel_height) + gap * 2
        } else {
            gap * 6
        },
    );
    LayerShell::set_margin(&window, Edge::Right, gap);

    let body = gtk::Box::new(gtk::Orientation::Vertical, gap);
    body.add_css_class("quick");
    let title = gtk::Label::new(Some(&tr("Quick settings")));
    title.add_css_class("title");
    title.set_halign(gtk::Align::Start);
    body.append(&title);

    let grid = gtk::Grid::new();
    let spacing = u32::from(theme.spacing);
    grid.set_column_spacing(spacing);
    grid.set_row_spacing(spacing);
    grid.set_column_homogeneous(true);

    let wifi_button = tile("network-wifi", "Wi-Fi");
    let bluetooth_button = tile("bluetooth", "Bluetooth");
    let sound_button = tile("volume-high", "Sound");
    let dark_button = tile("dark-mode", "Dark mode");

    let wifi_state = wifi_button.clone();
    let blue_state = bluetooth_button.clone();
    let sound_state = sound_button.clone();
    let dark_state = dark_button.clone();
    let refresh: Rc<dyn Fn()> = Rc::new(move || {
        set_active(&wifi_state, wifi() == Some(true));
        set_active(&blue_state, bluetooth() == Some(true));
        set_active(&sound_state, !volume_muted());
        set_active(&dark_state, mode() == "dark");
    });

    let apply = refresh.clone();
    wifi_button.connect_clicked(move |_| {
        let target = if wifi() == Some(true) { "off" } else { "on" };
        spawn("nmcli", &["radio", "wifi", target]);
        apply();
    });
    let apply = refresh.clone();
    bluetooth_button.connect_clicked(move |_| {
        let target = if bluetooth() == Some(true) {
            "off"
        } else {
            "on"
        };
        spawn("bluetoothctl", &["power", target]);
        apply();
    });
    let apply = refresh.clone();
    sound_button.connect_clicked(move |_| {
        spawn("wpctl", &["set-mute", "@DEFAULT_AUDIO_SINK@", "toggle"]);
        apply();
    });
    let apply = refresh.clone();
    dark_button.connect_clicked(move |_| {
        let next = if mode() == "dark" { "light" } else { "dark" };
        let _ = set_mode(next);
        apply();
    });
    grid.attach(&wifi_button, 0, 0, 1, 1);
    grid.attach(&bluetooth_button, 1, 0, 1, 1);
    grid.attach(&sound_button, 0, 1, 1, 1);
    grid.attach(&dark_button, 1, 1, 1, 1);
    body.append(&grid);

    let footer = gtk::Box::new(gtk::Orientation::Horizontal, gap);
    let lock = gtk::Button::new();
    lock.set_child(Some(&icon("lock", 20)));
    lock.set_tooltip_text(Some(&tr("Lock")));
    lock.connect_clicked(|_| {
        let target = env::current_exe()
            .ok()
            .and_then(|exe| exe.parent().map(|dir| dir.join("robin-lock")))
            .filter(|path| path.exists())
            .map(|path| path.to_string_lossy().into_owned())
            .unwrap_or_else(|| "robin-lock".into());
        spawn(&target, &[]);
    });
    let restart = gtk::Button::new();
    restart.set_child(Some(&icon("restart", 20)));
    restart.set_tooltip_text(Some(&tr("Restart")));
    restart.connect_clicked(|_| {
        spawn("loginctl", &["reboot"]);
    });
    let power = gtk::Button::new();
    power.set_child(Some(&icon("power", 20)));
    power.set_tooltip_text(Some(&tr("Power off")));
    power.connect_clicked(|_| {
        spawn("loginctl", &["poweroff"]);
    });
    footer.append(&lock);
    footer.append(&restart);
    footer.append(&power);
    body.append(&footer);

    refresh();
    window.set_child(Some(&body));
    run(&window);
    Ok(())
}
