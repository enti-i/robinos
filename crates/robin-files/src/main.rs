// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
use gtk::gio::{self, prelude::*};
use gtk::prelude::*;
use robin_files::{Entry, copy_path, human_size, icon_for, move_path, paste_target, read_dir};
use robin_ui_kit::{Result, apply_icons, config, gtk, icon, run, tr};
use std::{cell::RefCell, env, fs, path::PathBuf, rc::Rc};

struct State {
    dir: PathBuf,
    history: Vec<PathBuf>,
    index: usize,
    clipboard: Option<(PathBuf, bool)>,
}

struct Ui {
    list: gtk::ListBox,
    path_label: gtk::Label,
    entries: RefCell<Vec<Entry>>,
    state: RefCell<State>,
}

fn places() -> Vec<(String, &'static str, PathBuf)> {
    let home = env::var_os("HOME")
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from("/"));
    let list = vec![
        (tr("Home").to_string(), "home", home.clone()),
        (
            tr("Documents").to_string(),
            "folder-documents",
            home.join("Documents"),
        ),
        (
            tr("Downloads").to_string(),
            "folder-download",
            home.join("Downloads"),
        ),
        (tr("Music").to_string(), "folder-music", home.join("Music")),
        (
            tr("Pictures").to_string(),
            "folder-pictures",
            home.join("Pictures"),
        ),
        (
            tr("Videos").to_string(),
            "folder-videos",
            home.join("Videos"),
        ),
        (
            tr("Trash").to_string(),
            "trash",
            home.join(".local/share/Trash/files"),
        ),
    ];
    list.into_iter()
        .filter(|(_, _, path)| path.exists() || path.ends_with("Trash"))
        .collect()
}

impl Ui {
    fn refresh(self: &Rc<Self>) {
        while let Some(row) = self.list.row_at_index(0) {
            self.list.remove(&row);
        }
        let dir = self.state.borrow().dir.clone();
        self.path_label.set_label(&dir.to_string_lossy());
        let entries = match read_dir(&dir) {
            Ok(entries) => entries,
            Err(error) => {
                eprintln!("robin-files: {}: {error}", dir.display());
                Vec::new()
            }
        };
        for entry in &entries {
            let row = gtk::ListBoxRow::new();
            let content = gtk::Box::new(gtk::Orientation::Horizontal, 10);
            content.set_margin_top(4);
            content.set_margin_bottom(4);
            content.set_margin_start(6);
            content.set_margin_end(6);
            content.append(&icon(icon_for(&entry.name, entry.is_dir), 22));
            let label = gtk::Label::new(Some(&entry.name));
            label.set_xalign(0.0);
            label.set_hexpand(true);
            label.set_ellipsize(gtk::pango::EllipsizeMode::Middle);
            content.append(&label);
            if !entry.is_dir {
                let size = gtk::Label::new(Some(&human_size(entry.size)));
                size.add_css_class("muted");
                content.append(&size);
            }
            row.set_child(Some(&content));
            self.list.append(&row);
        }
        *self.entries.borrow_mut() = entries;
    }

    fn navigate(self: &Rc<Self>, path: PathBuf, remember: bool) {
        {
            let mut state = self.state.borrow_mut();
            state.dir = path.clone();
            if remember {
                let next = state.index + 1;
                state.history.truncate(next);
                state.history.push(path);
                state.index = state.history.len() - 1;
            }
        }
        self.refresh();
    }

    fn back(self: &Rc<Self>) {
        let target = {
            let mut state = self.state.borrow_mut();
            if state.index == 0 {
                None
            } else {
                state.index -= 1;
                Some(state.history[state.index].clone())
            }
        };
        if let Some(path) = target {
            self.navigate(path, false);
        }
    }

    fn forward(self: &Rc<Self>) {
        let target = {
            let mut state = self.state.borrow_mut();
            if state.index + 1 >= state.history.len() {
                None
            } else {
                state.index += 1;
                Some(state.history[state.index].clone())
            }
        };
        if let Some(path) = target {
            self.navigate(path, false);
        }
    }

    fn up(self: &Rc<Self>) {
        let parent = self.state.borrow().dir.parent().map(PathBuf::from);
        if let Some(parent) = parent {
            self.navigate(parent, true);
        }
    }

    fn selected(self: &Rc<Self>) -> Option<Entry> {
        let row = self.list.selected_row()?;
        self.entries.borrow().get(row.index() as usize).cloned()
    }

    fn paste(self: &Rc<Self>) {
        let clipboard = self.state.borrow().clipboard.clone();
        let dir = self.state.borrow().dir.clone();
        if let Some((source, cut)) = clipboard {
            let target = paste_target(&source, &dir);
            let result = if cut {
                move_path(&source, &target)
            } else {
                copy_path(&source, &target)
            };
            match result {
                Ok(()) => {
                    if cut {
                        self.state.borrow_mut().clipboard = None;
                    }
                    self.refresh();
                }
                Err(error) => eprintln!("robin-files: {error}"),
            }
        }
    }

    fn delete(self: &Rc<Self>) {
        let Some(entry) = self.selected() else {
            return;
        };
        match gio::File::for_path(&entry.path).trash(None::<&gio::Cancellable>) {
            Ok(()) => self.refresh(),
            Err(error) => eprintln!("robin-files: {}: {error}", entry.name),
        }
    }
}

fn tool_button(icon_name: &str, tooltip: &str) -> gtk::Button {
    let button = gtk::Button::new();
    button.set_child(Some(&icon(icon_name, 20)));
    button.set_tooltip_text(Some(tooltip));
    button
}

