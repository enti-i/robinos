// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
//! Directory listing, icon selection and file operations for robin-files.

use std::{
    fs, io,
    path::{Path, PathBuf},
};

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Entry {
    pub name: String,
    pub path: PathBuf,
    pub is_dir: bool,
    pub size: u64,
}

/// Icon name from the ro.bin icon theme for a directory entry.
pub fn icon_for(name: &str, is_dir: bool) -> &'static str {
    if is_dir {
        return "folder";
    }
    let extension = Path::new(name)
        .extension()
        .and_then(|ext| ext.to_str())
        .unwrap_or_default()
        .to_ascii_lowercase();
    match extension.as_str() {
        "txt" | "md" | "rst" | "log" | "toml" | "json" | "rs" | "py" | "sh" | "c" | "h"
        | "conf" | "ini" => "text",
        "png" | "jpg" | "jpeg" | "gif" | "webp" | "svg" | "bmp" => "image",
        "mp3" | "flac" | "ogg" | "wav" | "opus" | "m4a" => "audio",
        "mp4" | "mkv" | "webm" | "avi" | "mov" => "video",
        "pdf" => "pdf",
        "zip" | "tar" | "gz" | "xz" | "zst" | "7z" | "bz2" => "archive",
        "desktop" | "run" | "bin" | "appimage" => "executable",
        _ => "generic",
    }
}

/// Formats a byte count with binary units.
pub fn human_size(bytes: u64) -> String {
    const UNITS: [&str; 5] = ["B", "KiB", "MiB", "GiB", "TiB"];
    let mut value = bytes as f64;
    let mut unit = 0;
    while value >= 1024.0 && unit + 1 < UNITS.len() {
        value /= 1024.0;
        unit += 1;
    }
    if unit == 0 {
        format!("{bytes} B")
    } else {
        format!("{value:.1} {}", UNITS[unit])
    }
}

/// Sorts directories first, then case-insensitive by name.
pub fn sort_entries(mut entries: Vec<Entry>) -> Vec<Entry> {
    entries.sort_by(|a, b| {
        b.is_dir
            .cmp(&a.is_dir)
            .then_with(|| a.name.to_lowercase().cmp(&b.name.to_lowercase()))
            .then_with(|| a.name.cmp(&b.name))
    });
    entries
}

/// Reads and sorts one directory.
pub fn read_dir(path: &Path) -> io::Result<Vec<Entry>> {
    let mut entries = Vec::new();
    for item in fs::read_dir(path)? {
        let item = item?;
        let metadata = item.metadata();
        let is_dir = metadata.as_ref().is_ok_and(|meta| meta.is_dir());
        let size = if is_dir {
            0
        } else {
            metadata.as_ref().map(|meta| meta.len()).unwrap_or(0)
        };
        entries.push(Entry {
            name: item.file_name().to_string_lossy().into_owned(),
            path: item.path(),
            is_dir,
            size,
        });
    }
    Ok(sort_entries(entries))
}

/// Copies a file or a directory tree to `target`; existing targets are replaced.
pub fn copy_path(source: &Path, target: &Path) -> io::Result<()> {
    if target.exists() {
        return Err(io::Error::new(
            io::ErrorKind::AlreadyExists,
            "target exists",
        ));
    }
    if source.is_dir() {
        fs::create_dir_all(target)?;
        for item in fs::read_dir(source)? {
            let item = item?;
            copy_path(&item.path(), &target.join(item.file_name()))?;
        }
        Ok(())
    } else {
        fs::copy(source, target).map(|_| ())
    }
}

/// Moves a file or directory; falls back to copy and remove across file systems.
pub fn move_path(source: &Path, target: &Path) -> io::Result<()> {
    if target.exists() {
        return Err(io::Error::new(
            io::ErrorKind::AlreadyExists,
            "target exists",
        ));
    }
    match fs::rename(source, target) {
        Ok(()) => Ok(()),
        Err(error) if error.kind() == io::ErrorKind::CrossesDevices => {
            copy_path(source, target)?;
            if source.is_dir() {
                fs::remove_dir_all(source)
            } else {
                fs::remove_file(source)
            }
        }
        Err(error) => Err(error),
    }
}

