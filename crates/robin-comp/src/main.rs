// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
mod controls;
mod direct;
mod effects;
mod ipc;
mod layers;
mod lock;
mod server;

use robin_comp::parse_args;
use server::{Peer, Server};
use smithay::{
    backend::{
        input::{
            AbsolutePositionEvent, ButtonState, Event, InputBackend, InputEvent, KeyboardKeyEvent,
            PointerButtonEvent, PointerMotionEvent,
        },
        renderer::{
            Color32F, Frame, Renderer,
            element::{
                Kind,
                surface::{WaylandSurfaceRenderElement, render_elements_from_surface_tree},
            },
            gles::{GlesRenderer, GlesTarget, ffi},
            sync::SyncPoint,
            utils::draw_render_elements,
        },
        winit::{self as nested, WinitEvent, WinitGraphicsBackend},
    },
    input::{
        keyboard::FilterResult,
        pointer::{ButtonEvent, MotionEvent},
    },
    reexports::wayland_server::{Display, ListeningSocket},
    utils::{Rectangle, SERIAL_COUNTER, Transform},
    wayland::compositor::{SurfaceAttributes, TraversalAction, with_surface_tree_downward},
};
use std::{
    env,
    sync::Arc,
    time::{Duration, Instant},
};
use winit::platform::pump_events::PumpStatus;

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;

fn main() -> Result<()> {
    let options = match parse_args(env::args().skip(1)) {
        Ok(options) => options,
        Err(error) => {
            return Err(format!(
                "{error}; usage: robin-comp [--backend headless|winit|drm] [--client PROGRAM]"
            )
            .into());
        }
    };
    let backend = match options.backend.as_deref() {
        Some(name) => name,
        None if env::var_os("WAYLAND_DISPLAY").is_some() || env::var_os("DISPLAY").is_some() => {
            "winit"
        }
        None if std::path::Path::new("/dev/dri").exists() => "drm",
        None => "headless",
    };
    let mut direct = if backend == "drm" {
        Some(direct::Direct::open()?)
    } else {
        None
    };
    let graphical = backend == "winit";
    let mut graphics = if graphical {
        Some(nested::init::<GlesRenderer>()?)
    } else {
        None
    };
    if let Some((backend, _)) = &graphics {
        backend.window().set_title("ro.bin");
    }
    let renderer = graphics
        .as_mut()
        .map(|(g, _)| g.renderer())
        .or_else(|| direct.as_mut().map(|d| &mut d.renderer));
    let require_gpu = env::var("ROBIN_REQUIRE_GPU").as_deref() == Ok("1");
    let mut programs = None;
    if let Some(renderer) = renderer {
        let name = renderer.with_context(|gl| {
            // SAFETY: with_context makes this context current. Copy the GL-owned string immediately.
            unsafe {
                let p = gl.GetString(ffi::RENDERER);
                if p.is_null() {
                    return String::new();
                }
                std::ffi::CStr::from_ptr(p.cast())
                    .to_string_lossy()
                    .into_owned()
            }
        })?;
        let device =
            smithay::backend::egl::EGLDevice::device_for_display(renderer.egl_context().display());
        let software = device.as_ref().is_ok_and(|d| d.is_software())
            || [
                "llvmpipe",
                "softpipe",
                "swiftshader",
                "swrast",
                "software rasterizer",
            ]
            .iter()
            .any(|id| name.to_lowercase().contains(id));
        let verified = device.is_ok_and(|d| {
            d.render_device_path()
                .or_else(|_| d.drm_device_path())
                .is_ok_and(|path| path.exists())
        });
        eprintln!("GLES renderer: {name}, software={software}, DRM node={verified}");
        if require_gpu && (software || !verified || name.is_empty()) {
            return Err("hardware GPU required but unavailable or unverified".into());
        }
        programs = Some(effects::Programs::new(
            renderer,
            software && env::var("ROBIN_TEST_BLUR").as_deref() != Ok("1"),
        )?);
    } else if require_gpu {
        return Err("headless has no graphics context".into());
    }
    let (w, h) = graphics
        .as_ref()
        .map(|(g, _)| g.window_size().into())
        .or_else(|| direct.as_ref().map(|d| d.size()))
        .unwrap_or((1280, 720));
    let mut display = Display::<Server>::new()?;
    let mut state = Server::new(&display.handle(), w, h)?;
    state.programs = programs;
    let socket = ListeningSocket::bind_auto("wayland", 1..64)?;
    state.socket_name = socket.socket_name().unwrap().to_os_string();
    let mut ipc = ipc::Control::bind()?;
    println!(
        "WAYLAND_DISPLAY={}",
        socket.socket_name().unwrap().to_string_lossy()
    );
    let mut client = if let Some(program) = &options.client {
        Some(
            std::process::Command::new(program)
                .env("WAYLAND_DISPLAY", socket.socket_name().unwrap())
                .env("GDK_BACKEND", "wayland")
                .env("GSK_RENDERER", "cairo")
                .spawn()?,
        )
    } else {
        None
    };
    let start = Instant::now();
    loop {
        let tick = Instant::now();
        if let Some(child) = &mut client
            && let Ok(Some(_)) = child.try_wait()
        {
            break;
        }
        if let Some((_, events)) = &mut graphics {
            let mut closed = false;
            let status = events.dispatch_new_events(|event| match event {
                WinitEvent::CloseRequested => closed = true,
                WinitEvent::Focus(false) => state.drag = None,
                WinitEvent::Resized { size, .. } => state.resize(size.w, size.h),
                WinitEvent::Input(event) => state.input(event),
                _ => {}
            });
            if closed || matches!(status, PumpStatus::Exit(_)) {
                break;
            }
        }
        if let Some(d) = &mut direct {
            d.dispatch(&mut state)?;
        }
        while let Some(stream) = socket.accept()? {
            display
                .handle()
                .insert_client(stream, Arc::new(Peer::default()))?;
        }
        display.dispatch_clients(&mut state)?;
        ipc.poll(&state.desktop, state.lock.is_some(), &mut state.soft_lock)?;
        state.effects = ipc.effects;
        if let Some(edition) = ipc.edition.take() {
            state.edition = Some(edition);
        }
        if let Some((graphics, _)) = &mut graphics {
            state.paint(graphics)?;
        }
        if direct.is_none() {
            state.confirm_lock();
        }
        if direct
            .as_mut()
            .map(|d| d.paint(&state))
            .transpose()?
            .unwrap_or(true)
        {
            state.frames(start.elapsed().as_millis() as u32);
        }
        display.flush_clients()?;
        std::thread::sleep(Duration::from_micros(16667).saturating_sub(tick.elapsed()));
    }
    Ok(())
}

