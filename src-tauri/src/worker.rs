//! Newline-delimited, UTF-8 JSON over anonymous pipes. A single writer and
//! a response multiplexer keep audio/transport requests independent of long
//! calls (including native dialogs). The worker never listens on a TCP port.
use serde_json::{json, Value};
use std::{
    collections::HashMap,
    io::{self, BufRead, BufReader, BufWriter, Write},
    os::windows::{
        io::{AsRawHandle, FromRawHandle, OwnedHandle},
        process::CommandExt,
    },
    process::{Child, Command, Stdio},
    sync::{
        atomic::{AtomicU64, Ordering},
        mpsc::{sync_channel, SyncSender},
        Arc, Mutex,
    },
    thread,
    time::{Duration, Instant},
};
use tokio::sync::oneshot;

type Reply = Result<Value, String>;
type Pending = Arc<Mutex<HashMap<u64, oneshot::Sender<Reply>>>>;
const OFFLINE: &str = "HarmoniaWorker disconnected. Restart Harmonia.";
const NO_CONSOLE: u32 = 0x08000000;

// A worker can have a Python interpreter, CUDA or a UVR CLI below it.
// Closing the last job handle also covers abnormal exits of the desktop host.
fn contain_worker(child: &Child) -> io::Result<OwnedHandle> {
    use windows_sys::Win32::System::JobObjects::*;
    let mut limits = JOBOBJECT_EXTENDED_LIMIT_INFORMATION::default();
    limits.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
    // SAFETY: unnamed, non-inheritable job. The OwnedHandle is the sole owner,
    // and the borrowed child handle stays valid throughout assignment.
    unsafe {
        let raw = CreateJobObjectW(std::ptr::null(), std::ptr::null());
        if raw.is_null() {
            return Err(io::Error::last_os_error());
        }
        let job = OwnedHandle::from_raw_handle(raw);
        if SetInformationJobObject(
            raw,
            JobObjectExtendedLimitInformation,
            std::ptr::addr_of!(limits).cast(),
            std::mem::size_of_val(&limits) as u32,
        ) == 0
            || AssignProcessToJobObject(raw, child.as_raw_handle()) == 0
        {
            return Err(io::Error::last_os_error());
        }
        Ok(job)
    }
}

pub struct Worker {
    _job: OwnedHandle,
    child: Mutex<Child>,
    tx: SyncSender<Value>,
    next: AtomicU64,
    pending: Pending,
}

impl Worker {
    pub fn launch(hwnd: usize) -> io::Result<Self> {
        let exe = std::env::current_exe()?
            .with_file_name("worker")
            .join("HarmoniaWorker.exe");
        let mut child = Command::new(&exe)
            .current_dir(exe.parent().unwrap())
            .arg("--hwnd")
            .arg(hwnd.to_string())
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::null())
            .creation_flags(NO_CONSOLE)
            .spawn()
            .map_err(|e| {
                io::Error::new(e.kind(), format!("Cannot launch {}. {e}", exe.display()))
            })?;
        let job = contain_worker(&child).map_err(|e| {
            let _ = child.kill();
            let _ = child.wait();
            io::Error::new(e.kind(), format!("Cannot isolate worker processes. {e}"))
        })?;
        let mut input = BufWriter::new(child.stdin.take().unwrap());
        let output = child.stdout.take().unwrap();
        let (tx, rx) = sync_channel::<Value>(128);
        let pending: Pending = Arc::default();
        let writing = pending.clone();
        thread::spawn(move || {
            for packet in rx {
                if serde_json::to_writer(&mut input, &packet).is_err()
                    || input.write_all(b"\n").is_err()
                    || input.flush().is_err()
                    || packet["method"] == "shutdown"
                {
                    break;
                }
            }
            writing.lock().unwrap().clear();
        });
        let reading = pending.clone();
        thread::spawn(move || {
            read_replies(BufReader::new(output), reading);
        });
        Ok(Self {
            _job: job,
            child: Mutex::new(child),
            tx,
            next: AtomicU64::new(1),
            pending,
        })
    }

    pub async fn request(&self, method: &str, args: Value) -> Reply {
        let id = self.next.fetch_add(1, Ordering::Relaxed);
        let (send, receive) = oneshot::channel();
        self.pending.lock().unwrap().insert(id, send);
        if self
            .tx
            .try_send(json!({"id": id, "method": method, "args": args}))
            .is_err()
        {
            self.pending.lock().unwrap().remove(&id);
            return Err(OFFLINE.into());
        }
        receive.await.map_err(|_| OFFLINE.to_string())?
    }

    pub fn shutdown(&self) {
        let _ = self
            .tx
            .try_send(json!({"id": 0, "method": "shutdown", "args": []}));
        let mut child = self.child.lock().unwrap();
        let deadline = Instant::now() + Duration::from_secs(8);
        while Instant::now() < deadline {
            if let Ok(Some(_)) = child.try_wait() {
                return;
            }
            thread::sleep(Duration::from_millis(40));
        }
        // A blocked system dialog cannot hold the audio devices forever.
        let _ = child.kill();
        let _ = child.wait();
    }
}

fn read_replies(output: impl BufRead, pending: Pending) {
    for line in output.split(b'\n').map_while(Result::ok) {
        let Ok(mut packet) = serde_json::from_slice::<Value>(&line) else {
            continue;
        };
        let Some(id) = packet["id"].as_u64() else {
            continue;
        };
        let send = pending.lock().unwrap().remove(&id);
        if let Some(send) = send {
            let response = match packet["error"].as_str() {
                Some(msg) => Err(msg.into()),
                None => Ok(packet["result"].take()),
            };
            let _ = send.send(response);
        }
    }
    pending.lock().unwrap().clear();
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn routes_out_of_order_replies_and_releases_waiters_at_eof() {
        let pending: Pending = Arc::default();
        let receivers = (1..=3)
            .map(|i| {
                let (tx, rx) = oneshot::channel();
                pending.lock().unwrap().insert(i, tx);
                rx
            })
            .collect::<Vec<_>>();
        let wire = r#"{"id":2,"result":{"ok":true,"value":"Hợp âm"}}
{"id":1,"error":"cancelled"}
"#;
        read_replies(wire.as_bytes(), pending.clone());
        let mut it = receivers.into_iter();
        assert_eq!(
            it.next().unwrap().blocking_recv().unwrap().unwrap_err(),
            "cancelled"
        );
        assert_eq!(
            it.next().unwrap().blocking_recv().unwrap().unwrap()["value"],
            "Hợp âm"
        );
        assert!(it.next().unwrap().blocking_recv().is_err());
        assert!(pending.lock().unwrap().is_empty());
    }

    #[test]
    fn ignores_unrelated_output_and_stale_responses() {
        let pending: Pending = Arc::default();
        let (tx, rx) = oneshot::channel();
        pending.lock().unwrap().insert(7, tx);
        let wire = b"other output\n{\"result\":false}\n{\"id\":2,\"result\":false}\n{\"id\":7,\"result\":true}\n";
        read_replies(&wire[..], pending);
        assert_eq!(rx.blocking_recv().unwrap().unwrap(), true);
    }
}
