// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
use serde::{Deserialize, Serialize};

#[derive(Serialize, Deserialize, Debug, Clone, Copy)]
#[serde(deny_unknown_fields)]
pub struct Effects {
    pub squircle: bool,
    pub radius: u8,
    pub shadow: u8,
    pub blur_radius: u8,
    pub blur_passes: u8,
}

impl Effects {
    pub fn valid(&self) -> bool {
        self.radius <= 64 && self.shadow <= 64 && self.blur_radius <= 64 && self.blur_passes <= 8
    }
}
