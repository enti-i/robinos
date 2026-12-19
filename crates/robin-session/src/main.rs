// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
//! Starts the compositor and the shell components of an edition.
use robin_session::{load, plan};
use std::{
    env, fs,
    path::PathBuf,
    process::{Child, Command},
    thread,
    time::{Duration, Instant},
};

fn editions_root() -> PathBuf {
    env::var_os("ROBIN_EDITIONS")
        .map(PathBuf::from)
        .unwrap_or_else(|| {
            let installed = PathBuf::from("/usr/share/robin/editions");
            if installed.exists() {
                installed
            } else {
                PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../editions")
            }
        })
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let args: Vec<String> = env::args().skip(1).collect();
    let edition = args
        .iter()
        .find(|arg| !arg.starts_with("--"))
        .cloned()
        .or_else(|| fs::read_to_string("/etc/robin/edition").ok())
        .unwrap_or_else(|| "min".into())
        .trim()
        .to_string();
    let edition_config = load(&editions_root(), &edition).map_err(|e| format!("session: {e}"))?;
    let commands = plan(&edition, &edition_config.layout, &edition_config.components)
        .map_err(|e| format!("session: {e}"))?;
    if args.iter().any(|arg| arg == "--check") {
        println!(
            "ok: ro.{edition} ({} components)",
            edition_config.components.len()
        );
        return Ok(());
    }
    if args.iter().any(|arg| arg == "--plan") {
        let components: Vec<_> = commands
            .iter()
            .map(|c| serde_json::json!({"program": c.program, "args": c.args}))
            .collect();
        println!(
            "{}",
            serde_json::json!({"edition": edition, "components": components})
        );
        return Ok(());
    }
    let dir = env::current_exe()?
        .parent()
        .map(PathBuf::from)
        .unwrap_or_default();
    let backend = match env::var("ROBIN_COMP_BACKEND") {
        Ok(value) => value,
        Err(_) if env::var_os("WAYLAND_DISPLAY").is_some() || env::var_os("DISPLAY").is_some() => {
            "winit".into()
        }
        Err(_) => "drm".into(),
    };
    let mut compositor = Command::new(dir.join("robin-comp"))
        .args(["--backend", &backend])
        .env("XDG_CURRENT_DESKTOP", "robin")
        .env("XDG_SESSION_DESKTOP", format!("robin-{edition}"))
        .env("ROBIN_EDITION", &edition)
        .env("ROBIN_ICON_THEME", format!("robin-{edition}"))
        .stdout(std::process::Stdio::piped())
        .spawn()?;
    let runtime = env::var("XDG_RUNTIME_DIR")
        .map(PathBuf::from)
        .unwrap_or_else(|_| PathBuf::from("/tmp"));
    let socket = runtime.join("robin-comp.sock");
    let deadline = Instant::now() + Duration::from_secs(10);
    while !socket.exists() && Instant::now() < deadline {
        if let Ok(Some(status)) = compositor.try_wait() {
            return Err(format!("robin-comp exited before the socket was ready: {status}").into());
        }
        thread::sleep(Duration::from_millis(50));
    }
    let mut display = String::new();
    if let Some(stdout) = compositor.stdout.take() {
        use std::io::BufRead;
        let mut line = String::new();
        std::io::BufReader::new(stdout)
            .read_line(&mut line)
            .map_err(|e| format!("robin-comp output: {e}"))?;
        if let Some(value) = line.trim().strip_prefix("WAYLAND_DISPLAY=") {
            display = value.to_string();
        }
    }
    let mut children: Vec<Child> = Vec::new();
    for component in &commands {
        let mut command = Command::new(dir.join(&component.program));
        command
            .args(&component.args)
            .env("ROBIN_EDITION", &edition)
            .env("ROBIN_ICON_THEME", format!("robin-{edition}"));
        if !display.is_empty() {
            command
                .env("WAYLAND_DISPLAY", &display)
                .env("GDK_BACKEND", "wayland");
        }
        let spawned = command.spawn();
        match spawned {
            Ok(child) => children.push(child),
            Err(error) => eprintln!("{}: {error}", component.program),
        }
    }
    if env::var("ROBIN_SESSION_SYSTEMD").as_deref() == Ok("1") {
        let _ = Command::new("systemctl")
            .args(["--user", "start", "robin-session.target"])
            .status();
    }
    while let Ok(None) = compositor.try_wait() {
        thread::sleep(Duration::from_millis(250));
    }
    for child in &mut children {
        let _ = child.kill();
        let _ = child.wait();
    }
    let _ = compositor.wait();
    Ok(())
}