impl Server {
    fn frames(&self, time: u32) {
        for (root, _) in &self.scene() {
            with_surface_tree_downward(
                root,
                (),
                |_, _, _| TraversalAction::DoChildren(()),
                |_, data, _| {
                    let mut attributes = data.cached_state.get::<SurfaceAttributes>();
                    for callback in attributes.current().frame_callbacks.drain(..) {
                        callback.done(time);
                    }
                },
                |_, _, _| true,
            );
        }
    }

    fn input<B: InputBackend>(&mut self, event: InputEvent<B>) {
        let serial = SERIAL_COUNTER.next_serial();
        let pointer = self.seat.get_pointer().unwrap();
        use smithay::backend::input::{
            GestureBeginEvent, GestureEndEvent, GesturePinchUpdateEvent, GestureSwipeUpdateEvent,
        };
        use smithay::{backend::input::TouchEvent, input::touch};
        let touch = self.seat.get_touch().unwrap();
        let screen = self.output.current_mode().unwrap().size;
        match event {
            InputEvent::Keyboard { event } => {
                let mut action = None;
                self.seat.get_keyboard().unwrap().input::<(), _>(
                    self,
                    event.key_code(),
                    event.state(),
                    serial,
                    event.time_msec(),
                    |state, mods, key| {
                        if state.lock.is_some() {
                            return FilterResult::Forward;
                        }
                        let pressed = event.state() == smithay::backend::input::KeyState::Pressed;
                        action =
                            state
                                .controls
                                .key(key.modified_sym(), pressed, mods.logo, mods.alt);
                        if pressed && action.is_some() {
                            state.controls.swallowed.insert(event.key_code());
                            return FilterResult::Intercept(());
                        }
                        if !pressed && state.controls.swallowed.remove(&event.key_code()) {
                            return FilterResult::Intercept(());
                        }
                        FilterResult::Forward
                    },
                );
                if let Some(action) = action {
                    self.action(action);
                }
            }
            InputEvent::PointerAxis { event } => {
                use smithay::backend::input::{Axis, PointerAxisEvent};
                let mut frame = smithay::input::pointer::AxisFrame::new(event.time_msec())
                    .source(event.source());
                for axis in [Axis::Horizontal, Axis::Vertical] {
                    if let Some(n) = event
                        .amount(axis)
                        .or_else(|| event.amount_v120(axis).map(|v| v / 8.))
                    {
                        frame = if n == 0. {
                            frame.stop(axis)
                        } else {
                            frame.value(axis, n)
                        };
                    }
                }
                pointer.axis(self, frame);
                pointer.frame(self);
            }
            InputEvent::TouchDown { event } => {
                let location = event.position_transformed((screen.w, screen.h).into());
                if self.lock.is_none()
                    && self.edition.as_deref() == Some("gin")
                    && location.y > f64::from(screen.h - 16)
                {
                    self.controls.edge = Some((event.slot(), location.y));
                }
                touch.down(
                    self,
                    self.target_at(location),
                    &touch::DownEvent {
                        slot: event.slot(),
                        location,
                        serial,
                        time: event.time_msec(),
                    },
                );
            }
            InputEvent::TouchMotion { event } => {
                let location = event.position_transformed((screen.w, screen.h).into());
                if self
                    .controls
                    .edge
                    .is_some_and(|(slot, start)| slot == event.slot() && start - location.y > 100.)
                {
                    self.controls.edge = None;
                    touch.cancel(self);
                    self.action(controls::Action::Launcher);
                } else {
                    touch.motion(
                        self,
                        self.target_at(location),
                        &touch::MotionEvent {
                            slot: event.slot(),
                            location,
                            time: event.time_msec(),
                        },
                    );
                }
            }
            InputEvent::TouchUp { event } => {
                self.controls.edge = None;
                touch.up(
                    self,
                    &touch::UpEvent {
                        slot: event.slot(),
                        serial,
                        time: event.time_msec(),
                    },
                );
            }
            InputEvent::TouchFrame { .. } => touch.frame(self),
            InputEvent::TouchCancel { .. } => {
                self.controls.edge = None;
                touch.cancel(self);
            }
            InputEvent::GestureSwipeBegin { event } => self.controls.begin(event.fingers()),
            InputEvent::GestureSwipeUpdate { event } => {
                self.controls.dx += event.delta_x();
                self.controls.dy += event.delta_y();
            }
            InputEvent::GestureSwipeEnd { event } => {
                if let Some(action) = self.controls.end(event.cancelled()) {
                    self.action(action);
                }
            }
            InputEvent::GesturePinchBegin { event } => self.controls.begin(event.fingers()),
            InputEvent::GesturePinchUpdate { event } => self.controls.pinch = event.scale(),
            InputEvent::GesturePinchEnd { event } => {
                if let Some(action) = self.controls.end(event.cancelled()) {
                    self.action(action);
                }
            }
            InputEvent::PointerMotionAbsolute { event } => {
                let mode = self.output.current_mode().unwrap();
                let location = event.position_transformed((mode.size.w, mode.size.h).into());
                self.motion(location, event.time_msec());
            }
            InputEvent::PointerMotion { event } => {
                let mut p = pointer.current_location() + event.delta();
                let mode = self.output.current_mode().unwrap();
                p.x = p.x.clamp(0., f64::from(mode.size.w - 1));
                p.y = p.y.clamp(0., f64::from(mode.size.h - 1));
                self.motion(p, event.time_msec());
            }
            InputEvent::PointerButton { event } => {
                let p = pointer.current_location();
                const BTN_LEFT: u32 = 0x110;
                if event.button_code() == BTN_LEFT
                    && event.state() == ButtonState::Released
                    && self.drag.take().is_some()
                {
                    let size = self.output.current_mode().unwrap().size;
                    if let Some(zone) = controls::Zone::at(p.x, p.y, size.w, size.h) {
                        self.action(controls::Action::Snap(zone));
                    }
                    return;
                }
                if event.state() == ButtonState::Pressed
                    && self
                        .desktop
                        .surface_at(p.x as u32, p.y as u32)
                        .is_some_and(|(id, _)| Some(id) == pointer.current_focus().as_ref())
                    && self.desktop.focus_at(p.x as u32, p.y as u32).is_some()
                {
                    self.sync_focus();
                    if event.button_code() == BTN_LEFT
                        && self.seat.get_keyboard().unwrap().modifier_state().alt
                    {
                        self.drag = self
                            .desktop
                            .surfaces()
                            .last()
                            .map(|(id, r)| (id.clone(), p.x - r.x as f64, p.y - r.y as f64));
                        return;
                    }
                }
                pointer.button(
                    self,
                    &ButtonEvent {
                        button: event.button_code(),
                        state: event.state(),
                        serial,
                        time: event.time_msec(),
                    },
                );
                pointer.frame(self);
            }
            _ => {}
        }
    }

