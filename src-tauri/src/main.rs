#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]
mod frame;
mod worker;

use frame::{Frame, MIN_H, MIN_W};
use serde_json::{json, Value};
use tauri::{
    webview::NewWindowResponse, window::Color, DragDropEvent, Manager, RunEvent, State, WebviewUrl,
    WebviewWindow, WebviewWindowBuilder, WindowEvent,
};
use worker::Worker;

#[tauri::command]
async fn studio_call(
    window: WebviewWindow,
    worker: State<'_, Worker>,
    cmd: String,
    arg: Option<Value>,
) -> Result<Value, String> {
    if cmd == "dragOut" {
        // Mouse capture belongs to the WebView host thread. Release it
        // before the worker's STA offers its CF_HDROP to FL Studio.
        let (tx, rx) = tokio::sync::oneshot::channel();
        window
            .run_on_main_thread(move || {
                #[link(name = "user32")]
                extern "system" {
                    fn ReleaseCapture() -> i32;
                }
                // SAFETY: this is the owner GUI thread, with no pointers involved.
                unsafe {
                    ReleaseCapture();
                }
                let _ = tx.send(());
            })
            .map_err(|e| e.to_string())?;
        rx.await.map_err(|e| e.to_string())?;
    }
    worker.request("call", json!([cmd, arg])).await
}

fn drop_event(w: &WebviewWindow, event: &DragDropEvent) {
    let hidden = !matches!(event, DragDropEvent::Enter { .. });
    if !matches!(event, DragDropEvent::Over { .. }) {
        let _ = w.eval(format!(
            "{{const overlay=document.getElementById('drop');if(overlay)overlay.hidden={hidden};}}"
        ));
    }
    if let DragDropEvent::Drop { paths, .. } = event {
        if let Some(first) = paths.first() {
            let args = json!([first]);
            let w = w.clone();
            tauri::async_runtime::spawn(async move {
                if let Err(e) = w.state::<Worker>().request("drop", args).await {
                    let _ = w.eval(format!("window.error?.({})", json!(e)));
                }
            });
        }
    }
}

fn desktop() -> tauri::Result<()> {
    tauri::Builder::default()
        .manage(Frame::default())
        .invoke_handler(tauri::generate_handler![studio_call, frame::frame])
        .setup(|app| {
            let (mut width, mut height) = (1480.0, 930.0);
            if let Some(m) = app.primary_monitor()? {
                let size = m.work_area().size.to_logical::<f64>(m.scale_factor());
                width = (size.width * 0.94).floor().clamp(MIN_W, width);
                height = (size.height * 0.94).floor().clamp(MIN_H, height);
            }
            let window = WebviewWindowBuilder::new(app, "main", WebviewUrl::default())
                .title("Harmonia")
                .decorations(false)
                .shadow(false)
                .transparent(true)
                .background_color(Color(0, 0, 0, 0))
                .theme(Some(tauri::Theme::Dark))
                .inner_size(width, height)
                .min_inner_size(MIN_W, MIN_H)
                .center()
                .initialization_script(include_str!("../bridge.js"))
                .on_navigation(|url| {
                    matches!(url.scheme(), "http" | "https")
                        && url.host_str() == Some("tauri.localhost")
                })
                .on_new_window(|_, _| NewWindowResponse::Deny)
                .build()?;
            match Worker::launch(window.hwnd()?.0 as usize) {
                Ok(worker) => {
                    app.manage(worker);
                }
                Err(error) => {
                    let _ = window.hide();
                    show_error(&error.to_string());
                    app.handle().exit(1);
                }
            }
            Ok(())
        })
        .on_window_event(|win, event| {
            if let Some(w) = win.get_webview_window("main") {
                match event {
                    WindowEvent::DragDrop(e) => drop_event(&w, e),
                    WindowEvent::Resized(_) => w.state::<Frame>().notify(&w, false),
                    _ => {}
                }
            }
        })
        .build(tauri::generate_context!())?
        .run(|app, event| {
            if let RunEvent::Exit = event {
                if let Some(worker) = app.try_state::<Worker>() {
                    worker.shutdown()
                }
            }
        });
    Ok(())
}

fn main() {
    if let Err(e) = desktop() {
        show_error(&e.to_string());
    }
}

fn show_error(message: &str) {
    #[link(name = "user32")]
    extern "system" {
        fn MessageBoxW(hwnd: usize, text: *const u16, caption: *const u16, kind: u32) -> i32;
    }
    let msg: Vec<_> = message.encode_utf16().chain([0]).collect();
    let title: Vec<_> = "Harmonia".encode_utf16().chain([0]).collect();
    // SAFETY: both arguments are null-terminated UTF-16 for the life of this call.
    unsafe {
        MessageBoxW(0, msg.as_ptr(), title.as_ptr(), 16);
    }
}
