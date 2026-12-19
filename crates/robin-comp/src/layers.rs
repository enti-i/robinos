// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
use crate::server::Server;
use robin_comp::{Rect, Size};
use smithay::{
    delegate_layer_shell,
    desktop::{LayerSurface as Mapped, layer_map_for_output},
    reexports::wayland_server::protocol::{wl_output::WlOutput, wl_surface::WlSurface},
    utils::SERIAL_COUNTER,
    wayland::shell::wlr_layer::{Layer, LayerSurface, WlrLayerShellHandler, WlrLayerShellState},
};

impl WlrLayerShellHandler for Server {
    fn shell_state(&mut self) -> &mut WlrLayerShellState {
        &mut self.layers
    }
    fn new_layer_surface(
        &mut self,
        surface: LayerSurface,
        _: Option<WlOutput>,
        _: Layer,
        namespace: String,
    ) {
        let mapped = Mapped::new(surface.clone(), namespace);
        if layer_map_for_output(&self.output)
            .map_layer(&mapped)
            .is_err()
        {
            surface.send_close();
        }
    }

    fn layer_destroyed(&mut self, surface: LayerSurface) {
        let mut map = layer_map_for_output(&self.output);
        let old = map
            .layers()
            .find(|l| l.layer_surface() == &surface)
            .cloned();
        if let Some(old) = old {
            map.unmap_layer(&old);
        }
        drop(map);
        self.sync_focus();
    }
}
delegate_layer_shell!(Server);

impl Server {
    pub fn layer_commit(&mut self, surface: &WlSurface) -> bool {
        let mut map = layer_map_for_output(&self.output);
        let Some(layer) = map.layers().find(|l| l.wl_surface() == surface).cloned() else {
            return false;
        };
        map.arrange();
        layer.layer_surface().send_pending_configure();
        if self.lock.is_none()
            && layer.can_receive_keyboard_focus()
            && layer.bbox().size.w > 0
            && layer.layer() == Layer::Overlay
        {
            drop(map);
            self.seat.get_keyboard().unwrap().set_focus(
                self,
                Some(surface.clone()),
                SERIAL_COUNTER.next_serial(),
            );
        }
        true
    }

    /// The renderer and hit testing both consume front-to-back logical coordinates.
    pub fn scene(&self) -> Vec<(WlSurface, Rect)> {
        if let Some(lock) = &self.lock {
            let Some(s) = &lock.surface else {
                return Vec::new();
            };
            if !s.alive() {
                return Vec::new();
            }
            let mode = self.output.current_mode().unwrap();
            let size = Size::new(mode.size.w as u32, mode.size.h as u32).unwrap();
            return vec![(s.wl_surface().clone(), Rect { x: 0, y: 0, size })];
        }
        let map = layer_map_for_output(&self.output);
        let mut scene = Vec::new();
        for level in [Layer::Overlay, Layer::Top, Layer::Bottom, Layer::Background] {
            if level == Layer::Bottom {
                scene.extend(self.desktop.surfaces().iter().rev().cloned());
            }
            for layer in map.layers_on(level).rev() {
                let Some(g) = map.layer_geometry(layer) else {
                    continue;
                };
                let Some(size) = Size::new(g.size.w as u32, g.size.h as u32) else {
                    continue;
                };
                scene.push((
                    layer.wl_surface().clone(),
                    Rect {
                        x: g.loc.x.max(0) as u32,
                        y: g.loc.y.max(0) as u32,
                        size,
                    },
                ));
            }
        }
        scene
    }
}
