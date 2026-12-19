// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
use crate::server::Server;
use smithay::{
    input::pointer::MotionEvent,
    reexports::wayland_server::{Resource, backend::ClientId, protocol::wl_output::WlOutput},
    utils::SERIAL_COUNTER,
    wayland::session_lock::{
        LockSurface, SessionLockHandler, SessionLockManagerState, SessionLocker,
    },
};

pub struct Lock {
    owner: ClientId,
    pending: Option<SessionLocker>,
    pub surface: Option<LockSurface>,
}

impl Server {
    pub fn confirm_lock(&mut self) {
        if let Some(lock) = &mut self.lock
            && let Some(request) = lock.pending.take()
        {
            request.lock();
        }
    }

    pub fn configure_lock(&self) {
        if let Some(surface) = self.lock.as_ref().and_then(|l| l.surface.as_ref())
            && surface.alive()
        {
            let size = self.output.current_mode().unwrap().size;
            surface.with_pending_state(|s| s.size = Some((size.w as u32, size.h as u32).into()));
        }
    }
}

impl SessionLockHandler for Server {
    fn lock_state(&mut self) -> &mut SessionLockManagerState {
        &mut self.lock_manager
    }
    fn lock(&mut self, confirmation: SessionLocker) {
        if self.lock.is_some() {
            return;
        }
        let Some(client) = confirmation.ext_session_lock().client() else {
            return;
        };
        self.lock = Some(Lock {
            owner: client.id(),
            pending: Some(confirmation),
            surface: None,
        });
        self.drag = None;
        self.controls = Default::default();
        self.seat.get_touch().unwrap().cancel(self);
        let serial = SERIAL_COUNTER.next_serial();
        let pointer = self.seat.get_pointer().unwrap();
        pointer.unset_grab(self, serial, 0);
        pointer.motion(
            self,
            None,
            &MotionEvent {
                location: pointer.current_location(),
                serial,
                time: 0,
            },
        );
        pointer.frame(self);
        let keyboard = self.seat.get_keyboard().unwrap();
        keyboard.unset_grab(self);
        keyboard.set_focus(self, None, serial);
    }
    fn new_surface(&mut self, surface: LockSurface, _: WlOutput) {
        let Some(lock) = &mut self.lock else { return };
        if lock.surface.is_some()
            || !surface
                .wl_surface()
                .client()
                .is_some_and(|c| c.id() == lock.owner)
        {
            return;
        }
        lock.surface = Some(surface);
        self.configure_lock();
    }
    fn unlock(&mut self) {
        self.lock = None;
        self.sync_focus();
    }
}
smithay::delegate_session_lock!(Server);
