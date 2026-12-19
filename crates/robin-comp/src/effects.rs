// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
use super::Result;
use robin_ipc::Effects;
use smithay::{
    backend::{
        allocator::Fourcc,
        renderer::{
            Bind, Blit, Frame, Offscreen, Renderer, TextureFilter,
            gles::{
                GlesFrame, GlesPixelProgram, GlesRenderer, GlesTarget, GlesTexProgram, GlesTexture,
                Uniform, UniformName, UniformType,
            },
        },
    },
    utils::{Physical, Rectangle, Transform},
};

type Region = Rectangle<i32, Physical>;

pub struct Programs {
    rounded: GlesTexProgram,
    shadow: GlesPixelProgram,
    blur: GlesTexProgram,
    pub software: bool,
}

impl Programs {
    pub fn new(renderer: &mut GlesRenderer, software: bool) -> Result<Self> {
        let scalar = |name| UniformName::new(name, UniformType::_1f);
        let pair = |name| UniformName::new(name, UniformType::_2f);
        let rounded = renderer.compile_custom_texture_shader(
            include_str!("shaders/rounded.frag"),
            &[pair("extent"), scalar("radius"), scalar("exponent")],
        )?;
        let shadow = renderer.compile_custom_pixel_shader(
            include_str!("shaders/shadow.frag"),
            &[scalar("spread"), scalar("radius")],
        )?;
        let blur = renderer.compile_custom_texture_shader(
            include_str!("shaders/kawase.frag"),
            &[pair("stepSize"), scalar("up")],
        )?;
        Ok(Self {
            rounded,
            shadow,
            blur,
            software,
        })
    }

    pub fn decorate(
        &self,
        frame: &mut GlesFrame<'_, '_>,
        region: Region,
        params: Effects,
    ) -> Result<()> {
        let (w, h) = (region.size.w, region.size.h);
        let radius = f32::from(params.radius).min(w.min(h) as f32 * 0.5);
        let spread = i32::from(params.shadow);
        if spread > 0 {
            let dim = (w + 2 * spread, h + 2 * spread);
            let dst = Region::new(
                (region.loc.x - spread, region.loc.y - spread + spread / 4).into(),
                dim.into(),
            );
            frame.render_pixel_shader_to(
                &self.shadow,
                Rectangle::from_size((dim.0 as f64, dim.1 as f64).into()),
                dst,
                dim.into(),
                None,
                1.,
                &[
                    Uniform::new("spread", spread as f32),
                    Uniform::new("radius", radius),
                ],
            )?;
        }
        if radius > 0. {
            frame.override_default_tex_program(
                self.rounded.clone(),
                vec![
                    Uniform::new("extent", (w as f32, h as f32)),
                    Uniform::new("radius", radius),
                    Uniform::new("exponent", if params.squircle { 4.5f32 } else { 2.0f32 }),
                ],
            );
        }
        Ok(())
    }

    pub fn backdrop(
        &self,
        renderer: &mut GlesRenderer,
        target: &mut GlesTarget<'_>,
        region: Region,
        params: Effects,
    ) -> Result<()> {
        if self.software || params.blur_passes == 0 || params.blur_radius == 0 {
            return Ok(());
        }
        let full = region.size;
        let mut texture: GlesTexture =
            renderer.create_buffer(Fourcc::Abgr8888, (full.w, full.h).into())?;
        {
            let mut dest = renderer.bind(&mut texture)?;
            renderer.blit(
                target,
                &mut dest,
                region,
                Region::from_size(full),
                TextureFilter::Linear,
            )?;
        }
        let levels = params.blur_passes.min(4);
        let mut previous = full;
        for i in 0..2 * levels {
            let up = i >= levels;
            let shift = if up { 2 * levels - i - 1 } else { i + 1 };
            let next = smithay::utils::Size::<i32, Physical>::from((
                (full.w >> shift).max(1),
                (full.h >> shift).max(1),
            ));
            let mut out: GlesTexture =
                renderer.create_buffer(Fourcc::Abgr8888, (next.w, next.h).into())?;
            let step = f32::from(params.blur_radius) / f32::from(1u16 << levels) * 0.5;
            {
                let mut fb = renderer.bind(&mut out)?;
                let mut frame = renderer.render(&mut fb, next, Transform::Normal)?;
                let dst = Region::from_size(next);
                frame.render_texture_from_to(
                    &texture,
                    Rectangle::from_size((previous.w as f64, previous.h as f64).into()),
                    dst,
                    &[dst],
                    &[dst],
                    Transform::Normal,
                    1.,
                    Some(&self.blur),
                    &[
                        Uniform::new(
                            "stepSize",
                            (step / previous.w as f32, step / previous.h as f32),
                        ),
                        Uniform::new("up", if up { 1f32 } else { 0f32 }),
                    ],
                )?;
                let _sync = frame.finish()?;
            }
            texture = out;
            previous = next;
        }
        let source = renderer.bind(&mut texture)?;
        renderer.blit(
            &source,
            target,
            Region::from_size(full),
            region,
            TextureFilter::Linear,
        )?;
        Ok(())
    }
}
