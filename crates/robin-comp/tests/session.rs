// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
//! Launch the installed backend in a private runtime directory and commit real SHM buffers.
use serde_json::{Value, json};
use std::{
    io::{BufRead, BufReader, Write},
    os::{fd::AsFd, unix::net::UnixStream},
    path::Path,
    process::{Command, Stdio},
    time::Duration,
};
use wayland_client::{
    Connection, Dispatch, QueueHandle, delegate_noop,
    globals::{GlobalListContents, registry_queue_init},
    protocol::{
        wl_buffer, wl_callback, wl_compositor, wl_registry, wl_shm, wl_shm_pool, wl_surface,
    },
};
use wayland_protocols::xdg::shell::client::{xdg_surface, xdg_toplevel, xdg_wm_base};

#[derive(Default)]
struct Client {
    locked: bool,
    configured: [bool; 2],
    active: [bool; 2],
    frames: [bool; 2],
}
delegate_noop!(Client: ignore wl_compositor::WlCompositor);
delegate_noop!(Client: ignore wl_surface::WlSurface);
delegate_noop!(Client: ignore wl_buffer::WlBuffer);
delegate_noop!(Client: ignore wl_shm::WlShm);
delegate_noop!(Client: ignore wl_shm_pool::WlShmPool);
impl Dispatch<wl_registry::WlRegistry, GlobalListContents> for Client {
    fn event(
        _: &mut Self,
        _: &wl_registry::WlRegistry,
        _: wl_registry::Event,
        _: &GlobalListContents,
        _: &Connection,
        _: &QueueHandle<Self>,
    ) {
    }
}
impl Dispatch<xdg_wm_base::XdgWmBase, ()> for Client {
    fn event(
        _: &mut Self,
        wm: &xdg_wm_base::XdgWmBase,
        event: xdg_wm_base::Event,
        _: &(),
        _: &Connection,
        _: &QueueHandle<Self>,
    ) {
        if let xdg_wm_base::Event::Ping { serial } = event {
            wm.pong(serial);
        }
    }
}
impl Dispatch<xdg_surface::XdgSurface, usize> for Client {
    fn event(
        state: &mut Self,
        xdg: &xdg_surface::XdgSurface,
        event: xdg_surface::Event,
        i: &usize,
        _: &Connection,
        _: &QueueHandle<Self>,
    ) {
        if let xdg_surface::Event::Configure { serial } = event {
            xdg.ack_configure(serial);
            state.configured[*i] = true;
        }
    }
}
impl Dispatch<xdg_toplevel::XdgToplevel, usize> for Client {
    fn event(
        state: &mut Self,
        _: &xdg_toplevel::XdgToplevel,
        event: xdg_toplevel::Event,
        i: &usize,
        _: &Connection,
        _: &QueueHandle<Self>,
    ) {
        if let xdg_toplevel::Event::Configure { states, .. } = event {
            state.active[*i] = states
                .as_chunks::<4>()
                .0
                .iter()
                .any(|s| *s == (xdg_toplevel::State::Activated as u32).to_ne_bytes());
        }
    }
}
impl Dispatch<wl_callback::WlCallback, usize> for Client {
    fn event(
        state: &mut Self,
        _: &wl_callback::WlCallback,
        _: wl_callback::Event,
        i: &usize,
        _: &Connection,
        _: &QueueHandle<Self>,
    ) {
        state.frames[*i] = true;
    }
}

fn layout(path: &Path) -> Value {
    let mut socket = UnixStream::connect(path.join("robin-comp.sock")).unwrap();
    socket
        .set_read_timeout(Some(Duration::from_secs(3)))
        .unwrap();
    writeln!(socket, "{}", json!({"command":"list-windows"})).unwrap();
    serde_json::from_reader(socket).unwrap()
}

