// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
use crate::server::Server;
use smithay::{desktop::layer_map_for_output, input::keyboard::Keysym};
use std::process::Command;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Action {
    Launcher,
    Previous,
    Next,
    Snap(Zone),
    Cycle,
}

#[derive(Default)]
pub struct Controls {
    tap: bool,
    pub swallowed: std::collections::HashSet<smithay::input::keyboard::Keycode>,
    pub edge: Option<(smithay::backend::input::TouchSlot, f64)>,
    pub fingers: u32,
    pub dx: f64,
    pub dy: f64,
    pub pinch: f64,
}

impl Controls {
    pub fn key(&mut self, key: Keysym, down: bool, logo: bool, alt: bool) -> Option<Action> {
        if matches!(key, Keysym::Super_L | Keysym::Super_R) {
            if down {
                self.tap = !alt;
                return None;
            }
            return std::mem::take(&mut self.tap).then_some(Action::Launcher);
        }
        self.tap = false;
        if !down {
            return None;
        }
        if alt && key == Keysym::Tab {
            return Some(Action::Cycle);
        }
        if !logo {
            return None;
        }
        match key {
            Keysym::Left => Some(Action::Snap(Zone::Left)),
            Keysym::Right => Some(Action::Snap(Zone::Right)),
            Keysym::Up => Some(Action::Snap(Zone::Full)),
            Keysym::Page_Up => Some(Action::Previous),
            Keysym::Page_Down => Some(Action::Next),
            _ => None,
        }
    }

    pub fn begin(&mut self, fingers: u32) {
        self.fingers = fingers;
        self.dx = 0.;
        self.dy = 0.;
        self.pinch = 1.;
    }

    pub fn end(&mut self, cancelled: bool) -> Option<Action> {
        let fingers = std::mem::take(&mut self.fingers);
        if cancelled {
            return None;
        }
        if fingers == 2 && self.pinch < 0.68 {
            return Some(Action::Launcher);
        }
        if fingers == 3 && self.dy < -90. && self.dy.abs() > self.dx.abs() * 1.5 {
            return Some(Action::Launcher);
        }
        if (3..=4).contains(&fingers) && self.dx.abs() > 90. && self.dx.abs() > self.dy.abs() * 1.5
        {
            return Some(if self.dx < 0. {
                Action::Next
            } else {
                Action::Previous
            });
        }
        None
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Zone {
    Left,
    Right,
    Full,
    Quarter(bool, bool),
}
impl Zone {
    pub fn at(x: f64, y: f64, w: i32, h: i32) -> Option<Self> {
        let right = x >= f64::from(w - 12);
        let bottom = y >= f64::from(h - 12);
        if x <= 12. || right {
            if y <= 12. || bottom {
                return Some(Self::Quarter(right, bottom));
            }
            return Some(if right { Self::Right } else { Self::Left });
        }
        (y <= 12.).then_some(Self::Full)
    }
    fn bounds(self, w: i32, h: i32) -> (i32, i32, i32, i32) {
        match self {
            Self::Left => (0, 0, w / 2, h),
            Self::Right => (w / 2, 0, w - w / 2, h),
            Self::Full => (0, 0, w, h),
            Self::Quarter(right, bottom) => {
                let x = if right { w / 2 } else { 0 };
                let y = if bottom { h / 2 } else { 0 };
                (
                    x,
                    y,
                    if right { w - x } else { w / 2 },
                    if bottom { h - y } else { h / 2 },
                )
            }
        }
    }
}

impl Server {
    pub fn action(&mut self, action: Action) {
        if self.lock.is_some() || self.soft_lock {
            return;
        }
        match action {
            Action::Launcher => {
                let map = layer_map_for_output(&self.output);
                if let Some(layer) = map.layers().find(|l| l.namespace() == "robin-launcher") {
                    layer.layer_surface().send_close();
                    return;
                }
                let Ok(exe) = std::env::current_exe() else {
                    return;
                };
                let mut cmd = Command::new(exe.with_file_name("robin-launcher"));
                cmd.env("WAYLAND_DISPLAY", &self.socket_name)
                    .env("GDK_BACKEND", "wayland")
                    .env("GSK_RENDERER", "cairo");
                if let Some(edition) = &self.edition {
                    cmd.arg(edition);
                }
                match cmd.spawn() {
                    Ok(mut child) => {
                        std::thread::spawn(move || {
                            let _ = child.wait();
                        });
                    }
                    Err(e) => eprintln!("launcher: {e}"),
                }
            }
            Action::Snap(zone) => {
                let Some(surface) = self.desktop.focused().cloned() else {
                    return;
                };
                let Some(top) = self
                    .shell
                    .toplevel_surfaces()
                    .iter()
                    .find(|t| t.wl_surface() == &surface)
                else {
                    return;
                };
                let area = layer_map_for_output(&self.output).non_exclusive_zone();
                let (x, y, w, h) = zone.bounds(area.size.w, area.size.h);
                if w < 1 || h < 1 {
                    return;
                }
                top.with_pending_state(|s| s.size = Some((w, h).into()));
                top.send_pending_configure();
                self.snap = Some((surface, (area.loc.x + x) as i64, (area.loc.y + y) as i64));
            }
            Action::Cycle => {
                self.desktop.cycle();
                self.sync_focus();
            }
            Action::Previous | Action::Next => {
                let offset = if action == Action::Next { 1 } else { 3 };
                let next = (self.workspace + offset) % 4;
                self.drag = None;
                self.snap = None;
                for (id, _) in self.desktop.surfaces() {
                    self.output.leave(id);
                }
                std::mem::swap(&mut self.desktop, &mut self.parked[self.workspace]);
                self.workspace = next;
                std::mem::swap(&mut self.desktop, &mut self.parked[next]);
                for (id, _) in self.desktop.surfaces() {
                    self.output.enter(id);
                }
                self.sync_focus();
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn tap_is_cancelled_by_a_chord() {
        let mut c = Controls::default();
        c.key(Keysym::Super_L, true, true, false);
        assert_eq!(
            c.key(Keysym::Super_L, false, false, false),
            Some(Action::Launcher)
        );
        c.key(Keysym::Super_L, true, true, false);
        assert_eq!(
            c.key(Keysym::Left, true, true, false),
            Some(Action::Snap(Zone::Left))
        );
        assert_eq!(c.key(Keysym::Super_L, false, false, false), None);
    }
    #[test]
    fn swipe_ignores_noise_and_cancellation() {
        let mut c = Controls::default();
        for (fingers, dx, dy, cancelled, expected) in [
            (3, 30., 0., false, None),
            (3, 150., 0., true, None),
            (2, -160., 0., false, None),
            (4, -140., 30., false, Some(Action::Next)),
            (3, 120., 10., false, Some(Action::Previous)),
            (3, 20., -150., false, Some(Action::Launcher)),
            (3, 100., 100., false, None),
        ] {
            c.begin(fingers);
            c.dx = dx;
            c.dy = dy;
            assert_eq!(c.end(cancelled), expected);
            assert_eq!(c.end(false), None);
        }
    }
    #[test]
    fn odd_sizes_have_no_seams() {
        let (w, h) = (1025, 769);
        assert_eq!(Zone::Left.bounds(w, h), (0, 0, 512, 769));
        assert_eq!(Zone::Right.bounds(w, h), (512, 0, 513, 769));
        assert_eq!(
            Zone::at(1024., 768., w, h).unwrap().bounds(w, h),
            (512, 384, 513, 385)
        );
        assert_eq!(Zone::at(500., 300., w, h), None);
    }
}