/// Destination path for a pasted entry inside `directory`; appends a counter on conflict.
pub fn paste_target(source: &Path, directory: &Path) -> PathBuf {
    let name = source
        .file_name()
        .map(|n| n.to_string_lossy().into_owned())
        .unwrap_or_else(|| "datei".into());
    let candidate = directory.join(&name);
    if !candidate.exists() {
        return candidate;
    }
    let path = Path::new(&name);
    let stem = path
        .file_stem()
        .map(|s| s.to_string_lossy().into_owned())
        .unwrap_or_else(|| name.clone());
    let extension = path
        .extension()
        .map(|e| format!(".{}", e.to_string_lossy()))
        .unwrap_or_default();
    for counter in 2..1000 {
        let candidate = directory.join(format!("{stem} ({counter}){extension}"));
        if !candidate.exists() {
            return candidate;
        }
    }
    directory.join(&name)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn scratch(name: &str) -> PathBuf {
        let path = std::env::temp_dir().join(format!(
            "robin-files-{name}-{}-{}",
            std::process::id(),
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .map(|d| d.as_nanos())
                .unwrap_or(0)
        ));
        fs::create_dir_all(&path).unwrap();
        path
    }

    #[test]
    fn icons_and_sizes_cover_the_catalog() {
        assert_eq!(icon_for("Ordner", true), "folder");
        assert_eq!(icon_for("notiz.MD", false), "text");
        assert_eq!(icon_for("foto.jpeg", false), "image");
        assert_eq!(icon_for("lied.flac", false), "audio");
        assert_eq!(icon_for("film.mkv", false), "video");
        assert_eq!(icon_for("handbuch.pdf", false), "pdf");
        assert_eq!(icon_for("paket.tar.zst", false), "archive");
        assert_eq!(icon_for("start.desktop", false), "executable");
        assert_eq!(icon_for("unbekannt", false), "generic");
        assert_eq!(human_size(0), "0 B");
        assert_eq!(human_size(1023), "1023 B");
        assert_eq!(human_size(2048), "2.0 KiB");
        assert_eq!(human_size(5 * 1024 * 1024), "5.0 MiB");
    }

    #[test]
    fn listing_sorts_directories_first() {
        let root = scratch("list");
        fs::create_dir(root.join("Zeta")).unwrap();
        fs::create_dir(root.join("alpha")).unwrap();
        fs::write(root.join("b.txt"), "hallo").unwrap();
        fs::write(root.join("A.txt"), "x").unwrap();
        let names: Vec<_> = read_dir(&root)
            .unwrap()
            .into_iter()
            .map(|entry| entry.name)
            .collect();
        assert_eq!(names, ["alpha", "Zeta", "A.txt", "b.txt"]);
        assert!(read_dir(&root.join("missing")).is_err());
        fs::remove_dir_all(root).unwrap();
    }

    #[test]
    fn copy_move_and_conflict_names_work() {
        let root = scratch("ops");
        let source = root.join("quelle");
        fs::create_dir(&source).unwrap();
        fs::write(source.join("a.txt"), "eins").unwrap();
        let target = root.join("ziel");
        copy_path(&source, &target).unwrap();
        assert_eq!(fs::read_to_string(target.join("a.txt")).unwrap(), "eins");
        assert!(copy_path(&source, &target).is_err());
        let moved = root.join("verschoben");
        move_path(&source, &moved).unwrap();
        assert!(!source.exists());
        assert!(moved.join("a.txt").exists());
        let clash = root.join("a.txt");
        fs::write(&clash, "alt").unwrap();
        assert_eq!(
            paste_target(&moved.join("a.txt"), &root),
            root.join("a (2).txt")
        );
        assert_eq!(paste_target(&clash, &root), root.join("a (2).txt"));
        fs::remove_dir_all(root).unwrap();
    }
}