fn run(backend: &str) {
    let dir = tempfile::tempdir().unwrap();
    let mut child = Command::new(env!("CARGO_BIN_EXE_robin-comp"))
        .args(["--backend", backend])
        .env("XDG_RUNTIME_DIR", dir.path())
        .stdout(Stdio::piped())
        .spawn()
        .unwrap();
    let pipe = child.stdout.take().unwrap();
    let (done, guard) = std::sync::mpsc::channel::<()>();
    let watchdog = std::thread::spawn(move || {
        let _ = guard.recv_timeout(Duration::from_secs(20));
        let _ = child.kill();
        child.wait().unwrap();
    });
    let mut line = String::new();
    BufReader::new(pipe).read_line(&mut line).unwrap();
    let name = line
        .trim()
        .strip_prefix("WAYLAND_DISPLAY=")
        .expect("compositor startup");
    let stream = UnixStream::connect(dir.path().join(name)).unwrap();
    let connection = Connection::from_socket(stream).unwrap();
    let (globals, mut queue) = registry_queue_init::<Client>(&connection).unwrap();
    let q = &queue.handle();
    let compositor: wl_compositor::WlCompositor = globals.bind(q, 1..=4, ()).unwrap();
    let wm: xdg_wm_base::XdgWmBase = globals.bind(q, 1..=4, ()).unwrap();
    let shm: wl_shm::WlShm = globals.bind(q, 1..=1, ()).unwrap();
    let mut state = Client::default();
    let mut roles = Vec::new();
    for (i, (w, h, color)) in [(320, 210, 0xff66e6cfu32), (250, 160, 0xffff865b)]
        .into_iter()
        .enumerate()
    {
        let surface = compositor.create_surface(q, ());
        let xdg = wm.get_xdg_surface(&surface, q, i);
        let top = xdg.get_toplevel(q, i);
        surface.commit();
        queue.roundtrip(&mut state).unwrap();
        assert!(state.configured[i]);
        let mut file = tempfile::tempfile().unwrap();
        file.write_all(&color.to_ne_bytes().repeat((w * h) as usize))
            .unwrap();
        let pool = shm.create_pool(file.as_fd(), w * h * 4, q, ());
        let buffer = pool.create_buffer(0, w, h, w * 4, wl_shm::Format::Xrgb8888, q, ());
        pool.destroy();
        surface.attach(Some(&buffer), 0, 0);
        surface.damage(0, 0, w, h);
        surface.frame(q, i);
        surface.commit();
        roles.push((top, xdg, surface));
        while !state.frames[i] {
            queue.blocking_dispatch(&mut state).unwrap();
        }
        assert!(state.active[i]);
    }
    assert_eq!(state.active, [false, true]);
    assert_eq!(
        layout(dir.path()),
        json!([
            {"x":32,"y":32,"width":320,"height":210,"focused":false},
            {"x":80,"y":80,"width":250,"height":160,"focused":true}
        ])
    );
    let manager: ext_session_lock_manager_v1::ExtSessionLockManagerV1 =
        globals.bind(q, 1..=1, ()).unwrap();
    let lock = manager.lock(q, ());
    while !state.locked {
        queue.blocking_dispatch(&mut state).unwrap();
    }
    assert_eq!(layout(dir.path()), json!({"error":"locked"}));
    state.frames[0] = false;
    roles[0].2.frame(q, 0);
    roles[0].2.commit();
    for _ in 0..3 {
        queue.roundtrip(&mut state).unwrap();
    }
    assert!(
        !state.frames[0],
        "hidden surface received a frame while locked"
    );
    lock.unlock_and_destroy();
    while !state.frames[0] {
        queue.blocking_dispatch(&mut state).unwrap();
    }
    assert_eq!(layout(dir.path()).as_array().unwrap().len(), 2);
    let (top, xdg, surface) = roles.pop().unwrap();
    top.destroy();
    xdg.destroy();
    surface.destroy();
    queue.roundtrip(&mut state).unwrap();
    assert!(state.active[0]);
    assert_eq!(layout(dir.path()).as_array().unwrap().len(), 1);
    roles[0].2.attach(None, 0, 0);
    roles[0].2.commit();
    queue.roundtrip(&mut state).unwrap();
    assert_eq!(layout(dir.path()), json!([]));
    drop(done);
    watchdog.join().unwrap();
}

#[test]
fn headless_two_surfaces() {
    run("headless");
}

#[test]
#[ignore = "requires an X display with EGL"]
fn nested_two_surfaces() {
    run("winit");
}

use wayland_protocols::ext::session_lock::v1::client::{
    ext_session_lock_manager_v1, ext_session_lock_v1,
};
delegate_noop!(Client: ignore ext_session_lock_manager_v1::ExtSessionLockManagerV1);
impl Dispatch<ext_session_lock_v1::ExtSessionLockV1, ()> for Client {
    fn event(
        state: &mut Self,
        _: &ext_session_lock_v1::ExtSessionLockV1,
        event: ext_session_lock_v1::Event,
        _: &(),
        _: &Connection,
        _: &QueueHandle<Self>,
    ) {
        assert!(matches!(event, ext_session_lock_v1::Event::Locked));
        state.locked = true;
    }
}
