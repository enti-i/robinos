// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
//! One JSON line per request. Slow or disconnected clients cannot stall frame dispatch.
use robin_comp::Desktop;
use robin_ipc::Effects;
use serde_json::{Value, json};
use smithay::reexports::wayland_server::{ListeningSocket, protocol::wl_surface::WlSurface};
use std::{
    io::{self, Read, Write},
    os::unix::net::UnixStream,
    time::{Duration, Instant},
};

pub struct Control {
    socket: ListeningSocket,
    peers: Vec<Request>,
    pub effects: Option<Effects>,
    pub edition: Option<String>,
}

struct Request {
    stream: UnixStream,
    data: Vec<u8>,
    deadline: Instant,
    sending: bool,
}

impl Control {
    pub fn bind() -> super::Result<Self> {
        Ok(Self {
            socket: ListeningSocket::bind("robin-comp.sock")?,
            peers: Vec::new(),
            effects: None,
            edition: None,
        })
    }

    pub fn poll(
        &mut self,
        desktop: &Desktop<WlSurface>,
        locked: bool,
        soft_lock: &mut bool,
    ) -> io::Result<()> {
        while self.peers.len() < 16 {
            let Some(stream) = self.socket.accept()? else {
                break;
            };
            stream.set_nonblocking(true)?;
            self.peers.push(Request {
                stream,
                data: Vec::new(),
                deadline: Instant::now() + Duration::from_secs(2),
                sending: false,
            });
        }
        self.peers.retain_mut(|peer| {
            Instant::now() < peer.deadline
                && match peer.advance(
                    desktop,
                    &mut self.effects,
                    locked,
                    &mut self.edition,
                    soft_lock,
                ) {
                    Ok(pending) => pending,
                    Err(err) => err.kind() == io::ErrorKind::WouldBlock,
                }
        });
        Ok(())
    }
}

impl Request {
    fn advance(
        &mut self,
        desktop: &Desktop<WlSurface>,
        effects: &mut Option<Effects>,
        locked: bool,
        edition: &mut Option<String>,
        soft_lock: &mut bool,
    ) -> io::Result<bool> {
        if !self.sending {
            let mut chunk = [0; 512];
            let n = self.stream.read(&mut chunk)?;
            if n == 0 {
                return Ok(false);
            }
            self.data.extend_from_slice(&chunk[..n]);
            if self.data.len() > 4096 {
                return Ok(false);
            }
            if !self.data.contains(&b'\n') {
                return Ok(true);
            }
            let request = serde_json::from_slice::<Value>(&self.data).unwrap_or_default();
            let reply = if locked {
                json!({"error":"locked"})
            } else if request["command"] == "list-windows" {
                Value::Array(
                    desktop
                        .surfaces()
                        .iter()
                        .map(|(key, r)| {
                            json!({
                                "x":r.x,"y":r.y,"width":r.size.width,"height":r.size.height,
                                "focused":desktop.focused()==Some(key)
                            })
                        })
                        .collect(),
                )
            } else {
                match request["command"].as_str() {
                    Some("set-theme") => {
                        match serde_json::from_value::<Effects>(request["effects"].clone()) {
                            Ok(e) if e.valid() => {
                                *effects = Some(e);
                                if let Some(name @ ("min" | "win" | "gin")) =
                                    request["edition"].as_str()
                                {
                                    *edition = Some(name.into());
                                }
                                json!({"ok":true})
                            }
                            _ => json!({"error":"invalid effects"}),
                        }
                    }
                    Some("lock") => {
                        *soft_lock = true;
                        json!({"ok":true})
                    }
                    Some("unlock") => {
                        *soft_lock = false;
                        json!({"ok":true})
                    }
                    Some("get-theme") => json!({"effects":effects}),
                    _ => json!({"error":"unsupported command"}),
                }
            };
            self.data = serde_json::to_vec(&reply)?;
            self.data.push(b'\n');
            self.sending = true;
        }
        let sent = self.stream.write(&self.data)?;
        self.data.drain(..sent);
        Ok(sent > 0 && !self.data.is_empty())
    }
}
