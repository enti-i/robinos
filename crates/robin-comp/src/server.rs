// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
use robin_comp::{Desktop, Size};
use smithay::{
    backend::renderer::utils::{on_commit_buffer_handler, with_renderer_surface_state},
    delegate_compositor, delegate_output, delegate_seat, delegate_shm, delegate_xdg_shell,
    input::{Seat, SeatHandler, SeatState, pointer::CursorImageStatus},
    output::{Mode, Output, PhysicalProperties, Subpixel},
    reexports::{
        wayland_protocols::xdg::shell::server::xdg_toplevel::State::Activated,
        wayland_server::{
            Client, DisplayHandle,
            backend::ClientData,
            protocol::{wl_buffer::WlBuffer, wl_seat::WlSeat, wl_surface::WlSurface},
        },
    },
    utils::{SERIAL_COUNTER, Serial},
    wayland::{
        buffer::BufferHandler,
        compositor::{CompositorClientState, CompositorHandler, CompositorState},
        output::OutputHandler,
        shell::xdg::{
            PopupSurface, PositionerState, ToplevelSurface, XdgShellHandler, XdgShellState,
        },
        shm::{ShmHandler, ShmState},
    },
};

#[derive(Default)]
pub struct Peer(CompositorClientState);
impl ClientData for Peer {}

pub struct Server {
    pub socket_name: std::ffi::OsString,
    pub edition: Option<String>,
    pub controls: crate::controls::Controls,
    pub snap: Option<(WlSurface, i64, i64)>,
    pub parked: [Desktop<WlSurface>; 4],
    pub workspace: usize,
    pub programs: Option<crate::effects::Programs>,
    pub effects: Option<robin_ipc::Effects>,
    pub lock_manager: smithay::wayland::session_lock::SessionLockManagerState,
    pub lock: Option<crate::lock::Lock>,
    /// Soft lock requested through IPC: blocks keybindings and desktop focus
    /// while the lock surface on the overlay layer covers the output.
    pub soft_lock: bool,
    handle: Handle,
    data_device: DataDeviceState,
    pub layers: smithay::wayland::shell::wlr_layer::WlrLayerShellState,
    compositor: CompositorState,
    shm: ShmState,
    pub shell: XdgShellState,
    seats: SeatState<Self>,
    pub seat: Seat<Self>,
    pub desktop: Desktop<WlSurface>,
    pub output: Output,
    pub drag: Option<(WlSurface, f64, f64)>,
}

impl Server {
    pub fn new(
        handle: &DisplayHandle,
        width: i32,
        height: i32,
    ) -> Result<Self, Box<dyn std::error::Error>> {
        let mut seats = SeatState::new();
        let mut seat = seats.new_wl_seat(handle, "robin");
        seat.add_keyboard(Default::default(), 400, 25)?;
        seat.add_pointer();
        seat.add_touch();
        let output = Output::new(
            "robin-0".into(),
            PhysicalProperties {
                size: (0, 0).into(),
                subpixel: Subpixel::Unknown,
                make: "ro.bin".into(),
                model: "Virtual".into(),
            },
        );
        output.create_global::<Self>(handle);
        let mut server = Self {
            socket_name: Default::default(),
            edition: None,
            controls: Default::default(),
            snap: None,
            workspace: 0,
            parked: std::array::from_fn(|_| {
                Desktop::new(Size::new(width as u32, height as u32).unwrap())
            }),
            programs: None,
            effects: None,
            lock: None,
            soft_lock: false,
            lock_manager: smithay::wayland::session_lock::SessionLockManagerState::new::<Self, _>(
                handle,
                |_| true,
            ),
            handle: handle.clone(),
            data_device: DataDeviceState::new::<Self>(handle),
            layers: smithay::wayland::shell::wlr_layer::WlrLayerShellState::new::<Self>(handle),
            compositor: CompositorState::new::<Self>(handle),
            shm: ShmState::new::<Self>(handle, []),
            shell: XdgShellState::new::<Self>(handle),
            drag: None,
            seat,
            seats,
            output,
            desktop: Desktop::new(Size::new(width as u32, height as u32).ok_or("empty output")?),
        };
        server.resize(width, height);
        Ok(server)
    }

    pub fn resize(&mut self, w: i32, h: i32) {
        if w <= 0 || h <= 0 {
            return;
        }
        let mode = Mode {
            size: (w, h).into(),
            refresh: 60_000,
        };
        self.output
            .change_current_state(Some(mode), None, None, Some((0, 0).into()));
        self.output.set_preferred(mode);
        self.configure_lock();
        if let Some(s) = self.lock.as_ref().and_then(|l| l.surface.as_ref())
            && s.alive()
        {
            s.send_configure();
        }
        smithay::desktop::layer_map_for_output(&self.output).arrange();
        for desk in &mut self.parked {
            desk.resize_output(Size::new(w as u32, h as u32).unwrap());
        }
        self.desktop
            .resize_output(Size::new(w as u32, h as u32).unwrap());
    }

    pub fn sync_focus(&mut self) {
        if self.lock.is_some() || self.soft_lock {
            return;
        }
        let focus = self.desktop.focused().cloned();
        for top in self.shell.toplevel_surfaces() {
            if !top.is_initial_configure_sent() {
                continue;
            }
            top.with_pending_state(|state| {
                if Some(top.wl_surface()) == focus.as_ref() {
                    state.states.set(Activated);
                } else {
                    state.states.unset(Activated);
                }
            });
            top.send_pending_configure();
        }
        if let Some(keyboard) = self.seat.get_keyboard() {
            keyboard.set_focus(self, focus, SERIAL_COUNTER.next_serial());
        }
    }

