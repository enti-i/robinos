// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
use gtk::gio::{self, prelude::*};
use gtk::{glib, prelude::*};
use layer::{Edge, Layer, LayerShell};
use robin_ui_kit::{Layout, Result, apply_icons, config, config_dir, gtk, icon, layer, run};
use std::{cell::RefCell, collections::HashSet, fs, rc::Rc};

fn pinned() -> Vec<String> {
    let path = config_dir().join("dock.toml");
    match fs::read_to_string(path) {
        Ok(text) => {
            let list = robin_dock::parse(&text);
            if list.is_empty() {
                robin_dock::DEFAULT_PINNED
                    .iter()
                    .map(|s| s.to_string())
                    .collect()
            } else {
                list
            }
        }
        Err(_) => robin_dock::DEFAULT_PINNED
            .iter()
            .map(|s| s.to_string())
            .collect(),
    }
}

fn main() -> Result<()> {
    let (name, edition, theme) = config()?;
    if edition.layout == Layout::Bottom {
        return Ok(());
    }
    let window = theme.window("robin-dock")?;
    let _ = theme.publish(&name);
    apply_icons(&window, &name);
    let height = i32::from(theme.panel_height);
    let gap = i32::from(theme.spacing);
    let size = i32::from(theme.dock_size).max(if edition.layout == Layout::Pill {
        48
    } else {
        44
    });
    window.set_layer(Layer::Top);
    window.set_anchor(Edge::Bottom, true);
    window.set_anchor(Edge::Left, false);
    window.set_anchor(Edge::Right, false);
    LayerShell::set_margin(&window, Edge::Bottom, gap);
    let row = gtk::Box::new(gtk::Orientation::Horizontal, 4);
    row.add_css_class("dock");
    let running = Rc::new(RefCell::new(HashSet::<String>::new()));
    let apps = gio::AppInfo::all();
    for pin in pinned() {
        let id = robin_dock::desktop_id(&pin);
        let Some(app) = apps
            .iter()
            .find(|app| {
                app.id()
                    .is_some_and(|candidate| candidate.as_str().eq_ignore_ascii_case(&id))
            })
            .cloned()
        else {
            eprintln!("robin-dock: application not found: {id}");
            continue;
        };
        let column = gtk::Box::new(gtk::Orientation::Vertical, 2);
        column.set_halign(gtk::Align::Center);
        let button = gtk::Button::new();
        button.set_tooltip_text(Some(&app.display_name()));
        button.set_size_request(size, size);
        let image = match app.icon() {
            Some(gicon) => gtk::Image::from_gicon(&gicon),
            None => icon("generic", 36),
        };
        image.set_pixel_size(size - 16);
        button.set_child(Some(&image));
        let motion = gtk::EventControllerMotion::new();
        let hover = button.clone();
        motion.connect_enter(move |_, _, _| hover.add_css_class("zoom"));
        let hover = button.clone();
        motion.connect_leave(move |_| hover.remove_css_class("zoom"));
        button.add_controller(motion);
        let dot = gtk::Box::new(gtk::Orientation::Horizontal, 0);
        dot.add_css_class("dot");
        dot.set_halign(gtk::Align::Center);
        dot.set_size_request(6, 6);
        dot.set_visible(running.borrow().contains(&id));
        let marker = dot.clone();
        let state = running.clone();
        let app_id = id.clone();
        button.connect_clicked(
            move |_| match app.launch(&[], None::<&gio::AppLaunchContext>) {
                Ok(()) => {
                    state.borrow_mut().insert(app_id.clone());
                    marker.set_visible(true);
                }
                Err(error) => eprintln!("robin-dock: {}: {error}", app.display_name()),
            },
        );
        column.append(&button);
        column.append(&dot);
        row.append(&column);
    }
    let spacer = gtk::Box::new(gtk::Orientation::Horizontal, 0);
    spacer.set_size_request(gap.max(4), height - 24);
    window.set_child(Some(&row));
    let _ = glib::ControlFlow::Continue;
    run(&window);
    Ok(())
}
