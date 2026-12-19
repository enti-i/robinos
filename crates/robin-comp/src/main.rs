// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
mod ipc;
mod layers;
mod server;

use server::{Peer, Server};
use smithay::{
    backend::{
        input::{
            AbsolutePositionEvent, ButtonState, Event, InputEvent, KeyboardKeyEvent,
            PointerButtonEvent,
        },
        renderer::{
            Color32F, Frame, Renderer,
            element::{
                Kind,
                surface::{WaylandSurfaceRenderElement, render_elements_from_surface_tree},
            },
            gles::GlesRenderer,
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
    let args: Vec<_> = env::args().skip(1).collect();
    let graphical = match args.as_slice() {
        [] => env::var_os("WAYLAND_DISPLAY").is_some() || env::var_os("DISPLAY").is_some(),
        [flag, name] if flag == "--backend" && name == "headless" => false,
        [flag, name] if flag == "--backend" && name == "winit" => true,
        _ => return Err("usage: robin-comp [--backend headless|winit]".into()),
    };
    let mut graphics = if graphical {
        Some(nested::init::<GlesRenderer>()?)
    } else {
        None
    };
    if let Some((backend, _)) = &graphics {
        backend.window().set_title("ro.bin");
    }
    let (w, h) = graphics
        .as_ref()
        .map(|(g, _)| g.window_size().into())
        .unwrap_or((1280, 720));
    let mut display = Display::<Server>::new()?;
    let mut state = Server::new(&display.handle(), w, h)?;
    let socket = ListeningSocket::bind_auto("wayland", 1..64)?;
    let mut ipc = ipc::Control::bind()?;
    println!(
        "WAYLAND_DISPLAY={}",
        socket.socket_name().unwrap().to_string_lossy()
    );
    let start = Instant::now();
    loop {
        let tick = Instant::now();
        if let Some((_, events)) = &mut graphics {
            let mut closed = false;
            let status = events.dispatch_new_events(|event| match event {
                WinitEvent::CloseRequested => closed = true,
                event => state.input(event),
            });
            if closed || matches!(status, PumpStatus::Exit(_)) {
                break;
            }
        }
        while let Some(stream) = socket.accept()? {
            display
                .handle()
                .insert_client(stream, Arc::new(Peer::default()))?;
        }
        display.dispatch_clients(&mut state)?;
        ipc.poll(&state.desktop)?;
        if let Some((graphics, _)) = &mut graphics {
            state.paint(graphics)?;
        }
        state.frames(start.elapsed().as_millis() as u32);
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

    fn input(&mut self, event: WinitEvent) {
        let serial = SERIAL_COUNTER.next_serial();
        let pointer = self.seat.get_pointer().unwrap();
        match event {
            WinitEvent::Focus(false) => self.drag = None,
            WinitEvent::Resized { size, .. } => self.resize(size.w, size.h),
            WinitEvent::Input(InputEvent::Keyboard { event }) => {
                self.seat.get_keyboard().unwrap().input::<(), _>(
                    self,
                    event.key_code(),
                    event.state(),
                    serial,
                    event.time_msec(),
                    |_, _, _| FilterResult::Forward,
                );
            }
            WinitEvent::Input(InputEvent::PointerMotionAbsolute { event }) => {
                let mode = self.output.current_mode().unwrap();
                let location = event.position_transformed((mode.size.w, mode.size.h).into());
                if let Some((id, dx, dy)) = &self.drag {
                    self.desktop.move_surface(
                        id,
                        (location.x - dx).round() as i64,
                        (location.y - dy).round() as i64,
                    );
                }
                let target = self
                    .scene()
                    .iter()
                    .find(|(_, r)| r.contains(location.x as u32, location.y as u32))
                    .map(|(id, r)| (id.clone(), (r.x as f64, r.y as f64).into()));
                pointer.motion(
                    self,
                    target,
                    &MotionEvent {
                        location,
                        serial,
                        time: event.time_msec(),
                    },
                );
                pointer.frame(self);
            }
            WinitEvent::Input(InputEvent::PointerButton { event }) => {
                let p = pointer.current_location();
                const BTN_LEFT: u32 = 0x110;
                if event.button_code() == BTN_LEFT
                    && event.state() == ButtonState::Released
                    && self.drag.take().is_some()
                {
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

    fn paint(&self, graphics: &mut WinitGraphicsBackend<GlesRenderer>) -> Result<()> {
        let size = graphics.window_size();
        if size.w <= 0 || size.h <= 0 {
            return Ok(());
        }
        let damage = [Rectangle::from_size(size)];
        {
            let (renderer, mut target) = graphics.bind()?;
            let mut elements: Vec<WaylandSurfaceRenderElement<GlesRenderer>> = Vec::new();
            for (surface, rect) in &self.scene() {
                elements.extend(render_elements_from_surface_tree::<
                    _,
                    WaylandSurfaceRenderElement<GlesRenderer>,
                >(
                    renderer,
                    surface,
                    (rect.x as i32, rect.y as i32),
                    1.0,
                    1.0,
                    Kind::Unspecified,
                ));
            }
            let mut frame = renderer.render(&mut target, size, Transform::Flipped180)?;
            frame.clear(Color32F::new(0.067, 0.149, 0.224, 1.), &damage)?;
            draw_render_elements(&mut frame, 1., &elements, &damage)?;
            let _sync = frame.finish()?;
        }
        graphics.submit(Some(&damage))?;
        Ok(())
    }
}
