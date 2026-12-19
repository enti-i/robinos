// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
use gtk::prelude::*;
use robin_quick::{bluetooth_powered, muted, wifi_enabled};
use robin_settings::{SECTIONS, parse_snapshots, valid_accent};
use robin_ui_kit::{
    Result, apply_icons, config, config_dir, gtk, icon, mode, output, run, set_mode, set_setting,
    spawn, tr,
};
use std::{cell::RefCell, env, fs, process::Command, rc::Rc};

fn page() -> gtk::Box {
    let page = gtk::Box::new(gtk::Orientation::Vertical, 12);
    page.set_margin_top(24);
    page.set_margin_bottom(24);
    page.set_margin_start(28);
    page.set_margin_end(28);
    page
}

fn heading(text: &str) -> gtk::Label {
    let label = gtk::Label::new(Some(&tr(text)));
    label.add_css_class("title");
    label.set_halign(gtk::Align::Start);
    label
}

fn note(text: &str) -> gtk::Label {
    let label = gtk::Label::new(Some(&tr(text)));
    label.add_css_class("muted");
    label.set_halign(gtk::Align::Start);
    label.set_wrap(true);
    label
}

fn appearance() -> gtk::Widget {
    let page = page();
    page.append(&heading("Appearance"));
    let buttons = gtk::Box::new(gtk::Orientation::Horizontal, 8);
    let choices = [("Light", "light"), ("Dark", "dark"), ("Auto", "auto")];
    let refs = Rc::new(RefCell::new(Vec::<(String, gtk::Button)>::new()));
    for (title, value) in choices {
        let button = gtk::Button::with_label(&tr(title));
        let refs_c = refs.clone();
        button.connect_clicked(move |_| {
            let _ = set_mode(value);
            for (name, widget) in refs_c.borrow().iter() {
                if name == value {
                    widget.add_css_class("active");
                } else {
                    widget.remove_css_class("active");
                }
            }
        });
        refs.borrow_mut().push((value.to_string(), button.clone()));
        buttons.append(&button);
    }
    for (name, widget) in refs.borrow().iter() {
        if name == &mode() {
            widget.add_css_class("active");
        }
    }
    page.append(&buttons);
    let accent = gtk::Entry::new();
    accent.set_placeholder_text(Some("#64e2c6"));
    accent.set_width_chars(12);
    let save = gtk::Button::with_label(&tr("Apply accent"));
    let status = note("Accent changes apply to newly opened apps.");
    let accent_c = accent.clone();
    let status_c = status.clone();
    save.connect_clicked(move |_| {
        let value = accent_c.text().to_string();
        if !valid_accent(&value) {
            status_c.set_label(&tr("Enter a color like #64e2c6"));
            return;
        }
        let path = config_dir().join("settings.toml");
        let text = fs::read_to_string(&path).unwrap_or_default();
        let _ = fs::create_dir_all(config_dir());
        match fs::write(&path, set_setting(&text, "accent", value.trim())) {
            Ok(()) => status_c.set_label(&tr("Accent saved")),
            Err(error) => status_c.set_label(&error.to_string()),
        }
    });
    let accent_row = gtk::Box::new(gtk::Orientation::Horizontal, 8);
    accent_row.append(&accent);
    accent_row.append(&save);
    page.append(&accent_row);
    page.append(&status);
    page.upcast()
}

fn display() -> gtk::Widget {
    let page = page();
    page.append(&heading("Display"));
    page.append(&note("Scale 1.0 on one output."));
    page.append(&note(
        "Multi-monitor and night light are not available yet.",
    ));
    page.upcast()
}

fn network() -> gtk::Widget {
    let page = page();
    page.append(&heading("Network"));
    let status = note("");
    let wifi = gtk::Button::with_label(&tr("Toggle Wi-Fi"));
    let bluetooth = gtk::Button::with_label(&tr("Toggle Bluetooth"));
    let refresh: Rc<dyn Fn()> = {
        let status = status.clone();
        Rc::new(move || {
            let wifi_text = match output("nmcli", &["radio", "wifi"])
                .as_deref()
                .and_then(wifi_enabled)
            {
                Some(true) => tr("Wi-Fi on"),
                Some(false) => tr("Wi-Fi off"),
                None => tr("Wi-Fi unknown"),
            };
            let blue_text = match output("bluetoothctl", &["show"])
                .as_deref()
                .and_then(bluetooth_powered)
            {
                Some(true) => tr("Bluetooth on"),
                Some(false) => tr("Bluetooth off"),
                None => tr("Bluetooth unknown"),
            };
            status.set_label(&format!("{wifi_text} · {blue_text}"));
        })
    };
    let apply = refresh.clone();
    wifi.connect_clicked(move |_| {
        let target = if output("nmcli", &["radio", "wifi"])
            .as_deref()
            .and_then(wifi_enabled)
            == Some(true)
        {
            "off"
        } else {
            "on"
        };
        spawn("nmcli", &["radio", "wifi", target]);
        apply();
    });
    let apply = refresh.clone();
    bluetooth.connect_clicked(move |_| {
        let target = if output("bluetoothctl", &["show"])
            .as_deref()
            .and_then(bluetooth_powered)
            == Some(true)
        {
            "off"
        } else {
            "on"
        };
        spawn("bluetoothctl", &["power", target]);
        apply();
    });
    for button in [&wifi, &bluetooth] {
        page.append(button);
    }
    page.append(&status);
    refresh();
    page.upcast()
}

