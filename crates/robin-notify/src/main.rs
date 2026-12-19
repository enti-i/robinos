// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
use gtk::gio;
use gtk::glib;
use gtk::glib::variant::ToVariant;
use gtk::prelude::*;
use layer::{Edge, Layer, LayerShell};
use robin_notify::Store;
use robin_ui_kit::{Result, apply_icons, config, gtk, icon, layer, run, tr};
use std::{cell::RefCell, rc::Rc, time::Duration};

const BUS: &str = "org.freedesktop.Notifications";
const PATH: &str = "/org/freedesktop/Notifications";

const XML: &str = r#"<node>
  <interface name="org.freedesktop.Notifications">
    <method name="Notify">
      <arg type="s" direction="in"/>
      <arg type="u" direction="in"/>
      <arg type="s" direction="in"/>
      <arg type="s" direction="in"/>
      <arg type="s" direction="in"/>
      <arg type="as" direction="in"/>
      <arg type="a{sv}" direction="in"/>
      <arg type="i" direction="in"/>
      <arg type="u" direction="out"/>
    </method>
    <method name="CloseNotification"><arg type="u" direction="in"/></method>
    <method name="GetCapabilities"><arg type="as" direction="out"/></method>
    <method name="GetServerInformation">
      <arg type="s" direction="out"/>
      <arg type="s" direction="out"/>
      <arg type="s" direction="out"/>
      <arg type="s" direction="out"/>
    </method>
    <signal name="NotificationClosed"><arg type="u"/><arg type="u"/></signal>
    <signal name="ActionInvoked"><arg type="u"/><arg type="s"/></signal>
  </interface>
</node>"#;

type Rerender = Rc<RefCell<Option<Rc<dyn Fn()>>>>;

fn closed(connection: &gio::DBusConnection, id: u32, reason: u32) {
    let _ = connection.emit_signal(
        None,
        PATH,
        BUS,
        "NotificationClosed",
        Some(&(id, reason).to_variant()),
    );
}

fn render(
    list: &gtk::Box,
    store: &Rc<RefCell<Store>>,
    connection: &gio::DBusConnection,
    again: &Rerender,
) {
    while let Some(child) = list.first_child() {
        list.remove(&child);
    }
    for note in store.borrow().items() {
        let card = gtk::Box::new(gtk::Orientation::Vertical, 4);
        card.add_css_class("card");
        let header = gtk::Box::new(gtk::Orientation::Horizontal, 8);
        let title = gtk::Label::new(Some(&note.summary));
        title.add_css_class("title");
        title.set_hexpand(true);
        title.set_halign(gtk::Align::Start);
        title.set_ellipsize(gtk::pango::EllipsizeMode::End);
        header.append(&title);
        let close = gtk::Button::new();
        close.set_child(Some(&icon("close", 14)));
        close.set_tooltip_text(Some(&tr("Close")));
        let store_c = store.clone();
        let conn_c = connection.clone();
        let again_c = again.clone();
        let id = note.id;
        close.connect_clicked(move |_| {
            store_c.borrow_mut().close(id);
            closed(&conn_c, id, 2);
            if let Some(render) = again_c.borrow().as_ref() {
                render();
            }
        });
        header.append(&close);
        card.append(&header);
        if !note.body.is_empty() {
            let body = gtk::Label::new(Some(&note.body));
            body.set_wrap(true);
            body.set_xalign(0.0);
            body.add_css_class("muted");
            card.append(&body);
        }
        list.append(&card);
    }
}

fn main() -> Result<()> {
    let (name, _, theme) = config()?;
    let connection = gio::bus_get_sync(gio::BusType::Session, None::<&gio::Cancellable>)
        .map_err(|e| format!("D-Bus session bus unavailable: {e}"))?;
    let reply = connection.call_sync(
        Some("org.freedesktop.DBus"),
        "/org/freedesktop/DBus",
        "org.freedesktop.DBus",
        "RequestName",
        Some(&(BUS, 0u32).to_variant()),
        None,
        gio::DBusCallFlags::NONE,
        -1,
        None::<&gio::Cancellable>,
    )?;
    let code = reply.get::<u32>().unwrap_or(0);
    if code != 1 && code != 4 {
        return Err(format!("notification name is owned by another process ({code})").into());
    }
    let window = theme.window("robin-notify")?;
    let _ = theme.publish(&name);
    apply_icons(&window, &name);
    let gap = i32::from(theme.spacing);
    window.set_layer(Layer::Top);
    window.set_anchor(Edge::Top, true);
    window.set_anchor(Edge::Right, true);
    LayerShell::set_margin(&window, Edge::Top, gap * 6);
    LayerShell::set_margin(&window, Edge::Right, gap);
    window.set_size_request(360, -1);
    let list = gtk::Box::new(gtk::Orientation::Vertical, gap);
    list.add_css_class("notify");
    window.set_child(Some(&list));

    let store = Rc::new(RefCell::new(Store::new()));
    let again: Rerender = Rc::new(RefCell::new(None));
    let list_c = list.clone();
    let store_c = store.clone();
    let conn_c = connection.clone();
    let again_c = again.clone();
    let refresh: Rc<dyn Fn()> = Rc::new(move || render(&list_c, &store_c, &conn_c, &again_c));
    *again.borrow_mut() = Some(refresh.clone());

    let node = gio::DBusNodeInfo::for_xml(XML)?;
    let interface = node
        .lookup_interface(BUS)
        .ok_or("notification interface missing")?;
    let store_d = store.clone();
    let again_d = again.clone();
    let conn_d = connection.clone();
    let refresh_d = refresh.clone();
    let _registration = connection
        .register_object(PATH, &interface)
        .method_call(
            move |_conn, _sender, _path, _iface, method, params, invocation| match method {
                "Notify" => {
                    let app = params.child_value(0).get::<String>().unwrap_or_default();
                    let replaces = params.child_value(1).get::<u32>().unwrap_or(0);
                    let summary = params.child_value(3).get::<String>().unwrap_or_default();
                    let body = params.child_value(4).get::<String>().unwrap_or_default();
                    let timeout = params.child_value(7).get::<i32>().unwrap_or(-1);
                    let id = store_d
                        .borrow_mut()
                        .notify(&app, replaces, &summary, &body, timeout);
                    let millis = if timeout < 0 { 5000 } else { timeout };
                    if millis > 0 {
                        let store_t = store_d.clone();
                        let conn_t = conn_d.clone();
                        let again_t = again_d.clone();
                        glib::timeout_add_local(Duration::from_millis(millis as u64), move || {
                            if store_t.borrow_mut().close(id) {
                                closed(&conn_t, id, 1);
                                if let Some(render) = again_t.borrow().as_ref() {
                                    render();
                                }
                            }
                            glib::ControlFlow::Break
                        });
                    }
                    refresh_d();
                    invocation.return_value(Some(&id.to_variant()));
                }
                "CloseNotification" => {
                    let id = params.child_value(0).get::<u32>().unwrap_or(0);
                    if store_d.borrow_mut().close(id) {
                        closed(&conn_d, id, 3);
                        refresh_d();
                    }
                    invocation.return_value(None);
                }
                "GetCapabilities" => {
                    let capabilities = vec![
                        "body".to_string(),
                        "icon-static".to_string(),
                        "persistence".to_string(),
                    ];
                    invocation.return_value(Some(&capabilities.to_variant()));
                }
                "GetServerInformation" => {
                    invocation
                        .return_value(Some(&("ro.bin", "ro.bin", "0.1.0", "1.2").to_variant()));
                }
                _ => invocation.return_value(None),
            },
        )
        .build()?;
    run(&window);
    Ok(())
}