fn main() -> Result<()> {
    let (name, _, theme) = config()?;
    let window = theme.app_window(&tr("Files"))?;
    apply_icons(&window, &name);
    let home = env::var_os("HOME")
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from("/"));
    let start = env::args()
        .nth(1)
        .map(PathBuf::from)
        .filter(|path| path.is_dir())
        .unwrap_or(home.clone());
    let root = gtk::Box::new(gtk::Orientation::Vertical, 0);
    let toolbar = gtk::Box::new(gtk::Orientation::Horizontal, 4);
    toolbar.set_margin_top(8);
    toolbar.set_margin_bottom(8);
    toolbar.set_margin_start(8);
    toolbar.set_margin_end(8);
    let back = tool_button("back", &tr("Back"));
    let forward = tool_button("forward", &tr("Forward"));
    let up = tool_button("up", &tr("Up"));
    let path_label = gtk::Label::new(Some(&start.to_string_lossy()));
    path_label.add_css_class("title");
    path_label.set_hexpand(true);
    path_label.set_ellipsize(gtk::pango::EllipsizeMode::Start);
    let copy = tool_button("copy", &tr("Copy"));
    let cut = tool_button("move", &tr("Cut"));
    let paste = tool_button("open", &tr("Paste"));
    let delete = tool_button("trash", &tr("Move to trash"));
    let refresh = tool_button("refresh", &tr("Refresh"));
    for widget in [&back, &forward, &up] {
        toolbar.append(widget);
    }
    toolbar.append(&path_label);
    for widget in [&copy, &cut, &paste, &delete, &refresh] {
        toolbar.append(widget);
    }
    root.append(&toolbar);

    let body = gtk::Box::new(gtk::Orientation::Horizontal, 0);
    let sidebar = gtk::ListBox::new();
    sidebar.add_css_class("sidebar");
    sidebar.set_size_request(180, -1);
    let list = gtk::ListBox::new();
    list.set_selection_mode(gtk::SelectionMode::Single);
    let scroll = gtk::ScrolledWindow::builder()
        .child(&list)
        .vexpand(true)
        .hexpand(true)
        .build();
    body.append(&sidebar);
    body.append(&scroll);
    root.append(&body);
    window.set_child(Some(&root));

    let ui = Rc::new(Ui {
        list: list.clone(),
        path_label: path_label.clone(),
        entries: RefCell::new(Vec::new()),
        state: RefCell::new(State {
            dir: start.clone(),
            history: vec![start],
            index: 0,
            clipboard: None,
        }),
    });
    let place_list = places();
    let trash = home.join(".local/share/Trash/files");
    for (title, icon_name, path) in place_list {
        let row = gtk::ListBoxRow::new();
        let content = gtk::Box::new(gtk::Orientation::Horizontal, 10);
        content.set_margin_top(4);
        content.set_margin_bottom(4);
        content.append(&icon(icon_name, 18));
        content.append(&gtk::Label::new(Some(&title)));
        row.set_child(Some(&content));
        sidebar.append(&row);
        let ui = ui.clone();
        let trash = trash.clone();
        sidebar.connect_row_activated(move |_, _| {
            let target = if path.exists() {
                path.clone()
            } else {
                trash.clone()
            };
            if target.exists() {
                ui.navigate(fs::canonicalize(&target).unwrap_or(target), true);
            }
        });
    }
    let ui_back = ui.clone();
    back.connect_clicked(move |_| ui_back.back());
    let ui_forward = ui.clone();
    forward.connect_clicked(move |_| ui_forward.forward());
    let ui_up = ui.clone();
    up.connect_clicked(move |_| ui_up.up());
    let ui_copy = ui.clone();
    copy.connect_clicked(move |_| {
        if let Some(entry) = ui_copy.selected() {
            ui_copy.state.borrow_mut().clipboard = Some((entry.path, false));
        }
    });
    let ui_cut = ui.clone();
    cut.connect_clicked(move |_| {
        if let Some(entry) = ui_cut.selected() {
            ui_cut.state.borrow_mut().clipboard = Some((entry.path, true));
        }
    });
    let ui_paste = ui.clone();
    paste.connect_clicked(move |_| ui_paste.paste());
    let ui_delete = ui.clone();
    delete.connect_clicked(move |_| ui_delete.delete());
    let ui_refresh = ui.clone();
    refresh.connect_clicked(move |_| ui_refresh.refresh());
    let ui_activate = ui.clone();
    list.connect_row_activated(move |_, row| {
        let entry = ui_activate
            .entries
            .borrow()
            .get(row.index() as usize)
            .cloned();
        let Some(entry) = entry else {
            return;
        };
        if entry.is_dir {
            ui_activate.navigate(entry.path, true);
        } else {
            let uri = gio::File::for_path(&entry.path).uri();
            if let Err(error) =
                gio::AppInfo::launch_default_for_uri(&uri, None::<&gio::AppLaunchContext>)
            {
                eprintln!("robin-files: {}: {error}", entry.name);
            }
        }
    });
    let keys = gtk::EventControllerKey::new();
    keys.set_propagation_phase(gtk::PropagationPhase::Capture);
    let win = window.downgrade();
    keys.connect_key_pressed(move |_, key, _, _| {
        if key == gtk::gdk::Key::Escape {
            if let Some(window) = win.upgrade() {
                window.close();
            }
            return gtk::glib::Propagation::Stop;
        }
        gtk::glib::Propagation::Proceed
    });
    window.add_controller(keys);
    ui.refresh();
    run(&window);
    Ok(())
}
