// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
use gtk::{gio, glib, prelude::*};
use layer::{Edge, KeyboardMode, Layer, LayerShell};
use robin_ui_kit::{Layout, Result, config, gtk, layer, run, tr};

fn main() -> Result<()> {
    let (_, edition, theme) = config()?;
    let window = theme.window("robin-launcher")?;
    window.set_layer(Layer::Overlay);
    window.set_keyboard_mode(KeyboardMode::Exclusive);
    if edition.layout == Layout::Bottom {
        window.set_anchor(Edge::Bottom, true);
        window.set_anchor(Edge::Left, true);
        LayerShell::set_margin(&window, Edge::Bottom, 12);
        LayerShell::set_margin(&window, Edge::Left, 12);
    }
    let body = gtk::Box::new(gtk::Orientation::Vertical, theme.spacing.into());
    body.add_css_class("search");
    let search = gtk::SearchEntry::new();
    search.set_placeholder_text(Some(&tr("Search applications")));
    body.append(&search);
    let list = gtk::ListBox::new();
    list.set_selection_mode(gtk::SelectionMode::None);
    let mut apps = gio::AppInfo::all();
    apps.retain(|app| app.should_show());
    apps.sort_by_key(|app| app.display_name().to_lowercase());
    let mut rows = Vec::new();
    for app in apps {
        let label = app.display_name();
        let button = gtk::Button::new();
        let content = gtk::Box::new(gtk::Orientation::Horizontal, 12);
        let text = gtk::Label::new(Some(&label));
        text.set_ellipsize(gtk::pango::EllipsizeMode::End);
        text.set_max_width_chars(32);
        content.append(&text);
        button.set_child(Some(&content));
        let win = window.downgrade();
        button.connect_clicked(
            move |_| match app.launch(&[], None::<&gio::AppLaunchContext>) {
                Ok(()) => {
                    if let Some(window) = win.upgrade() {
                        window.close();
                    }
                }
                Err(error) => eprintln!("{}: {error}", app.display_name()),
            },
        );
        let row = gtk::ListBoxRow::new();
        row.set_child(Some(&button));
        list.append(&row);
        rows.push((label.to_lowercase(), row, button));
    }
    let rows = std::rc::Rc::new(rows);
    let results = rows.clone();
    search.connect_search_changed(move |entry| {
        let query = entry.text().to_lowercase();
        for (name, row, _) in results.iter() {
            row.set_visible(name.contains(&query));
        }
    });
    search.connect_activate(move |entry| {
        let query = entry.text().to_lowercase();
        if let Some((_, _, button)) = rows.iter().find(|(name, _, _)| name.contains(&query)) {
            button.emit_clicked();
        }
    });
    let keys = gtk::EventControllerKey::new();
    keys.set_propagation_phase(gtk::PropagationPhase::Capture);
    let win = window.downgrade();
    keys.connect_key_pressed(move |_, key, _, _| {
        if key == gtk::gdk::Key::Escape {
            if let Some(window) = win.upgrade() {
                window.close();
            }
            return glib::Propagation::Stop;
        }
        glib::Propagation::Proceed
    });
    window.add_controller(keys);
    let scroll = gtk::ScrolledWindow::builder()
        .child(&list)
        .min_content_width(380)
        .min_content_height(300)
        .build();
    body.append(&scroll);
    window.set_child(Some(&body));
    GtkWindowExt::set_focus(&window, Some(&search));
    run(&window);
    Ok(())
}