fn sound() -> gtk::Widget {
    let page = page();
    page.append(&heading("Sound"));
    let status = note("");
    let row = gtk::Box::new(gtk::Orientation::Horizontal, 8);
    let down = gtk::Button::with_label("−");
    let up = gtk::Button::with_label("+");
    let mute = gtk::Button::with_label(&tr("Mute"));
    let refresh: Rc<dyn Fn()> = {
        let status = status.clone();
        Rc::new(
            move || match output("wpctl", &["get-volume", "@DEFAULT_AUDIO_SINK@"]) {
                Some(text) => {
                    let level = robin_osd::parse_level(&text).unwrap_or(0);
                    status.set_label(&if muted(&text) {
                        format!("{level}% · {}", tr("Muted"))
                    } else {
                        format!("{level}%")
                    });
                }
                None => status.set_label(&tr("Audio unavailable")),
            },
        )
    };
    let apply = refresh.clone();
    down.connect_clicked(move |_| {
        spawn("wpctl", &["set-volume", "@DEFAULT_AUDIO_SINK@", "5%-"]);
        apply();
    });
    let apply = refresh.clone();
    up.connect_clicked(move |_| {
        spawn("wpctl", &["set-volume", "@DEFAULT_AUDIO_SINK@", "5%+"]);
        apply();
    });
    let apply = refresh.clone();
    mute.connect_clicked(move |_| {
        spawn("wpctl", &["set-mute", "@DEFAULT_AUDIO_SINK@", "toggle"]);
        apply();
    });
    for button in [&down, &up, &mute] {
        row.append(button);
    }
    page.append(&row);
    page.append(&status);
    refresh();
    page.upcast()
}

fn input() -> gtk::Widget {
    let page = page();
    page.append(&heading("Input"));
    for line in [
        "Super: search",
        "Super + Space: AI assistant",
        "Alt + Tab: switch window",
        "Super + arrows: snap window",
        "Super + Page Up/Down: workspace",
    ] {
        page.append(&note(line));
    }
    page.upcast()
}

fn snapshots() -> gtk::Widget {
    let page = page();
    page.append(&heading("Snapshots"));
    let list = gtk::Box::new(gtk::Orientation::Vertical, 6);
    let status = note("");
    let confirm = gtk::Box::new(gtk::Orientation::Horizontal, 8);
    confirm.set_visible(false);
    let confirm_label = note("Restore this snapshot?");
    let apply = gtk::Button::with_label(&tr("Restore"));
    let cancel = gtk::Button::with_label(&tr("Cancel"));
    confirm.append(&confirm_label);
    confirm.append(&apply);
    confirm.append(&cancel);
    let pending = Rc::new(RefCell::new(0u32));
    let load: Rc<dyn Fn()> = {
        let list = list.clone();
        let status = status.clone();
        let pending = pending.clone();
        let confirm = confirm.clone();
        Rc::new(move || {
            while let Some(child) = list.first_child() {
                list.remove(&child);
            }
            let text = match output("robin-rollback", &["list"]) {
                Some(text) => text,
                None => {
                    status.set_label(&tr("No snapshots available"));
                    return;
                }
            };
            let snapshots = parse_snapshots(&text);
            if snapshots.is_empty() {
                status.set_label(&tr("No snapshots available"));
                return;
            }
            status.set_label("");
            for snapshot in snapshots {
                let row = gtk::Box::new(gtk::Orientation::Horizontal, 8);
                let text = if snapshot.description.is_empty() {
                    format!("#{}  {}  {}", snapshot.id, snapshot.date, snapshot.kind)
                } else {
                    format!(
                        "#{}  {}  {}  {}",
                        snapshot.id, snapshot.date, snapshot.kind, snapshot.description
                    )
                };
                let label = gtk::Label::new(Some(&text));
                label.set_xalign(0.0);
                label.set_hexpand(true);
                row.append(&label);
                let button = gtk::Button::with_label(&tr("Restore"));
                let id = snapshot.id;
                let pending = pending.clone();
                let confirm = confirm.clone();
                let status = status.clone();
                button.connect_clicked(move |_| {
                    *pending.borrow_mut() = id;
                    status.set_label(&format!("#{id}"));
                    confirm.set_visible(true);
                });
                row.append(&button);
                list.append(&row);
            }
        })
    };
    let pending_c = pending.clone();
    let confirm_c = confirm.clone();
    let status_c = status.clone();
    let load_c = load.clone();
    apply.connect_clicked(move |_| {
        let id = *pending_c.borrow();
        confirm_c.set_visible(false);
        if id == 0 {
            return;
        }
        match Command::new("pkexec")
            .args(["robin-rollback", "rollback", &id.to_string(), "--yes"])
            .output()
        {
            Ok(out) if out.status.success() => {
                status_c.set_label(&tr("Snapshot restored. Reboot to use it."));
                load_c();
            }
            Ok(out) => {
                let detail = String::from_utf8_lossy(&out.stderr).trim().to_string();
                status_c.set_label(&format!("{} {detail}", tr("Restore failed")));
            }
            Err(error) => status_c.set_label(&error.to_string()),
        }
    });
    let confirm_hide = confirm.clone();
    cancel.connect_clicked(move |_| confirm_hide.set_visible(false));
    let refresh = gtk::Button::with_label(&tr("Refresh"));
    let load_c = load.clone();
    refresh.connect_clicked(move |_| load_c());
    page.append(&refresh);
    page.append(&list);
    page.append(&confirm);
    page.append(&status);
    load();
    page.upcast()
}