    fn target_at(
        &self,
        location: smithay::utils::Point<f64, smithay::utils::Logical>,
    ) -> Option<(
        smithay::reexports::wayland_server::protocol::wl_surface::WlSurface,
        smithay::utils::Point<f64, smithay::utils::Logical>,
    )> {
        self.scene()
            .iter()
            .find(|(_, r)| r.contains(location.x as u32, location.y as u32))
            .map(|(id, r)| (id.clone(), (r.x as f64, r.y as f64).into()))
    }

    fn motion(&mut self, location: smithay::utils::Point<f64, smithay::utils::Logical>, time: u32) {
        let serial = SERIAL_COUNTER.next_serial();
        let pointer = self.seat.get_pointer().unwrap();
        if let Some((id, dx, dy)) = &self.drag {
            self.desktop.move_surface(
                id,
                (location.x - dx).round() as i64,
                (location.y - dy).round() as i64,
            );
        }
        let target = self.target_at(location);
        pointer.motion(
            self,
            target,
            &MotionEvent {
                location,
                serial,
                time,
            },
        );
        pointer.frame(self);
    }

    fn paint(&self, graphics: &mut WinitGraphicsBackend<GlesRenderer>) -> Result<()> {
        let size = graphics.window_size();
        if size.w <= 0 || size.h <= 0 {
            return Ok(());
        }
        let damage = [Rectangle::from_size(size)];
        {
            let (renderer, mut target) = graphics.bind()?;
            let _sync = self.draw(renderer, &mut target, size, Transform::Flipped180)?;
        }
        graphics.submit(Some(&damage))?;
        Ok(())
    }

