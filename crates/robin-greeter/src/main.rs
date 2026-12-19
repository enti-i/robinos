// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
use gtk::prelude::*;
use layer::{Edge, KeyboardMode, Layer, LayerShell};
use robin_greeter::{create_session, start_session};
use robin_ui_kit::{Result, apply_icons, config, gtk, icon, layer, run, spawn, tr};
use std::{env, fs, path::PathBuf};

fn session_command(edition: &str) -> Vec<String> {
    let installed = PathBuf::from("/usr/bin/robin-session");
    if installed.exists() {
        return vec![
            installed.to_string_lossy().into_owned(),
            edition.to_string(),
        ];
    }
    let local = env::current_exe()
        .ok()
        .and_then(|exe| exe.parent().map(|dir| dir.join("robin-session")))
        .filter(|path| path.exists())
        .map(|path| path.to_string_lossy().into_owned())
        .unwrap_or_else(|| "robin-session".into());
    vec![local, edition.to_string()]
}

fn main() -> Result<()> {
    let socket = env::var_os("GREETD_SOCK").ok_or("GREETD_SOCK is not set")?;
    let socket = PathBuf::from(socket);
    let edition = env::args()
        .nth(1)
        .or_else(|| fs::read_to_string("/etc/robin/edition").ok())
        .unwrap_or_else(|| "min".into())
        .trim()
        .to_string();
    let edition = match edition.as_str() {
        "min" | "win" | "gin" => edition,
        _ => "min".into(),
    };
    let (name, _, theme) = config()?;
    let _ = theme.publish(&name);
    let window = theme.window("robin-greeter")?;
    apply_icons(&window, &edition);
    window.set_layer(Layer::Overlay);
    window.set_keyboard_mode(KeyboardMode::Exclusive);
    for edge in [Edge::Top, Edge::Bottom, Edge::Left, Edge::Right] {
        window.set_anchor(edge, true);
    }
    let card = gtk::Box::new(gtk::Orientation::Vertical, 12);
    card.add_css_class("greeter");
    card.set_halign(gtk::Align::Center);
    card.set_valign(gtk::Align::Center);
    let title = gtk::Label::new(Some("ro.bin"));
    title.add_css_class("title");
    card.append(&title);
    let variant = gtk::Label::new(Some(&format!("ro.{edition}")));
    variant.add_css_class("muted");
    card.append(&variant);
    let user = gtk::Entry::new();
    user.set_placeholder_text(Some(&tr("User name")));
    card.append(&user);
    let password = gtk::PasswordEntry::new();
    password.set_placeholder_text(Some(&tr("Password")));
    password.set_show_peek_icon(true);
    card.append(&password);
    let status = gtk::Label::new(None);
    status.add_css_class("muted");
    card.append(&status);
    let submit = gtk::Button::with_label(&tr("Sign in"));
    submit.add_css_class("brand");
    card.append(&submit);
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
        let user = user.clone();
        let password = password.clone();
        let status = status.clone();
        let submit = submit.clone();
        let socket = socket.clone();
        let edition = edition.clone();
        let win = window.downgrade();
        move |_| {
            let account = user.text().to_string();
            if account.trim().is_empty() {
                status.set_label(&tr("Enter a user name"));
                return;
            }
            submit.set_sensitive(false);
            status.set_label(&tr("Signing in"));
            let secret = password.text().to_string();
            let command = session_command(&edition);
            let result =
                create_session(&socket, account.trim(), &secret, &command).and_then(|()| {
                    let desktop = format!("XDG_SESSION_DESKTOP=robin-{edition}");
                    let environment = vec![
                        "XDG_SESSION_TYPE=wayland".to_string(),
                        "XDG_CURRENT_DESKTOP=robin".to_string(),
                        desktop,
                    ];
                    start_session(&socket, &command, &environment)
                });
            match result {
                Ok(()) => {
                    status.set_label(&tr("Starting session"));
                    if let Some(window) = win.upgrade() {
                        window.close();
                    }
                }
                Err(error) => {
                    eprintln!("robin-greeter: {error}");
                    status.set_label(&tr("Sign in failed"));
                    password.set_text("");
                    submit.set_sensitive(true);
                    password.grab_focus();
                }
            }
        }
    };
    let on_button = attempt.clone();
    submit.connect_clicked(move |_| on_button(()));
    let on_enter = attempt.clone();
    password.connect_activate(move |_| on_enter(()));

    window.set_child(Some(&card));
    user.grab_focus();
    run(&window);
    Ok(())
}
