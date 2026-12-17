(() => {
  if (window !== window.top) return;
  const invoke = window.__TAURI_INTERNALS__.invoke;
  // Keep the same Promise interface for the editor while the native
  // commands and Python IPC remain private to the desktop shell.
  const api = Object.freeze({
    call: (cmd, arg = null) => invoke('studio_call', { cmd, arg }),
    chrome: command => invoke('frame', { command })
  });
  Object.defineProperty(window, 'pywebview', { value: Object.freeze({api}) });
  document.addEventListener('DOMContentLoaded', () => {
    window.dispatchEvent(new Event('pywebviewready'));
  }, { once: true });
})();
