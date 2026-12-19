// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
use gtk::prelude::*;
use layer::{Edge, KeyboardMode, Layer, LayerShell};
use robin_lock::authenticate;
use robin_ui_kit::{Result, apply_icons, config, gtk, icon, layer, run, spawn, tr};
use std::{
    env,
    io::{Read, Write},
    os::unix::net::UnixStream,
    path::PathBuf,
};

fn notify_compositor(command: &str) {
    let Ok(runtime) = env::var("XDG_RUNTIME_DIR") else {
        return;
    };
    let path = PathBuf::from(runtime).join("robin-comp.sock");
    if let Ok(mut stream) = UnixStream::connect(path) {
        let _ = writeln!(stream, "{{\"command\":\"{command}\"}}");
        let mut reply = String::new();
        let _ = stream.read_to_string(&mut reply);
    }
}

fn main() -> Result<()> {
    let (name, _, theme) = config()?;
    let window = theme.window("robin-lock")?;
    apply_icons(&window, &name);
    window.set_layer(Layer::Overlay);
    window.set_keyboard_mode(KeyboardMode::Exclusive);
    for edge in [Edge::Top, Edge::Bottom, Edge::Left, Edge::Right] {
        window.set_anchor(edge, true);
    }
    let user = env::var("USER").unwrap_or_else(|_| "user".into());
    let card = gtk::Box::new(gtk::Orientation::Vertical, 12);
    card.add_css_class("lock");
    card.set_halign(gtk::Align::Center);
    card.set_valign(gtk::Align::Center);
    let badge = icon("lock", 56);
    badge.set_halign(gtk::Align::Center);
    card.append(&badge);
    let title = gtk::Label::new(Some(&tr("Screen locked")));
    title.add_css_class("title");
    card.append(&title);
    let account = gtk::Label::new(Some(&user));
    account.add_css_class("muted");
    card.append(&account);
    let password = gtk::PasswordEntry::new();
    password.set_placeholder_text(Some(&tr("Password")));
    password.set_show_peek_icon(true);
    card.append(&password);
    let error = gtk::Label::new(None);
    error.add_css_class("muted");
    card.append(&error);
    let unlock = gtk::Button::with_label(&tr("Unlock"));
    unlock.add_css_class("brand");
    card.append(&unlock);
    let footer = gtk::Box::new(gtk::Orientation::Horizontal, 8);
    footer.set_halign(gtk::Align::Center);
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
    footer.append(&restart);
    footer.append(&power);
    card.append(&footer);

    let attempt = {
        let password = password.clone();
        let error = error.clone();
        let win = window.downgrade();
        let user = user.clone();
        move |_| {
            let secret = password.text().to_string();
            match authenticate(&user, &secret) {
                Ok(()) => {
                    notify_compositor("unlock");
                    if let Some(window) = win.upgrade() {
                        window.close();
                    }
                }
                Err(_) => {
                    error.set_label(&tr("Wrong password"));
                    password.set_text("");
                    password.grab_focus();
                }
            }
        }
    };
    let on_button = attempt.clone();
    unlock.connect_clicked(move |_| on_button(()));
    password.connect_activate(move |_| attempt(()));

    window.set_child(Some(&card));
    password.grab_focus();
    notify_compositor("lock");
    run(&window);
    Ok(())
}
