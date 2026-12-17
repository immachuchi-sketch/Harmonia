/* Keep native range inputs as the interaction and accessibility surface. The
   sibling lens can sample the pixels of the rail or actual waveform below it. */
window.mountControls = function mountControls() {
  const byId = id => document.getElementById(id);
  if (byId("dialPopover")) return;

  function lensRange(input, lensId, radius) {
    const waveform = input.id === "scrub";
    let host = input.parentElement;
    if (!waveform) {
      host = document.createElement("span");
      host.className = "liquid-rail";
      input.before(host);
      host.append(input);
    }
    const thumb = document.createElement("span");
    thumb.className = "liquid-thumb";
    thumb.id = lensId;
    thumb.setAttribute("aria-hidden", "true");
    input.classList.add("liquid-range");
    input.after(thumb);
    window.liquidLens?.(thumb, {radius, bevel: 5, scale: 8, zoom: 1.26});

    let last;
    // Keep cursor() on the compositor path. ResizeObserver supplies the
    // untransformed width even while the popover is springing into view.
    let width = 0;
    function paint() {
      const fraction = (input.valueAsNumber - Number(input.min)) / (input.max - input.min || 1);
      if (last === fraction) return;
      last = fraction;
      if (!waveform) host.style.setProperty("--fill", fraction * 100 + "%");
      thumb.style.translate = fraction * width + "px";
    }
    new ResizeObserver(([entry]) => {
      width = entry.contentRect.width;
      last = undefined;
      paint();
    }).observe(input);
    const press = () => thumb.classList.add("is-dragging");
    const release = () => thumb.classList.remove("is-dragging");
    input.addEventListener("input", paint);
    input.addEventListener("pointerdown", event => {
      if (!event.button && !input.disabled) press();
    });
    input.addEventListener("keydown", event => {
      if (/^(Arrow|Page|Home|End)/.test(event.key)) press();
    });
    for (const name of ["keyup", "blur", "lostpointercapture", "pointerup", "pointercancel"])
      input.addEventListener(name, release);
    for (const name of ["pointerup", "pointercancel", "blur"])
      window.addEventListener(name, release);
    paint();
    return paint;
  }

  const scrub = lensRange(byId("scrub"), "scrubLens", 17);
  const volume = lensRange(byId("vol"), "volLens", 14);
  window.syncScrub = scrub;
  window.syncGlassRanges = () => { scrub(); volume(); };

  // Only commit the final selection. Transposition may launch an asynchronous
  // edit and must not create a separate undo item for every slider step.
  const panel = document.createElement("section");
  panel.id = "dialPopover";
  panel.setAttribute("popover", "manual");
  panel.setAttribute("role", "dialog");
  panel.setAttribute("aria-labelledby", "dialLabel");
  panel.innerHTML = '<div><label id="dialLabel" for="dialRange"></label><output for="dialRange"></output></div>' +
    '<input id="dialRange" type="range" min="0" step="1">' +
    '<div><button type="button" id="dialReset"></button><button type="button" id="dialApply"></button></div>';
  const nativePanel = typeof panel.showPopover === "function";
  if (!nativePanel) panel.hidden = true;
  document.body.append(panel);

  const range = byId("dialRange");
  const draw = lensRange(range, "dialLens", 14);
  const reset = byId("dialReset"), apply = byId("dialApply");
  const readout = panel.querySelector("output");
  let source = null;

  function preview() {
    if (!source) return;
    const label = source.options[range.valueAsNumber].label;
    range.setAttribute("aria-valuetext", label);
    readout.value = label;
    draw();
  }
  function close(restore = true) {
    if (!source) return;
    const target = source;
    source = null;
    target.setAttribute("aria-expanded", "false");
    if (nativePanel) panel.hidePopover();
    else panel.hidden = true;
    if (restore) target.focus({preventScroll: true});
  }
  function confirmValue() {
    const target = source;
    close();
    if (!target || target.disabled || target.selectedIndex === range.valueAsNumber) return;
    target.selectedIndex = range.valueAsNumber;
    target.dispatchEvent(new Event("input", {bubbles: true}));
    target.dispatchEvent(new Event("change", {bubbles: true}));
  }
  function open(target) {
    if (target === source) return close();
    if (target.disabled || !target.options.length) return;
    close(false);
    source = target;
    target.setAttribute("aria-expanded", "true");
    byId("dialLabel").textContent = target.previousElementSibling.textContent;
    reset.textContent = t("Mặc định", "Reset");
    apply.textContent = t("Áp dụng", "Apply");
    range.max = target.options.length - 1;
    range.value = target.selectedIndex;
    preview();

    const rect = target.getBoundingClientRect();
    const center = rect.left + rect.width / 2;
    if (nativePanel) panel.showPopover();
    else panel.hidden = false;
    const left = Math.max(8, Math.min(innerWidth - panel.offsetWidth - 8, center - panel.offsetWidth / 2));
    panel.style.left = left + "px";
    panel.style.bottom = innerHeight - rect.top + 10 + "px";
    panel.style.transformOrigin = (center - left) + "px calc(100% + 22px)";
    range.focus({preventScroll: true});
  }

  reset.addEventListener("click", () => {
    const neutral = source.id === "speed" ? 1 : 0;
    range.value = Array.from(source.options).findIndex(option => Number(option.value) === neutral);
    preview();
    range.focus();
  });
  apply.addEventListener("click", confirmValue);
  range.addEventListener("input", preview);
  panel.addEventListener("keydown", e => {
    e.stopPropagation();
    if (e.key === "Escape") { e.preventDefault(); close(); }
    if (e.key === "Enter" && e.target === range) { e.preventDefault(); confirmValue(); }
    if (e.key === "Tab" && (e.shiftKey ? e.target === range : e.target === apply)) close();
  });
  for (const id of ["speed", "pitch", "shift"]) {
    const select = byId(id);
    select.setAttribute("aria-haspopup", "dialog");
    select.setAttribute("aria-controls", panel.id);
    select.setAttribute("aria-expanded", "false");
    select.addEventListener("mousedown", e => {
      if (e.button === 0) e.preventDefault();
    });
    select.addEventListener("click", e => { e.preventDefault(); open(select); });
    select.addEventListener("keydown", e => {
      if (["Enter", " ", "F4"].includes(e.key) || (e.altKey && e.key === "ArrowDown")) {
        e.preventDefault();
        e.stopPropagation();
        if (!e.repeat) open(select);
      }
    });
  }
  function clickAway(e) {
    if (source && !panel.contains(e.target) && !source.parentElement.contains(e.target)) close(false);
  }
  document.addEventListener("pointerdown", clickAway, true);
  document.addEventListener("focusin", clickAway);
  window.addEventListener("blur", () => close(false));
  window.addEventListener("resize", () => close());
};
