// Install before navigation, only in the isolated desktop test. Never allocate a test context.
export async function measureGlass(page) {
  const warnings = []
  const inspect = (text) => {
    if (/too many active WebGL contexts|webglcontextlost|webgl.*context.*lost/i.test(text))
      warnings.push(text)
  }
  const cdp = await page.context().newCDPSession(page)
  cdp.on('Log.entryAdded', ({ entry }) => inspect(entry.text))
  await cdp.send('Log.enable')
  page.on('console', (msg) => inspect(msg.text()))
  await page.addInitScript(() => {
    const seen = new WeakSet()
    const report = (window.glReport = { created: 0, active: 0, peak: 0, lost: 0, failed: 0, opaque: 0 })
    for (const proto of [HTMLCanvasElement.prototype, globalThis.OffscreenCanvas?.prototype]) {
      if (!proto) continue
      const get = proto.getContext
      proto.getContext = function (type, ...args) {
        const ctx = get.call(this, type, ...args)
        if (!/^(experimental-)?webgl2?$/.test(type)) return ctx
        if (!ctx) report.failed++
        else if (!seen.has(ctx)) {
          seen.add(ctx)
          const attr = ctx.getContextAttributes()
          if (!attr?.alpha || !attr?.premultipliedAlpha || ctx.getParameter(ctx.COLOR_CLEAR_VALUE)[3] !== 0)
            report.opaque++
          report.created++
          const add = () => {
            report.peak = Math.max(report.peak, ++report.active)
          }
          add()
          this.addEventListener('webglcontextlost', () => {
            report.lost++
            report.active--
          })
          this.addEventListener('webglcontextrestored', add)
        }
        return ctx
      }
    }
  })
  await page.reload({ waitUntil: 'domcontentloaded' })
  return async () => ({ ...(await page.evaluate(() => window.glReport)), warnings: [...warnings] })
}
