// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
//! Floating layout in output-local logical pixels, ordered back to front.

use std::num::NonZeroU32;

/// Command line options for the compositor binary.
#[derive(Debug, Default, PartialEq, Eq)]
pub struct Options {
    pub backend: Option<String>,
    pub client: Option<String>,
}

/// Parses `--backend <name>` and `--client <program>` in any order.
pub fn parse_args<I: IntoIterator<Item = String>>(args: I) -> Result<Options, String> {
    let mut options = Options::default();
    let mut iter = args.into_iter();
    while let Some(arg) = iter.next() {
        match arg.as_str() {
            "--backend" => {
                let value = iter.next().ok_or("--backend needs a value")?;
                if !matches!(value.as_str(), "winit" | "headless" | "drm") {
                    return Err(format!("unknown backend: {value}"));
                }
                options.backend = Some(value);
            }
            "--client" => {
                let value = iter.next().ok_or("--client needs a program")?;
                if value.is_empty() {
                    return Err("--client needs a program".into());
                }
                options.client = Some(value);
            }
            _ => return Err(format!("unexpected argument: {arg}")),
        }
    }
    Ok(options)
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Size {
    pub width: NonZeroU32,
    pub height: NonZeroU32,
}

impl Size {
    pub fn new(width: u32, height: u32) -> Option<Self> {
        Some(Self {
            width: width.try_into().ok()?,
            height: height.try_into().ok()?,
        })
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Rect {
    pub x: u32,
    pub y: u32,
    pub size: Size,
}

impl Rect {
    fn fit(output: Size, size: Size, x: i64, y: i64) -> Self {
        let width = size.width.min(output.width);
        let height = size.height.min(output.height);
        Self {
            x: x.clamp(0, i64::from(output.width.get() - width.get())) as u32,
            y: y.clamp(0, i64::from(output.height.get() - height.get())) as u32,
            size: Size { width, height },
        }
    }

    pub fn contains(self, x: u32, y: u32) -> bool {
        (self.x..self.x + self.size.width.get()).contains(&x)
            && (self.y..self.y + self.size.height.get()).contains(&y)
    }
}

pub struct Desktop<Id> {
    output: Size,
    stack: Vec<(Id, Rect)>,
}

impl<Id: Eq> Desktop<Id> {
    pub fn new(output: Size) -> Self {
        Self {
            output,
            stack: Vec::new(),
        }
    }

    pub fn surfaces(&self) -> &[(Id, Rect)] {
        &self.stack
    }

    pub fn cycle(&mut self) {
        if self.stack.len() > 1 {
            self.stack.rotate_left(1);
        }
    }

    pub fn focused(&self) -> Option<&Id> {
        self.stack.last().map(|(id, _)| id)
    }

    pub fn map(&mut self, id: Id, size: Size, x: i64, y: i64) -> Option<Rect> {
        if self.stack.iter().any(|(key, _)| key == &id) {
            return None;
        }
        let rect = Rect::fit(self.output, size, x, y);
        self.stack.push((id, rect));
        Some(rect)
    }

    pub fn focus_at(&mut self, x: u32, y: u32) -> Option<&Id> {
        let index = self
            .stack
            .iter()
            .rposition(|(_, rect)| rect.contains(x, y))?;
        self.stack[index..].rotate_left(1);
        self.focused()
    }

    pub fn resize_output(&mut self, output: Size) {
        self.output = output;
        for (_, rect) in &mut self.stack {
            *rect = Rect::fit(output, rect.size, rect.x.into(), rect.y.into());
        }
    }

    pub fn resize_surface(&mut self, id: &Id, size: Size) -> Option<Rect> {
        let (_, rect) = self.stack.iter_mut().find(|(key, _)| key == id)?;
        *rect = Rect::fit(self.output, size, rect.x.into(), rect.y.into());
        Some(*rect)
    }

    pub fn surface_at(&self, x: u32, y: u32) -> Option<&(Id, Rect)> {
        self.stack
            .iter()
            .rev()
            .find(|(_, rect)| rect.contains(x, y))
    }

    pub fn move_surface(&mut self, id: &Id, x: i64, y: i64) -> Option<Rect> {
        let (_, rect) = self.stack.iter_mut().find(|(key, _)| key == id)?;
        *rect = Rect::fit(self.output, rect.size, x, y);
        Some(*rect)
    }

    pub fn unmap(&mut self, id: &Id) -> Option<Rect> {
        let index = self.stack.iter().position(|(key, _)| key == id)?;
        Some(self.stack.remove(index).1)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn overlapping_surfaces_follow_focus_and_restore_it_on_close() {
        let mut desktop = Desktop::new(Size::new(800, 600).unwrap());
        let size = Size::new(400, 300).unwrap();
        let a = desktop.map(1, size, 10, 20).unwrap();
        let b = desktop.map(2, size, 200, 150).unwrap();
        assert_eq!(desktop.focus_at(250, 200), Some(&2));
        assert_eq!(desktop.focus_at(10, 20), Some(&1));
        assert_eq!(desktop.surfaces(), &[(2, b), (1, a)]);
        assert_eq!(desktop.focus_at(250, 200), Some(&1));
        assert_eq!(desktop.focus_at(600, 450), None);
        assert_eq!(desktop.unmap(&1), Some(a));
        assert_eq!(desktop.focused(), Some(&2));
        desktop.unmap(&2);
        assert_eq!(desktop.focused(), None);
    }

    #[test]
    fn movement_clamps_both_edges_without_overflow() {
        let mut desktop = Desktop::new(Size::new(1280, 720).unwrap());
        let size = Size::new(640, 480).unwrap();
        assert_eq!(
            desktop.map(1, size, -10, 900),
            Some(Rect { x: 0, y: 240, size })
        );
        assert_eq!(
            desktop.move_surface(&1, i64::MAX, i64::MIN),
            Some(Rect { x: 640, y: 0, size })
        );
        assert_eq!(desktop.move_surface(&2, 0, 0), None);
    }

    #[test]
    fn invalid_and_duplicate_surfaces_do_not_change_layout() {
        assert!(Size::new(0, 1).is_none());
        let output = Size::new(320, 200).unwrap();
        let mut desktop = Desktop::new(output);
        let large = Size::new(u32::MAX, 500).unwrap();
        desktop.map(1, large, 100, 100).unwrap();
        assert_eq!(desktop.map(1, output, 0, 0), None);
        assert_eq!(
            desktop.surfaces(),
            &[(
                1,
                Rect {
                    x: 0,
                    y: 0,
                    size: output
                }
            )]
        );
        assert_eq!(desktop.focus_at(320, 199), None);
        assert_eq!(desktop.focus_at(319, 200), None);
    }

    #[test]
    fn arguments_are_parsed_strictly() {
        let none = parse_args(Vec::new()).unwrap();
        assert_eq!(none, Options::default());
        let both = parse_args(["--client", "robin-greeter", "--backend", "drm"].map(String::from))
            .unwrap();
        assert_eq!(both.backend.as_deref(), Some("drm"));
        assert_eq!(both.client.as_deref(), Some("robin-greeter"));
        assert!(parse_args(["--backend", "vulkan"].map(String::from)).is_err());
        assert!(parse_args(["--client"].map(String::from)).is_err());
        assert!(parse_args(["extra"].map(String::from)).is_err());
    }
}