    fn draw(
        &self,
        renderer: &mut GlesRenderer,
        target: &mut GlesTarget<'_>,
        size: smithay::utils::Size<i32, smithay::utils::Physical>,
        transform: Transform,
    ) -> Result<SyncPoint> {
        let damage = [Rectangle::from_size(size)];
        let mut frame = renderer.render(target, size, transform)?;
        frame.clear(Color32F::new(0.067, 0.149, 0.224, 1.), &damage)?;
        let mut sync = frame.finish()?;
        for (surface, rect) in self.scene().iter().rev() {
            let loc = (rect.x as i32, rect.y as i32);
            let region = Rectangle::new(
                loc.into(),
                (rect.size.width.get() as i32, rect.size.height.get() as i32).into(),
            );
            let elements = render_elements_from_surface_tree::<
                _,
                WaylandSurfaceRenderElement<GlesRenderer>,
            >(renderer, surface, loc, 1., 1., Kind::Unspecified);
            let top = self.desktop.surfaces().iter().any(|(id, _)| id == surface);
            let effects = self
                .programs
                .as_ref()
                .zip(self.effects)
                .filter(|_| self.lock.is_none());
            if !top && let Some((programs, params)) = effects {
                let mut src = region;
                if transform == Transform::Flipped180 {
                    src.loc.y = size.h - src.loc.y - src.size.h;
                }
                if let Some(clipped) = damage[0].intersection(src)
                    && let Err(error) = programs.backdrop(renderer, target, clipped, params)
                {
                    if env::var("ROBIN_TEST_BLUR").as_deref() == Ok("1") {
                        return Err(error);
                    }
                    eprintln!("backdrop unavailable: {error}");
                }
            }
            let mut frame = renderer.render(target, size, transform)?;
            if top && let Some((programs, params)) = effects {
                programs.decorate(&mut frame, region, params)?;
            }
            draw_render_elements(&mut frame, 1., &elements, &damage)?;
            sync = frame.finish()?;
        }
        if transform == Transform::Normal {
            let p = self.seat.get_pointer().unwrap().current_location();
            let mut cursor = renderer.render(target, size, transform)?;
            for row in 0..18 {
                let w = if row < 13 { 1 + row * 3 / 4 } else { 18 - row };
                let dst = Rectangle::new(
                    (p.x as i32 + row / 4, p.y as i32 + row).into(),
                    (w + 2, 1).into(),
                );
                cursor.draw_solid(
                    dst,
                    &[Rectangle::from_size(dst.size)],
                    Color32F::new(0.02, 0.06, 0.1, 1.),
                )?;
                if row > 0 && row < 17 {
                    let inside = Rectangle::new((dst.loc.x + 1, dst.loc.y).into(), (w, 1).into());
                    cursor.draw_solid(
                        inside,
                        &[Rectangle::from_size(inside.size)],
                        Color32F::new(1., 1., 1., 1.),
                    )?;
                }
            }
            sync = cursor.finish()?;
        }
        Ok(sync)
    }
}
