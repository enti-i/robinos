// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
use gtk::gio::{self, prelude::*};
use gtk::glib;
use gtk::glib::variant::ToVariant;
use gtk::prelude::*;
use layer::{Edge, KeyboardMode, Layer, LayerShell};
use robin_overlay::{Pending, context, prompt};
use robin_ui_kit::{Layout, Result, apply_icons, config, gtk, icon, layer, run, tr};
use std::{
    cell::RefCell,
    rc::Rc,
    sync::{
        Arc, Mutex,
        mpsc::{self, Receiver, Sender},
    },
    time::Duration,
};

enum Event {
    Token(String, String),
    Done(String, String),
    Proposed(String, String, String, String, String),
    Result(String, bool, String),
}

fn main() -> Result<()> {
    let (name, edition, theme) = config()?;
    let window = theme.window("robin-overlay")?;
    let _ = theme.publish(&name);
    apply_icons(&window, &name);
    let gap = i32::from(theme.spacing);
    window.set_layer(Layer::Overlay);
    window.set_keyboard_mode(KeyboardMode::Exclusive);
    match edition.layout {
        Layout::Bottom => {
            window.set_anchor(Edge::Bottom, true);
            LayerShell::set_margin(&window, Edge::Bottom, i32::from(theme.panel_height) + gap);
        }
        Layout::Pill => {
            window.set_anchor(Edge::Top, true);
            LayerShell::set_margin(&window, Edge::Top, gap * 2);
        }
        Layout::Top => {
            window.set_anchor(Edge::Top, true);
            LayerShell::set_margin(&window, Edge::Top, 120);
        }
    }
    window.set_size_request(640, -1);

    let card = gtk::Box::new(gtk::Orientation::Vertical, gap);
    card.add_css_class("overlay");
    let header = gtk::Box::new(gtk::Orientation::Horizontal, gap);
    let title = gtk::Label::new(Some("ro.bin AI"));
    title.add_css_class("title");
    title.set_hexpand(true);
    title.set_halign(gtk::Align::Start);
    header.append(&title);
    let close = gtk::Button::new();
    close.set_child(Some(&icon("close", 16)));
    close.set_tooltip_text(Some(&tr("Close")));
    let win = window.downgrade();
    close.connect_clicked(move |_| {
        if let Some(window) = win.upgrade() {
            window.close();
        }
    });
    header.append(&close);
    card.append(&header);

    let entry = gtk::Entry::new();
    entry.set_placeholder_text(Some(&tr("Ask ro.bin AI")));
    entry.set_hexpand(true);
    card.append(&entry);
    let answer = gtk::Label::new(None);
    answer.set_wrap(true);
    answer.set_selectable(true);
    answer.set_xalign(0.0);
    let scroll = gtk::ScrolledWindow::builder()
        .child(&answer)
        .min_content_height(90)
        .max_content_height(260)
        .propagate_natural_height(true)
        .build();
    card.append(&scroll);
    let actions = gtk::Box::new(gtk::Orientation::Vertical, 6);
    card.append(&actions);
    let status = gtk::Label::new(None);
    status.add_css_class("muted");
    status.set_halign(gtk::Align::Start);
    card.append(&status);
    window.set_child(Some(&card));

    let proxy = gio::DBusProxy::for_bus_sync(
        gio::BusType::Session,
        gio::DBusProxyFlags::NONE,
        None::<&gio::DBusInterfaceInfo>,
        "org.robin.AI",
        "/org/robin/AI",
        "org.robin.AI",
        None::<&gio::Cancellable>,
    )
    .ok();
    if proxy.is_none() {
        status.set_label(&tr("AI service not available"));
    }
    let (tx, rx): (Sender<Event>, Receiver<Event>) = mpsc::channel();
    let tx = Arc::new(Mutex::new(tx));
    if let Some(proxy) = &proxy {
        let tx = tx.clone();
        proxy.connect_g_signal(move |_proxy, _sender, signal, params| {
            let event = match signal {
                "Token" => Some(Event::Token(
                    params.child_value(0).get().unwrap_or_default(),
                    params.child_value(1).get().unwrap_or_default(),
                )),
                "Done" => Some(Event::Done(
                    params.child_value(0).get().unwrap_or_default(),
                    params.child_value(1).get().unwrap_or_default(),
                )),
                "ActionProposed" => Some(Event::Proposed(
                    params.child_value(0).get().unwrap_or_default(),
                    params.child_value(1).get().unwrap_or_default(),
                    params.child_value(2).get().unwrap_or_default(),
                    params.child_value(3).get().unwrap_or_default(),
                    params.child_value(4).get().unwrap_or_default(),
                )),
                "ActionResult" => Some(Event::Result(
                    params.child_value(0).get().unwrap_or_default(),
                    params.child_value(1).get().unwrap_or(false),
                    params.child_value(2).get().unwrap_or_default(),
                )),
                _ => None,
            };
            if let Some(event) = event
                && let Ok(sender) = tx.lock()
            {
                let _ = sender.send(event);
            }
        });
    }

    let buffer: Rc<RefCell<String>> = Rc::new(RefCell::new(String::new()));
    let pending: Rc<RefCell<Pending>> = Rc::new(RefCell::new(Pending::default()));

    let send: Rc<dyn Fn()> = {
        let entry = entry.clone();
        let answer = answer.clone();
        let status = status.clone();
        let buffer = buffer.clone();
        let pending = pending.clone();
        let proxy = proxy.clone();
        let actions = actions.clone();
        let edition = name.clone();
        let window = window.clone();
        Rc::new(move || {
            let Some(text) = prompt(&entry.text()) else {
                return;
            };
            let Some(proxy) = &proxy else {
                status.set_label(&tr("AI service not available"));
                return;
            };
            pending.borrow_mut().clear();
            buffer.borrow_mut().clear();
            answer.set_label("");
            while let Some(child) = actions.first_child() {
                actions.remove(&child);
            }
            let title = window.title();
            let payload = context(&edition, title.as_deref());
            match proxy.call_sync(
                "Ask",
                Some(&(text, payload).to_variant()),
                gio::DBusCallFlags::NONE,
                5000,
                None::<&gio::Cancellable>,
            ) {
                Ok(reply) => {
                    // Ask returns the signature (s): read the tuple child, never the whole variant.
                    let id = reply.get::<(String,)>().map(|(id,)| id).unwrap_or_else(|| {
                        reply.child_value(0).get::<String>().unwrap_or_default()
                    });
                    if pending.borrow_mut().start(&id) {
                        entry.set_text("");
                        status.set_label(&tr("Thinking"));
                    } else {
                        status.set_label(&tr("Invalid reply from AI service"));
                    }
                }
                Err(error) => {
                    status.set_label(&format!("{}: {error}", tr("AI service not available")))
                }
            }
        })
    };
    let on_enter = send.clone();
    entry.connect_activate(move |_| on_enter());
    let on_button = send.clone();
    entry.connect_icon_press(move |_, _| on_button());

    let answer_c = answer.clone();
    let buffer_c = buffer.clone();
    let actions_c = actions.clone();
    let status_c = status.clone();
    let pending_c = pending.clone();
    let proxy_c = proxy.clone();
    glib::timeout_add_local(Duration::from_millis(50), move || {
        while let Ok(event) = rx.try_recv() {
            match event {
                Event::Token(id, token) => {
                    if let Some(chunk) = pending_c.borrow_mut().token(&id, &token) {
                        let mut text = buffer_c.borrow_mut();
                        text.push_str(&chunk);
                        answer_c.set_label(&text);
                    }
                }
                Event::Done(id, outcome) => {
                    if let Some(label) = pending_c.borrow_mut().done(&id, &outcome) {
                        status_c.set_label(&tr(label));
                    }
                }
                Event::Proposed(_request, action_id, tool, summary, arguments) => {
                    let card = gtk::Box::new(gtk::Orientation::Vertical, 4);
                    card.add_css_class("card");
                    let label = gtk::Label::new(Some(&format!("{summary}  [{tool}]")));
                    label.set_wrap(true);
                    label.set_xalign(0.0);
                    card.append(&label);
                    if !arguments.is_empty() {
                        let detail = gtk::Label::new(Some(&arguments));
                        detail.add_css_class("muted");
                        detail.set_wrap(true);
                        detail.set_xalign(0.0);
                        card.append(&detail);
                    }
                    let buttons = gtk::Box::new(gtk::Orientation::Horizontal, 6);
                    let confirm = gtk::Button::with_label(&tr("Run"));
                    let cancel = gtk::Button::with_label(&tr("Cancel"));
                    let chosen = action_id.clone();
                    let proxy_a = proxy_c.clone();
                    let status_a = status_c.clone();
                    let confirm_b = confirm.clone();
                    confirm.connect_clicked(move |_| {
                        if let Some(proxy) = &proxy_a {
                            let reply = proxy.call_sync(
                                "ConfirmAction",
                                Some(&(chosen.clone(), true).to_variant()),
                                gio::DBusCallFlags::NONE,
                                5000,
                                None::<&gio::Cancellable>,
                            );
                            if let Err(error) = reply {
                                status_a.set_label(&error.to_string());
                            }
                        }
                        confirm_b.set_sensitive(false);
                    });
                    let chosen = action_id;
                    let proxy_b = proxy_c.clone();
                    let cancel_b = cancel.clone();
                    cancel.connect_clicked(move |_| {
                        if let Some(proxy) = &proxy_b {
                            let _ = proxy.call_sync(
                                "ConfirmAction",
                                Some(&(chosen.clone(), false).to_variant()),
                                gio::DBusCallFlags::NONE,
                                5000,
                                None::<&gio::Cancellable>,
                            );
                        }
                        cancel_b.set_sensitive(false);
                    });
                    buttons.append(&confirm);
                    buttons.append(&cancel);
                    card.append(&buttons);
                    actions_c.append(&card);
                }
                Event::Result(action_id, ok, output) => {
                    status_c.set_label(&format!(
                        "{}: {}",
                        action_id,
                        if ok { tr("Done") } else { tr("Failed") }
                    ));
                    if !output.is_empty() {
                        let mut text = buffer_c.borrow_mut();
                        text.push('\n');
                        text.push_str(&output);
                        answer_c.set_label(&text);
                    }
                }
            }
        }
        glib::ControlFlow::Continue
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
    entry.grab_focus();
    run(&window);
    Ok(())
}
