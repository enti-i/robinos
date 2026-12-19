// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
//! Single-output KMS backend. Device access and VT ownership belong to libseat.
use super::{Result, Server};
use smithay::{
    backend::{
        allocator::{
            Fourcc,
            dmabuf::Dmabuf,
            gbm::{GbmAllocator, GbmBufferFlags, GbmDevice},
        },
        drm::{DrmDevice, DrmDeviceFd, DrmEvent, GbmBufferedSurface},
        egl::{EGLContext, EGLDisplay},
        input::InputEvent,
        libinput::{LibinputInputBackend, LibinputSessionInterface},
        renderer::{Bind, gles::GlesRenderer},
        session::{Event, Session, libseat::LibSeatSession},
        udev::primary_gpu,
    },
    reexports::{
        calloop::EventLoop,
        drm::control::{Device, ModeTypeFlags, connector},
        input::Libinput,
        rustix::fs::OFlags,
    },
    utils::{DeviceFd, Transform},
};
use std::time::Duration;

type Swapchain = GbmBufferedSurface<GbmAllocator<DrmDeviceFd>, bool>;
enum Update {
    Session(Event),
    Flip(DrmEvent),
    Input(InputEvent<LibinputInputBackend>),
}

pub struct Direct {
    events: EventLoop<'static, Vec<Update>>,
    device: DrmDevice,
    input: Libinput,
    surface: Swapchain,
    pub renderer: GlesRenderer,
    pending: bool,
}

impl Direct {
    pub fn open() -> Result<Self> {
        let (mut session, notifier) = LibSeatSession::new()?;
        let path = primary_gpu(session.seat())?.ok_or("no DRM card on the active seat")?;
        let fd = session.open(
            &path,
            OFlags::RDWR | OFlags::CLOEXEC | OFlags::NONBLOCK | OFlags::NOCTTY,
        )?;
        let fd = DrmDeviceFd::new(DeviceFd::from(fd));
        let (mut device, drm_events) = DrmDevice::new(fd.clone(), false)?;
        let resources = device.resource_handles()?;
        let (connector, mode, crtc) = resources
            .connectors()
            .iter()
            .find_map(|&id| {
                let info = device.get_connector(id, true).ok()?;
                if info.state() != connector::State::Connected {
                    return None;
                }
                let mode = info
                    .modes()
                    .iter()
                    .find(|mode| mode.mode_type().contains(ModeTypeFlags::PREFERRED))
                    .or_else(|| info.modes().first())?;
                let crtc = info.encoders().iter().find_map(|&enc| {
                    let encoder = device.get_encoder(enc).ok()?;
                    encoder.crtc().or_else(|| {
                        resources
                            .filter_crtcs(encoder.possible_crtcs())
                            .first()
                            .copied()
                    })
                })?;
                Some((id, *mode, crtc))
            })
            .ok_or("no connected KMS output with a compatible CRTC")?;
        let gbm = GbmDevice::new(fd)?;
        // SAFETY: Smithay exclusively owns the EGL display and its GBM backing.
        let display = unsafe { EGLDisplay::new(gbm.clone())? };
        let context = EGLContext::new(&display)?;
        // SAFETY: the newly created context has no other current user.
        let renderer = unsafe { GlesRenderer::new(context)? };
        let allocator = GbmAllocator::new(gbm, GbmBufferFlags::RENDERING | GbmBufferFlags::SCANOUT);
        let formats = <GlesRenderer as Bind<Dmabuf>>::supported_formats(&renderer)
            .ok_or("no EGL buffer formats")?;
        let surface = GbmBufferedSurface::new(
            device.create_surface(crtc, mode, &[connector])?,
            allocator,
            &[Fourcc::Argb8888, Fourcc::Xrgb8888],
            formats,
        )?;
        let mut input = Libinput::new_with_udev(LibinputSessionInterface::from(session.clone()));
        input
            .udev_assign_seat(&session.seat())
            .map_err(|_| "libinput could not bind seat")?;
        let events = EventLoop::<Vec<Update>>::try_new()?;
        let h = events.handle();
        h.insert_source(notifier, |event, _, q| q.push(Update::Session(event)))
            .map_err(|e| e.error)?;
        h.insert_source(drm_events, |event, _, q| q.push(Update::Flip(event)))
            .map_err(|e| e.error)?;
        h.insert_source(LibinputInputBackend::new(input.clone()), |event, _, q| {
            q.push(Update::Input(event))
        })
        .map_err(|e| e.error)?;
        Ok(Self {
            events,
            device,
            input,
            surface,
            renderer,
            pending: false,
        })
    }

    pub fn size(&self) -> (i32, i32) {
        let (w, h) = self.surface.current_mode().size();
        (w.into(), h.into())
    }

    pub fn dispatch(&mut self, state: &mut Server) -> Result<()> {
        let mut changes = Vec::new();
        self.events.dispatch(Duration::ZERO, &mut changes)?;
        for change in changes {
            match change {
                Update::Session(Event::PauseSession) => {
                    self.input.suspend();
                    self.device.pause();
                    self.pending = false;
                }
                Update::Session(Event::ActivateSession) => {
                    self.device.activate(false)?;
                    self.surface.reset_buffers();
                    self.input.resume().map_err(|_| "libinput resume failed")?;
                }
                Update::Flip(DrmEvent::VBlank(crtc))
                    if crtc == self.surface.crtc() && self.pending =>
                {
                    if self.surface.frame_submitted()? == Some(true) {
                        state.confirm_lock();
                    }
                    self.pending = false;
                }
                Update::Flip(DrmEvent::Error(error)) => return Err(error.into()),
                Update::Input(event) if self.device.is_active() => state.input(event),
                _ => {}
            }
        }
        Ok(())
    }

    pub fn paint(&mut self, state: &Server) -> Result<bool> {
        if self.pending || !self.device.is_active() {
            return Ok(false);
        }
        let size = self.size().into();
        let (mut buffer, _) = self.surface.next_buffer()?;
        let mut target = self.renderer.bind(&mut buffer)?;
        let sync = state.draw(&mut self.renderer, &mut target, size, Transform::Normal)?;
        self.surface
            .queue_buffer(Some(sync), None, state.lock.is_some())?;
        self.pending = true;
        Ok(true)
    }
}
