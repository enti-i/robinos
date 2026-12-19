// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
//! Password check through PAM using the `robin-lock` service.
//!
//! libpam is loaded with `dlopen` so the crate builds without PAM headers.
//! The PAM conversation function returns the supplied password to prompts.

use std::{
    ffi::{CStr, CString, c_char, c_int, c_void},
    ptr,
};

const PAM_SUCCESS: c_int = 0;
const PAM_PROMPT_ECHO_OFF: c_int = 1;
const PAM_PROMPT_ECHO_ON: c_int = 2;
const PAM_ERROR_MSG: c_int = 3;
const PAM_TEXT_INFO: c_int = 4;
const PAM_CONV_ERR: c_int = 19;

#[repr(C)]
struct PamMessage {
    msg_style: c_int,
    msg: *const c_char,
}

#[repr(C)]
struct PamResponse {
    resp: *mut c_char,
    resp_retcode: c_int,
}

type Conv =
    unsafe extern "C" fn(c_int, *mut *mut PamMessage, *mut *mut PamResponse, *mut c_void) -> c_int;

#[repr(C)]
struct PamConv {
    conv: Option<Conv>,
    appdata: *mut c_void,
}

type StartFn =
    unsafe extern "C" fn(*const c_char, *const c_char, *const PamConv, *mut *mut c_void) -> c_int;
type AuthFn = unsafe extern "C" fn(*mut c_void, c_int) -> c_int;
type EndFn = unsafe extern "C" fn(*mut c_void, c_int) -> c_int;

struct Pam {
    start: StartFn,
    authenticate: AuthFn,
    end: EndFn,
}

unsafe fn symbol<T: Copy>(handle: *mut c_void, name: &str) -> Option<T> {
    let name = CString::new(name).ok()?;
    let pointer = unsafe { libc::dlsym(handle, name.as_ptr()) };
    if pointer.is_null() {
        return None;
    }
    Some(unsafe { std::mem::transmute_copy::<*mut c_void, T>(&pointer) })
}

fn load() -> Option<Pam> {
    let handle = unsafe { libc::dlopen(c"libpam.so.0".as_ptr(), libc::RTLD_NOW) };
    if handle.is_null() {
        return None;
    }
    Some(Pam {
        start: unsafe { symbol(handle, "pam_start")? },
        authenticate: unsafe { symbol(handle, "pam_authenticate")? },
        end: unsafe { symbol(handle, "pam_end")? },
    })
}

unsafe extern "C" fn converse(
    count: c_int,
    messages: *mut *mut PamMessage,
    responses: *mut *mut PamResponse,
    data: *mut c_void,
) -> c_int {
    if count <= 0 || messages.is_null() || responses.is_null() || data.is_null() {
        return PAM_CONV_ERR;
    }
    let password = unsafe { CStr::from_ptr(data.cast::<c_char>()) };
    let count = count as usize;
    let array =
        unsafe { libc::calloc(count, std::mem::size_of::<PamResponse>()) }.cast::<PamResponse>();
    if array.is_null() {
        return PAM_CONV_ERR;
    }
    for index in 0..count {
        let message = unsafe { *messages.add(index) };
        if message.is_null() {
            continue;
        }
        let style = unsafe { (*message).msg_style };
        match style {
            PAM_PROMPT_ECHO_OFF | PAM_PROMPT_ECHO_ON => {
                let copy = unsafe { libc::strdup(password.as_ptr()) };
                if copy.is_null() {
                    unsafe { libc::free(array.cast()) };
                    return PAM_CONV_ERR;
                }
                unsafe { (*array.add(index)).resp = copy };
            }
            PAM_ERROR_MSG | PAM_TEXT_INFO => {}
            _ => {}
        }
    }
    unsafe { *responses = array };
    PAM_SUCCESS
}

/// Checks `password` for `user` against the PAM service `robin-lock`.
pub fn authenticate(user: &str, password: &str) -> Result<(), String> {
    let Some(pam) = load() else {
        return Err("PAM library not available".into());
    };
    let service = CString::new("robin-lock").map_err(|_| "invalid service name".to_string())?;
    let user = CString::new(user).map_err(|_| "invalid user name".to_string())?;
    let mut secret = password.as_bytes().to_vec();
    secret.push(0);
    let conv = PamConv {
        conv: Some(converse),
        appdata: secret.as_mut_ptr().cast::<c_void>(),
    };
    let mut handle: *mut c_void = ptr::null_mut();
    let started = unsafe { (pam.start)(service.as_ptr(), user.as_ptr(), &conv, &mut handle) };
    if started != PAM_SUCCESS || handle.is_null() {
        return Err(format!("PAM start failed ({started})"));
    }
    let result = unsafe { (pam.authenticate)(handle, 0) };
    unsafe { (pam.end)(handle, result) };
    if result == PAM_SUCCESS {
        Ok(())
    } else {
        Err(format!("PAM authentication failed ({result})"))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn invalid_names_are_rejected_before_pam() {
        assert!(authenticate("bad\0user", "secret").is_err());
        let _ = authenticate("nobody", "wrong-password");
    }
}
