// Run inside the desktop WebView after layout and the opening animation settle.
export async function checkGlass() {
  const visible = (e) =>
    e.getClientRects().length > 0 &&
    e.offsetWidth > 0 &&
    e.offsetHeight > 0 &&
    getComputedStyle(e).visibility === 'visible'
  const pick = (q) => Array.from(document.querySelectorAll(q)).filter(visible)
  const defects = []
  const note = (e, why) =>
    defects.push([
      e.closest('.lg-ui')?.dataset.control || e.closest('.lg-ui')?.className || e.id || e.tagName,
      why,
    ])
  function paint(e) {
    const s = getComputedStyle(e)
    if (s.backgroundColor !== 'rgba(0, 0, 0, 0)' || s.backgroundImage !== 'none')
      return 'bg ' + s.backgroundColor
    if (s.borderTopWidth !== '0px' && s.borderTopColor !== 'rgba(0, 0, 0, 0)') return 'border'
    if (s.boxShadow !== 'none' || s.backdropFilter !== 'none') return 'shadow or blur'
  }
  const hosts = pick('[data-glass-host]'),
    popups = pick('[data-glass-popup]')
  // The library defers the first draw until the lens intersects its scroll container.
  // getClientRects() alone also counts rows clipped by the model catalog.
  const onscreen = await new Promise((resolve) => {
    if (!hosts.length) return resolve([])
    const observer = new IntersectionObserver((entries) => {
      observer.disconnect()
      resolve(entries.filter((entry) => entry.isIntersecting).map((entry) => entry.target))
    })
    for (const host of hosts) observer.observe(host)
  })
  for (const e of onscreen) {
    if (e.matches('[data-slot=segmented-control]')) {
      if (
        e.hasAttribute('data-glass-moving') &&
        getComputedStyle(e.querySelector('[data-glass-highlight]')).opacity !== '0'
      )
        note(e, 'double tab lens')
      continue
    }
    if (e.hasAttribute('data-glass-fill')) note(e, 'opaque trigger')
    if (!e.hasAttribute('data-glass-ready')) note(e, 'unready')
    else if (paint(e)) note(e, paint(e))
  }
  for (const e of pick('.editor-command,[data-glass-ready] [data-glass-fallback]')) note(e, 'duplicate')
  for (const e of pick(
    '[data-glass-popup] [role=listbox], [data-glass-popup] [data-glass-list], [data-glass-host] [role=radio], [data-glass-host][role=toolbar] button, .lg-ui, .sourceWrap:has(.lg-ui), .selector:has(.lg-ui)',
  ))
    if (paint(e)) note(e, paint(e))
  for (const e of popups) {
    if (e.hasAttribute('data-glass-off') || paint(e)) note(e, 'popup fallback')
    const c = e.querySelector(':scope > canvas')
    if (!c || !visible(c) || getComputedStyle(c).clipPath === 'inset(50%)' || !c.width || !c.height)
      note(e, 'popup canvas clipped')
  }
  return { hosts: onscreen.length, popups: popups.length, defects }
}

// Sample rendered lens pixels, not CSS colors (which are transparent by design).
// The canvas includes a variable margin for shadows. Map the host's centerline
// into its actual backing pixels and ignore DOM text above it.
export function sampleLenses() {
  const result = []
  for (const el of document.querySelectorAll(
    '.lg-ui [data-glass-ready], .crystal-actions [data-glass-ready]',
  )) {
    const rect = el.getBoundingClientRect()
    if (!rect.width || !rect.height || el.closest('[hidden]')) continue
    const canvas = el.querySelector(':scope > canvas')
    if (!canvas || !canvas.width) throw Error('Missing glass canvas ' + el.outerHTML.slice(0, 90))
    const bounds = canvas.getBoundingClientRect()
    const x = Math.floor(((rect.left + rect.width / 2 - bounds.left) * canvas.width) / bounds.width)
    const sy = canvas.height / bounds.height
    const y = Math.floor((rect.top - bounds.top) * sy) - Math.ceil(4 * sy)
    const h = Math.round((rect.height + 8) * sy)
    const bytes = canvas.getContext('2d').getImageData(x, y, 1, h).data
    const light = Array.from({ length: h }, (_, k) =>
      Math.round(((bytes[k * 4] + bytes[k * 4 + 1] + bytes[k * 4 + 2]) * bytes[k * 4 + 3]) / 765),
    )
    const row = el.closest('.lg-ui')
    result.push({
      name: row?.dataset.control || row?.className.split(' ')[1] || el.innerText.split('\n')[0],
      alpha: bytes[Math.floor(h * 0.58) * 4 + 3],
      edge: Math.max(...light.slice(0, Math.ceil(h * 0.3))),
    })
  }
  return result
}

// An element can have a normal layout box and still lose its rim to a
// scrolling ancestor. Ignore intentionally scrolled-off rows, test the
// outermost buttons in the library, the dialog actions and the stem tools.
export function checkClearance() {
  const cuts = []
  const inDialog = document.querySelector('.lg-dialog .crystal-actions button')?.offsetHeight
  const selector = inDialog
    ? '.lg-dialog .crystal-actions button,.lg-dialog .uvSource [data-glass-host]'
    : '#library [data-glass-host],.mixerHead [data-glass-host],.track [data-glass-host]'
  for (const el of document.querySelectorAll(selector)) {
    const r = el.getBoundingClientRect()
    if (!r.width || !r.height || el.closest('[inert]')) continue
    for (let parent = el.parentElement; parent && parent !== document.body; parent = parent.parentElement) {
      const b = parent.getBoundingClientRect()
      const s = getComputedStyle(parent)
      const left = b.left + parent.clientLeft,
        top = b.top + parent.clientTop
      const dx = Math.min(r.x - left, left + parent.clientWidth - r.right)
      const dy = Math.min(r.y - top, top + parent.clientHeight - r.bottom)
      if (dx <= -r.width || dy <= -r.height) break
      if ((s.overflowX !== 'visible' && dx < 9) || (s.overflowY !== 'visible' && dy < 9)) {
        cuts.push([el.innerText.slice(0, 25), parent.id || parent.className, dx, dy])
      }
    }
  }
  return cuts
}
