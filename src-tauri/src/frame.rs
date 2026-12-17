use serde_json::{json, Value};
use std::sync::{
    atomic::{AtomicBool, Ordering},
    Mutex,
};
use tauri::{LogicalSize, PhysicalPosition, PhysicalSize, State, WebviewWindow};
use tauri_runtime::ResizeDirection;

struct Restore {
    pos: PhysicalPosition<i32>,
    size: PhysicalSize<u32>,
    maximized: bool,
}

#[derive(Default)]
pub struct Frame {
    restore: Mutex<Option<Restore>>,
    glass: AtomicBool,
    maximized: AtomicBool,
}

pub const MIN_W: f64 = 960.;
pub const MIN_H: f64 = 680.;

// The Windows 11 preset backdrop ignores a custom tint. The accent policy
// supports a specified ABGR wash on Windows 10 and 11. Resolve it at runtime
// so a system without this optional API still opens in solid mode.
fn set_acrylic(window: &WebviewWindow, enable: bool) -> bool {
    use std::ffi::{c_char, c_void};

    #[repr(C)]
    struct AccentPolicy {
        state: u32,
        flags: u32,
        gradient_color: u32,
        animation_id: u32,
    }

    #[repr(C)]
    struct Attribute {
        kind: u32,
        data: *mut AccentPolicy,
        size: usize,
    }

    #[link(name = "kernel32")]
    extern "system" {
        fn GetModuleHandleA(name: *const c_char) -> *mut c_void;
        fn GetProcAddress(module: *mut c_void, name: *const c_char) -> *const c_void;
    }

    type SetAttribute = unsafe extern "system" fn(*mut c_void, *mut Attribute) -> i32;
    let Ok(hwnd) = window.hwnd() else {
        return false;
    };
    let mut policy = AccentPolicy {
        state: if enable { 4 } else { 0 }, // ACCENT_ENABLE_ACRYLICBLURBEHIND / ACCENT_DISABLED
        flags: 0,
        gradient_color: u32::from_le_bytes([12, 14, 18, 24]), // ~9.4% neutral tint
        animation_id: 0,
    };
    let mut attribute = Attribute {
        kind: 19, // WCA_ACCENT_POLICY
        data: &mut policy,
        size: std::mem::size_of::<AccentPolicy>(),
    };

    // SAFETY: user32 is already loaded for this live window. Both structures
    // are C-layout and live for the duration of the synchronous native call.
    unsafe {
        let user = GetModuleHandleA(c"user32.dll".as_ptr());
        if user.is_null() {
            return false;
        }
        let proc = GetProcAddress(user, c"SetWindowCompositionAttribute".as_ptr());
        if proc.is_null() {
            return false;
        }
        let set: SetAttribute = std::mem::transmute(proc);
        set(hwnd.0 as *mut c_void, &mut attribute) != 0
    }
}

impl Frame {
    fn material(&self) -> &'static str {
        if self.glass.load(Ordering::Relaxed) {
            "acrylic"
        } else {
            "solid"
        }
    }

    pub fn notify(&self, w: &WebviewWindow, force: bool) {
        if let Ok(zoom) = w.is_maximized() {
            if self.maximized.swap(zoom, Ordering::Relaxed) != zoom || force {
                let _ = w.eval(format!("window.frameState?.({zoom},'{}')", self.material()));
            }
        }
    }

    fn mini(&self, w: &WebviewWindow) -> tauri::Result<()> {
        let mut restore = self.restore.lock().unwrap();
        if let Some(prev) = restore.take() {
            if w.is_maximized()? {
                w.unmaximize()?;
            }
            w.set_min_size(Some(LogicalSize::new(MIN_W, MIN_H)))?;
            w.set_size(prev.size)?;
            w.set_position(prev.pos)?;
            if prev.maximized {
                w.maximize()?;
            }
        } else {
            let maximized = w.is_maximized()?;
            if maximized {
                w.unmaximize()?;
            }
            let pos = w.outer_position()?;
            *restore = Some(Restore {
                pos,
                size: w.outer_size()?,
                maximized,
            });
            let size: PhysicalSize<u32> =
                LogicalSize::new(530., 190.).to_physical(w.scale_factor()?);
            w.set_min_size(Some(LogicalSize::new(440., 170.)))?;
            w.set_size(size)?;
            if let Some(m) = w.current_monitor()? {
                let area = m.work_area();
                let limit = |p: i32, start: i32, total: u32, n: u32| {
                    p.clamp(start, start + total.saturating_sub(n) as i32)
                };
                w.set_position(PhysicalPosition::new(
                    limit(pos.x, area.position.x, area.size.width, size.width),
                    limit(pos.y, area.position.y, area.size.height, size.height),
                ))?;
            }
        }
        Ok(())
    }
}

#[tauri::command]
pub fn frame(
    window: WebviewWindow,
    state: State<'_, Frame>,
    command: String,
) -> tauri::Result<Value> {
    use ResizeDirection::*;
    match command.as_str() {
        "state" => {
            return Ok(
                json!({"zoom":window.is_maximized()?, "material":state.material(), "regions":false}),
            )
        }
        "min" => window.minimize()?,
        "max" if window.is_maximized()? => window.unmaximize()?,
        "max" => window.maximize()?,
        "close" => window.close()?,
        "drag" => window.start_dragging()?,
        "pin" => window.set_always_on_top(!window.is_always_on_top()?)?,
        "mini" => state.mini(&window)?,
        "studio" | "glass" => {
            // OS transparency only under the content. Interactive controls
            // are drawn independently by the bundled Liquid Glass components.
            let requested = command == "glass";
            let enabled = set_acrylic(&window, requested) && requested;
            state.glass.store(enabled, Ordering::Relaxed);
            state.notify(&window, true);
        }
        edge => {
            let side = match edge {
                "n" => North,
                "ne" => NorthEast,
                "e" => East,
                "se" => SouthEast,
                "s" => South,
                "sw" => SouthWest,
                "w" => West,
                "nw" => NorthWest,
                _ => {
                    return Err(tauri::Error::Anyhow(
                        std::io::Error::other("Unknown frame action").into(),
                    ))
                }
            };
            window.as_ref().window().start_resize_dragging(side)?;
        }
    }
    Ok(Value::Null)
}
