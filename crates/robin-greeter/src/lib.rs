// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
//! Minimal greetd IPC client: authenticate a user and start the session.

use std::{
    io::{BufRead, BufReader, Write},
    os::unix::net::UnixStream,
    path::Path,
};

#[derive(Debug, PartialEq, Eq)]
pub enum Reply {
    Success,
    Message(String),
    AuthError(String),
    Error(String),
}

/// Parses one JSON line from greetd.
pub fn parse_reply(line: &str) -> Result<Reply, String> {
    let value: serde_json::Value =
        serde_json::from_str(line.trim()).map_err(|e| format!("invalid greetd reply: {e}"))?;
    match value["type"].as_str() {
        Some("success") => Ok(Reply::Success),
        Some("auth_message") => Ok(Reply::Message(
            value["auth_message"]
                .as_str()
                .unwrap_or_default()
                .to_string(),
        )),
        Some("error") => {
            let description = value["description"]
                .as_str()
                .unwrap_or_default()
                .to_string();
            if value["error_type"].as_str() == Some("auth_error") {
                Ok(Reply::AuthError(description))
            } else {
                Ok(Reply::Error(description))
            }
        }
        _ => Err("unexpected greetd reply".into()),
    }
}

fn write_request(stream: &mut UnixStream, request: &serde_json::Value) -> Result<(), String> {
    let mut line = request.to_string();
    line.push('\n');
    stream
        .write_all(line.as_bytes())
        .map_err(|e| format!("greetd write: {e}"))
}

/// Sends `create_session` and waits until authentication succeeds, fails or asks again.
pub fn create_session(
    socket: &Path,
    user: &str,
    password: &str,
    command: &[String],
) -> Result<(), String> {
    let mut stream = UnixStream::connect(socket).map_err(|e| format!("greetd socket: {e}"))?;
    let request = serde_json::json!({
        "type": "create_session",
        "username": user,
        "password": password,
        "command": command,
    });
    write_request(&mut stream, &request)?;
    let mut reader = BufReader::new(
        stream
            .try_clone()
            .map_err(|e| format!("greetd stream: {e}"))?,
    );
    loop {
        let mut line = String::new();
        if reader
            .read_line(&mut line)
            .map_err(|e| format!("greetd read: {e}"))?
            == 0
        {
            return Err("greetd closed the connection".into());
        }
        match parse_reply(&line)? {
            Reply::Success => return Ok(()),
            Reply::Message(_) => continue,
            Reply::AuthError(description) | Reply::Error(description) => {
                return Err(if description.is_empty() {
                    "greetd rejected the login".into()
                } else {
                    description
                });
            }
        }
    }
}

/// Sends `start_session`; greetd then replaces the greeter with the session.
pub fn start_session(socket: &Path, command: &[String], env: &[String]) -> Result<(), String> {
    let mut stream = UnixStream::connect(socket).map_err(|e| format!("greetd socket: {e}"))?;
    let request = serde_json::json!({
        "type": "start_session",
        "cmd": command,
        "env": env,
    });
    write_request(&mut stream, &request)?;
    let mut reader = BufReader::new(
        stream
            .try_clone()
            .map_err(|e| format!("greetd stream: {e}"))?,
    );
    let mut line = String::new();
    if reader
        .read_line(&mut line)
        .map_err(|e| format!("greetd read: {e}"))?
        == 0
    {
        return Err("greetd closed the connection".into());
    }
    match parse_reply(&line)? {
        Reply::Success => Ok(()),
        Reply::Message(message) | Reply::AuthError(message) | Reply::Error(message) => {
            Err(if message.is_empty() {
                "greetd could not start the session".into()
            } else {
                message
            })
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::{
        io::{BufRead, BufReader, Write},
        os::unix::net::UnixListener,
        thread,
    };

    fn socket_path(name: &str) -> std::path::PathBuf {
        let mut path = std::env::temp_dir();
        path.push(format!("robin-greeter-{name}-{}.sock", std::process::id()));
        let _ = std::fs::remove_file(&path);
        path
    }

    #[test]
    fn replies_are_classified() {
        assert_eq!(
            parse_reply(r#"{"type":"success"}"#).unwrap(),
            Reply::Success
        );
        assert_eq!(
            parse_reply(r#"{"type":"auth_message","auth_message":"Code:"}"#).unwrap(),
            Reply::Message("Code:".into())
        );
        assert_eq!(
            parse_reply(r#"{"type":"error","error_type":"auth_error","description":"denied"}"#)
                .unwrap(),
            Reply::AuthError("denied".into())
        );
        assert_eq!(
            parse_reply(r#"{"type":"error","error_type":"error","description":"boom"}"#).unwrap(),
            Reply::Error("boom".into())
        );
        assert!(parse_reply("not json").is_err());
        assert!(parse_reply(r#"{"type":"weird"}"#).is_err());
    }

    #[test]
    fn session_handshake_round_trip() {
        let path = socket_path("ok");
        let listener = UnixListener::bind(&path).unwrap();
        let server = thread::spawn(move || {
            let (stream, _) = listener.accept().unwrap();
            let mut reader = BufReader::new(stream.try_clone().unwrap());
            let mut writer = stream;
            let mut line = String::new();
            reader.read_line(&mut line).unwrap();
            let request: serde_json::Value = serde_json::from_str(&line).unwrap();
            assert_eq!(request["type"], "create_session");
            assert_eq!(request["username"], "ada");
            assert_eq!(request["command"][0], "robin-session");
            writer
                .write_all(b"{\"type\":\"auth_message\",\"auth_message\":\"...\"}\n")
                .unwrap();
            writer.write_all(b"{\"type\":\"success\"}\n").unwrap();
            let (stream, _) = listener.accept().unwrap();
            let mut reader = BufReader::new(stream.try_clone().unwrap());
            let mut writer = stream;
            let mut line = String::new();
            reader.read_line(&mut line).unwrap();
            let request: serde_json::Value = serde_json::from_str(&line).unwrap();
            assert_eq!(request["type"], "start_session");
            assert_eq!(request["env"][0], "XDG_SESSION_TYPE=wayland");
            writer.write_all(b"{\"type\":\"success\"}\n").unwrap();
        });
        create_session(
            &path,
            "ada",
            "pw",
            &["robin-session".to_string(), "min".to_string()],
        )
        .unwrap();
        start_session(
            &path,
            &["robin-session".to_string(), "min".to_string()],
            &["XDG_SESSION_TYPE=wayland".to_string()],
        )
        .unwrap();
        server.join().unwrap();
        let _ = std::fs::remove_file(&path);
    }

    #[test]
    fn authentication_errors_are_returned() {
        let path = socket_path("deny");
        let listener = UnixListener::bind(&path).unwrap();
        let server = thread::spawn(move || {
            let (stream, _) = listener.accept().unwrap();
            let mut reader = BufReader::new(stream.try_clone().unwrap());
            let mut writer = stream;
            let mut line = String::new();
            reader.read_line(&mut line).unwrap();
            writer
                .write_all(
                    b"{\"type\":\"error\",\"error_type\":\"auth_error\",\"description\":\"falsch\"}\n",
                )
                .unwrap();
        });
        let error = create_session(&path, "ada", "bad", &["true".to_string()]).unwrap_err();
        assert_eq!(error, "falsch");
        server.join().unwrap();
        let _ = std::fs::remove_file(&path);
        let missing = socket_path("missing");
        assert!(create_session(&missing, "ada", "bad", &[]).is_err());
    }
}
