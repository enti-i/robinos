// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
//! Session plan: validates an edition and lists the components it starts.

use serde::Deserialize;
use std::{collections::BTreeSet, path::Path};

/// Components the session is allowed to start.
pub const COMPONENTS: &[&str] = &[
    "robin-notify",
    "robin-panel",
    "robin-dock",
    "robin-quick",
    "robin-osd",
];

#[derive(Debug, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct Edition {
    pub layout: String,
    pub components: Vec<String>,
}

/// One process the session starts once the compositor socket is ready.
#[derive(Debug, PartialEq, Eq)]
pub struct Planned {
    pub program: String,
    pub args: Vec<String>,
}

/// Checks layout and component names for an edition.
pub fn validate(layout: &str, components: &[String]) -> Result<(), String> {
    if !matches!(layout, "top" | "bottom" | "pill") {
        return Err(format!("unknown layout: {layout}"));
    }
    let mut seen = BTreeSet::new();
    for name in components {
        if !COMPONENTS.contains(&name.as_str()) {
            return Err(format!("unknown component: {name}"));
        }
        if !seen.insert(name.as_str()) {
            return Err(format!("duplicate component: {name}"));
        }
    }
    if !components.iter().any(|name| name == "robin-panel") {
        return Err("edition must include robin-panel".into());
    }
    Ok(())
}

/// Loads and validates `editions/<name>/edition.toml`.
pub fn load(root: &Path, name: &str) -> Result<Edition, String> {
    if !matches!(name, "min" | "win" | "gin") {
        return Err(format!("unknown edition: {name}"));
    }
    let path = root.join(name).join("edition.toml");
    let text = std::fs::read_to_string(&path).map_err(|e| format!("{}: {e}", path.display()))?;
    let edition: Edition = toml::from_str(&text).map_err(|e| format!("{}: {e}", path.display()))?;
    validate(&edition.layout, &edition.components)?;
    Ok(edition)
}

/// Turns an edition into the component commands; every component gets the edition name.
pub fn plan(edition: &str, layout: &str, components: &[String]) -> Result<Vec<Planned>, String> {
    if !matches!(edition, "min" | "win" | "gin") {
        return Err(format!("unknown edition: {edition}"));
    }
    validate(layout, components)?;
    Ok(components
        .iter()
        .map(|name| Planned {
            program: name.clone(),
            args: vec![edition.to_string()],
        })
        .collect())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn components(names: &[&str]) -> Vec<String> {
        names.iter().map(|s| s.to_string()).collect()
    }

    #[test]
    fn every_edition_file_is_valid() {
        let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../editions");
        for (name, layout) in [("min", "top"), ("win", "bottom"), ("gin", "pill")] {
            let edition = load(&root, name).unwrap();
            assert_eq!(edition.layout, layout);
            let planned = plan(name, &edition.layout, &edition.components).unwrap();
            assert!(planned.iter().any(|p| p.program == "robin-panel"));
            assert!(planned.iter().all(|p| p.args == [name]));
            assert_eq!(
                edition.components.iter().any(|c| c == "robin-dock"),
                name != "win"
            );
            assert_eq!(
                edition.components.iter().any(|c| c == "robin-quick"),
                name == "gin"
            );
        }
        assert!(load(&root, "other").is_err());
    }

    #[test]
    fn invalid_plans_are_rejected() {
        assert!(validate("top", &components(&[])).is_err());
        assert!(validate("grid", &components(&["robin-panel"])).is_err());
        assert!(validate("top", &components(&["robin-panel", "robin-panel"])).is_err());
        assert!(validate("top", &components(&["robin-panel", "other"])).is_err());
        assert!(plan("min", "top", &components(&["robin-panel", "robin-dock"])).is_ok());
        assert!(plan("mac", "top", &components(&["robin-panel"])).is_err());
    }
}