    fn remove(&mut self, surface: &WlSurface) {
        for desk in &mut self.parked {
            desk.unmap(surface);
        }
        if self.snap.as_ref().is_some_and(|(id, _, _)| id == surface) {
            self.snap = None;
        }
        if self.desktop.unmap(surface).is_some() {
            self.output.leave(surface);
            self.sync_focus();
        }
    }
}

impl CompositorHandler for Server {
    fn compositor_state(&mut self) -> &mut CompositorState {
        &mut self.compositor
    }
    fn client_compositor_state<'a>(&self, c: &'a Client) -> &'a CompositorClientState {
        &c.get_data::<Peer>().expect("registered Wayland client").0
    }

    fn commit(&mut self, surface: &WlSurface) {
        on_commit_buffer_handler::<Self>(surface);
        if let Some(lock) = &self.lock
            && lock
                .surface
                .as_ref()
                .is_some_and(|s| s.wl_surface() == surface)
        {
            self.seat.get_keyboard().unwrap().set_focus(
                self,
                Some(surface.clone()),
                SERIAL_COUNTER.next_serial(),
            );
            return;
        }
        if self.layer_commit(surface) {
            return;
        }
        let Some(top) = self
            .shell
            .toplevel_surfaces()
            .iter()
            .find(|t| t.wl_surface() == surface)
            .cloned()
        else {
            return;
        };
        let size = with_renderer_surface_state(surface, |state| state.surface_size()).flatten();
        if let Some(size) = size {
            if !top.ensure_configured() {
                return;
            }
            let Some(size) = Size::new(size.w as u32, size.h as u32) else {
                return;
            };
            if self
                .parked
                .iter_mut()
                .any(|d| d.resize_surface(surface, size).is_some())
            {
                return;
            }
            if self.desktop.resize_surface(surface, size).is_none() {
                let offset = 32 + 48 * (self.desktop.surfaces().len() % 8) as i64;
                self.desktop.map(surface.clone(), size, offset, offset);
                self.output.enter(surface);
                self.sync_focus();
            }
            if self.snap.as_ref().is_some_and(|(id, _, _)| id == surface)
                && let Some((id, x, y)) = self.snap.take()
            {
                self.desktop.move_surface(&id, x, y);
            }
        } else if self.parked.iter_mut().any(|d| d.unmap(surface).is_some()) {
            top.reset_initial_configure_sent();
        } else if self.desktop.unmap(surface).is_some() {
            self.output.leave(surface);
            top.reset_initial_configure_sent();
            self.sync_focus();
        } else if !top.is_initial_configure_sent() {
            top.send_configure();
        }
    }
    fn destroyed(&mut self, surface: &WlSurface) {
        self.remove(surface);
    }
}

impl XdgShellHandler for Server {
    fn xdg_shell_state(&mut self) -> &mut XdgShellState {
        &mut self.shell
    }
    fn new_toplevel(&mut self, top: ToplevelSurface) {
        top.with_pending_state(|pending| {
            pending.bounds = self
                .output
                .current_mode()
                .map(|m| (m.size.w, m.size.h).into())
        });
    }
    fn toplevel_destroyed(&mut self, top: ToplevelSurface) {
        self.remove(top.wl_surface());
    }

    // Reject unsupported popup roles rather than grant an untracked input grab.
    fn new_popup(&mut self, popup: PopupSurface, _: PositionerState) {
        popup.send_popup_done();
    }
    fn grab(&mut self, popup: PopupSurface, _: WlSeat, _: Serial) {
        popup.send_popup_done();
    }
    fn reposition_request(&mut self, popup: PopupSurface, _: PositionerState, _: u32) {
        popup.send_popup_done();
    }
}

impl OutputHandler for Server {}
impl BufferHandler for Server {
    fn buffer_destroyed(&mut self, _: &WlBuffer) {}
}
impl ShmHandler for Server {
    fn shm_state(&self) -> &ShmState {
        &self.shm
    }
}
impl SeatHandler for Server {
    type KeyboardFocus = WlSurface;
    type PointerFocus = WlSurface;
    type TouchFocus = WlSurface;
    fn seat_state(&mut self) -> &mut SeatState<Self> {
        &mut self.seats
    }
    fn focus_changed(&mut self, seat: &Seat<Self>, surface: Option<&WlSurface>) {
        set_data_device_focus(&self.handle, seat, surface.and_then(Resource::client));
    }
    fn cursor_image(&mut self, _: &Seat<Self>, _: CursorImageStatus) {}
}
delegate_compositor!(Server);
delegate_shm!(Server);
delegate_seat!(Server);
delegate_output!(Server);
delegate_xdg_shell!(Server);

use smithay::reexports::wayland_server::{DisplayHandle as Handle, Resource};
use smithay::wayland::selection::{
    SelectionHandler,
    data_device::{
        ClientDndGrabHandler, DataDeviceHandler, DataDeviceState, ServerDndGrabHandler,
        set_data_device_focus,
    },
};
impl SelectionHandler for Server {
    type SelectionUserData = ();
}
impl DataDeviceHandler for Server {
    fn data_device_state(&self) -> &DataDeviceState {
        &self.data_device
    }
}
impl ClientDndGrabHandler for Server {}
impl ServerDndGrabHandler for Server {
    fn send(&mut self, _: String, fd: std::os::fd::OwnedFd, _: Seat<Self>) {
        drop(fd);
    }
}
smithay::delegate_data_device!(Server);