fn ai() -> gtk::Widget {
    let page = page();
    page.append(&heading("AI"));
    let status = note("");
    let refresh: Rc<dyn Fn()> = {
        let status = status.clone();
        Rc::new(move || {
            status.set_label(
                &output("robin-ai", &["status"])
                    .map(|text| text.replace('\n', " · "))
                    .unwrap_or_else(|| tr("AI service not installed").to_string()),
            );
        })
    };
    page.append(&status);
    let model = gtk::Entry::new();
    model.set_placeholder_text(Some("qwen2.5:3b"));
    let save = gtk::Button::with_label(&tr("Save model"));
    let apply = refresh.clone();
    let model_c = model.clone();
    save.connect_clicked(move |_| {
        let value = model_c.text().trim().to_string();
        if !value.is_empty() {
            spawn("robin-ai", &["set-model", &value]);
            apply();
        }
    });
    let row = gtk::Box::new(gtk::Orientation::Horizontal, 8);
    row.append(&model);
    row.append(&save);
    page.append(&row);
    let clear = gtk::Button::with_label(&tr("Clear history"));
    let apply = refresh.clone();
    clear.connect_clicked(move |_| {
        spawn("robin-ai", &["clear-history"]);
        apply();
    });
    page.append(&clear);
    page.append(&note("Privileged commands need confirmation."));
    page.append(&note("Models are downloaded only on request."));
    refresh();
    page.upcast()
}

fn about(edition: &str) -> gtk::Widget {
    let page = page();
    page.append(&heading("About"));
    for line in [
        format!("ro.bin {}", env!("CARGO_PKG_VERSION")),
        format!("ro.{edition}"),
        "GPL-3.0-or-later".to_string(),
        "© 2026 ro.bin contributors".to_string(),
        tr("Artwork: CC-BY-SA-4.0").to_string(),
    ] {
        page.append(&note(&line));
    }
    page.upcast()
}

fn main() -> Result<()> {
    let (name, _edition, theme) = config()?;
    let window = theme.app_window(&tr("Settings"))?;
    apply_icons(&window, &name);
    let root = gtk::Box::new(gtk::Orientation::Horizontal, 0);
    let sidebar = gtk::ListBox::new();
    sidebar.add_css_class("sidebar");
    sidebar.set_size_request(200, -1);
    let stack = gtk::Stack::new();
    stack.set_hexpand(true);
    stack.set_vexpand(true);
    let pages: Vec<(&str, gtk::Widget)> = vec![
        ("appearance", appearance()),
        ("display", display()),
        ("network", network()),
        ("sound", sound()),
        ("input", input()),
        ("snapshots", snapshots()),
        ("ai", ai()),
        ("about", about(&name)),
    ];
    for (key, title) in SECTIONS {
        let row = gtk::ListBoxRow::new();
        let content = gtk::Box::new(gtk::Orientation::Horizontal, 10);
        content.set_margin_top(6);
        content.set_margin_bottom(6);
        content.set_margin_start(8);
        content.set_margin_end(8);
        content.append(&icon("chevron-right", 14));
        content.append(&gtk::Label::new(Some(&tr(title))));
        row.set_child(Some(&content));
        sidebar.append(&row);
        let _ = key;
    }
    for (key, widget) in &pages {
        stack.add_named(widget, Some(key));
    }
    let stack_c = stack.clone();
    sidebar.connect_row_selected(move |_, row| {
        if let Some(row) = row
            && let Some((key, _)) = SECTIONS.get(row.index() as usize)
        {
            stack_c.set_visible_child_name(key);
        }
    });
    sidebar.select_row(sidebar.row_at_index(0).as_ref());
    root.append(&sidebar);
    root.append(&stack);
    window.set_child(Some(&root));
    run(&window);
    Ok(())
}
