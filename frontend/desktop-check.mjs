// Run only against a local Harmonia release. Each test gets its own library and WebView2 profile.
import { spawn, execFileSync } from 'node:child_process'
import { measureGlass } from './gl-budget.mjs'
import { checkGlass, sampleLenses, checkClearance } from './glass-check.mjs'
import { chromium } from 'playwright-core'
import { setTimeout as sleep } from 'node:timers/promises'
import { tmpdir } from 'node:os'
import { resolve, join } from 'node:path'
import { existsSync, mkdtempSync } from 'node:fs'
import { randomInt } from 'node:crypto'
import assert from 'node:assert/strict'
const exe = resolve(process.argv[2] ?? 'Harmonia.exe')
assert(existsSync(exe), 'Usage: node frontend/desktop-check.mjs path/to/Harmonia.exe')
const cwd = mkdtempSync(join(tmpdir(), 'Harmonia-desktop-')),
  port = randomInt(35462, 54000)
console.log(cwd)
const h = spawn(exe, [], {
  windowsHide: true,
  env: {
    ...process.env,
    HARMONIA_HOME: join(cwd, 'home'),
    WEBVIEW2_USER_DATA_FOLDER: join(cwd, 'wv'),
    WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS: '--remote-debugging-port=' + port,
  },
})
let client, p
const errors = []
try {
  for (let i = 0; i < 65 && !client; i++) {
    await sleep(180)
    assert.equal(h.exitCode, null, 'Harmonia exited before the WebView was ready')
    try {
      client = await chromium.connectOverCDP('http://127.0.0.1:' + port, { timeout: 1800 })
    } catch {}
  }
  assert(client, 'Unable to attach to WebView2')
  const context = client.contexts()[0]
  p = context.pages()[0] ?? (await context.waitForEvent('page', { timeout: 6000 }))
  p.setDefaultTimeout(8000)
  p.on('pageerror', (err) => errors.push(err.message))
  p.on('console', (msg) => {
    if (msg.type() === 'error') errors.push(msg.text())
  })
  await p.waitForURL('http://tauri.localhost/**')
  const audit = async (name) => {
    // The asynchronous catalog replaces placeholder nodes after its CLI returns.
    // Wait for the first paint of each new lens before sampling the final layout.
    let { hosts, popups, defects } = await p.evaluate(checkGlass)
    const limit = Date.now() + 4000
    while (defects.length && defects.every(([, issue]) => issue === 'unready') && Date.now() < limit) {
      await sleep(100)
      ;({ hosts, popups, defects } = await p.evaluate(checkGlass))
    }
    console.log(name, { hosts, popups })
    assert.deepEqual(defects, [], name)
  }
  const snap = async (name) => {
    await sleep(600)
    await audit(name)
    await p.screenshot({ path: join(cwd, name + '.png') })
  }
  const click = async (sel) => {
    await p.locator(sel).first().click()
    await sleep(410)
  }
  const tab = async (i) => {
    await p.locator('.tabs .lg-tabs button').nth(i).click()
    await sleep(550)
    const tint = await p.locator('.tabs .crystal-selection').evaluate((el) =>
      getComputedStyle(el).backgroundColor.match(/[0-9.]+/g).map(Number),
    )
    assert(Math.max(...tint.slice(0, 3)) < 100 && tint[3] < 0.05, 'Moving tab must preserve white label contrast')
  }
  await p.waitForSelector('body.loaded #wave', { timeout: 40000 })
  const gl = await measureGlass(p)
  await p.waitForSelector('body.loaded #wave', { timeout: 40000 })
  await p.waitForSelector('[data-glass-ready]', { state: 'attached' })
  await sleep(1200)
  const metrics = await p.evaluate(() => ({
    webgl2: window.glReport.active > 0,
    glass: document.querySelectorAll('[data-glass-ready]').length,
    rows: Array.from(document.querySelectorAll('.waveBar .lg-ui, .transport .lg-ui, .tabs .lg-ui'))
      .filter((e) => e.offsetHeight)
      .map((e) => [e.className, e.offsetHeight]),
    // Glass canvases have extra pixels around the lens. Measure the actual panel and control bounds.
    outside: Array.from(
      document.querySelectorAll(
        '#chrome,#library,#arrange,#workspace,#inspector,#lower,footer,.waveBar .lg-ui,.transport .lg-ui,.tabs .lg-ui',
      ),
    )
      .filter((e) => {
        const r = e.getBoundingClientRect()
        return (
          r.width > 0 && (r.right > innerWidth + 1 || r.bottom > innerHeight + 1 || r.left < -1 || r.top < -1)
        )
      })
      .map((e) => e.id || e.className),
    width: innerWidth,
    height: innerHeight,
  }))
  console.log(JSON.stringify(metrics))
  assert(metrics.webgl2 && metrics.glass > 0)
  assert.deepEqual(metrics.outside, [])
  assert(metrics.rows.length > 0 && metrics.rows.every(([, height]) => [40, 48].includes(height)))
  assert.equal(await p.evaluate(() => document.documentElement.dataset.glass), 'clear')
  await click('[data-control=appearance] button')
  await p.waitForSelector('html[data-glass=smoked][data-desktop=solid]')
  await snap('Harmonia')
  assert.deepEqual(await p.evaluate(checkClearance), [])
  const samples = await p.evaluate(sampleLenses)
  console.log('Resting glass', samples)
  assert(samples.length >= 14)
  for (const item of samples) {
    assert(item.alpha < 20 && item.edge > 30, JSON.stringify(item))
  }
  const closePopup = async () => {
    await p.keyboard.press('Escape')
    await sleep(480)
  }
  for (const [name, selector] of Object.entries({
    Source: '[data-control=source] button',
    Mode: '[data-control=mode] button',
    Export: '.lg-export button',
    Pack: '.lg-pack button',
    Filter: '.lg-clean button',
    Metronome: '.lg-beat button',
  })) {
    await click(selector)
    await p.waitForSelector('[data-glass-popup][data-open]')
    await snap(name)
    await closePopup()
  }
  await click('.lg-ui[data-control=gridSnap] button')
  await audit('Quantize')
  await click('[role=option]:visible')
  assert.equal(
    await p.locator('.lg-ui[data-control=gridSnap] button').first().getAttribute('aria-expanded'),
    'false',
  )
  await click('[data-control=mute] button')
  assert.equal(await p.locator('#vol').inputValue(), '0')
  await click('.lg-transport button:nth-of-type(2)')
  // Measure animation callbacks in the actual desktop renderer. This is not a GPU presentation counter.
  const session = await context.newCDPSession(p)
  const frames = []
  session.on('Tracing.dataCollected', ({ value }) => {
    for (const event of value) if (event.name === 'DrawFrame') frames.push(event.ts)
  })
  await session.send('Tracing.start', {
    categories: 'disabled-by-default-devtools.timeline.frame',
    transferMode: 'ReportEvents',
  })
  const run = await p.evaluate(
    () =>
      new Promise((done) => {
        const intervals = []
        let prev, start
        function frame(time) {
          if (prev !== undefined) intervals.push(time - prev)
          start ??= time
          prev = time
          if (time - start < 5000) requestAnimationFrame(frame)
          else
            done({
              fps: (1000 * intervals.length) / (time - start),
              p95ms: intervals.sort((a, b) => a - b)[Math.floor(0.95 * intervals.length)],
              pos,
              playing,
            })
        }
        requestAnimationFrame(frame)
      }),
  )
  const traced = new Promise((resolve) => session.once('Tracing.tracingComplete', resolve))
  await session.send('Tracing.end')
  await traced
  await session.detach()
  frames.sort((a, b) => a - b)
  if (frames.length > 1)
    console.log('WebView2 DrawFrame/s', ((frames.length - 1) * 1e6) / (frames.at(-1) - frames[0]))
  console.log(JSON.stringify(run))
  assert(run.playing && run.pos > 2)
  await click('.lg-transport button:nth-of-type(2)')
  await click('[data-control=mute] button')
  // Stress narrow chord names with the same font and width budget as the marker lane.
  assert(await p.evaluate(() => {
    const ctx = document.createElement('canvas').getContext('2d')
    ctx.font = '600 13px "Segoe UI Variable Text","Segoe UI",sans-serif'
    for (const name of ['Ebmadd9', 'F#m7', 'Cm9/G', 'Bbmaj13', 'D#sus4']) {
      for (let width = 1; width <= 180; width++) {
        const label = segmentLabel(ctx, name, width)
        if (label && ctx.measureText(label).width > width - 6) return false
      }
    }
    return true
  }))
  await click('[data-control=mute] button')
  for (const style of ['off', 'color', 'multiband']) {
    await p.evaluate(style => setWaves(style), style)
    await sleep(750)
    await click('.lg-transport button:nth-of-type(2)')
    const performanceSample = await p.evaluate(async () => {
      const canvas = document.querySelector('#timeline')
      const bytes = canvas.getContext('2d').getImageData(0, 0, canvas.width, canvas.height).data
      let pixels=0
      for (let i=3;i<bytes.length;i+=4) if (bytes[i]) pixels++
      const start=performance.now(), initial=pos
      let count=0
      while (performance.now()-start<1600) {
        await new Promise(requestAnimationFrame)
        count++
      }
      return {pixels, fps:Math.round(count*1000/(performance.now()-start)), seconds:pos-initial}
    })
    console.log('Playback',style,performanceSample)
    assert(performanceSample.pixels > 1000 && performanceSample.seconds > .5)
    await click('.lg-transport button:nth-of-type(2)')
  }
  await click('[data-control=preview] button')
  await click('[data-control=edit] button')
  await snap('EditDark')
  await closePopup()
  await click('[data-control=mute] button')
  await p.evaluate(() => setWaves('color'))

  await click('.lg-grid button')
  await snap('Sync')
  await p.keyboard.press('Escape')
  await sleep(600)
  await tab(1)
  await audit('Chords')
  await tab(2)
  await click('.fallback [data-control=stems] button')
  await p.waitForSelector('#mixer .track .lg-ui', { timeout: 25000 })
  await sleep(950)
  const offsets = await p.evaluate(() =>
    Array.from(
      document.querySelectorAll('.stemWave'),
      (x) => x.getBoundingClientRect().left - document.querySelector('#wave').getBoundingClientRect().left,
    ),
  )
  console.log({ offsets })
  assert.equal(offsets.length, 4)
  assert(offsets.every((x) => Math.abs(x) < 1))
  await snap('Stems')
  assert.deepEqual(await p.evaluate(checkClearance), [])
  await click('[data-control=bus] button')
  await snap('Bus')
  await closePopup()
  await tab(3)
  await snap('UVR')
  await click('.uvSide .lg-tabs button:nth-of-type(3)')
  const catalog = p.locator('.uvMain:visible').first()
  await catalog.waitFor()
  await audit('Model catalog')
  // Exercise every viewport without downloading, deleting or moving any models.
  for (let page = 1; page <= 50; page++) {
    const moved = await catalog.evaluate((e) => {
      const start = e.scrollTop
      e.scrollTop += Math.max(1, Math.floor(e.clientHeight * 0.85))
      return e.scrollTop > start
    })
    if (!moved) break
    await sleep(460)
    await audit('Model catalog ' + page)
  }
  await click('.uvSide .lg-tabs button')
  assert.equal(await p.locator('.tabs .lg-tabs button').count(), 4)
  await click('#uvrEngine .lg-tabs button:nth-of-type(2)')
  await p.waitForSelector('#sixRows, #uvr6 [data-six="pick"]', { timeout: 35000, state: 'attached' })
  await snap('UVR6')
  await tab(0)
  await click('[data-control=system] button')
  await snap('Settings')
  assert.deepEqual(await p.evaluate(checkClearance), [])
  const actions = (await p.evaluate(sampleLenses)).filter((x) => ['linkUVR', 'Lưu', 'Đóng'].includes(x.name))
  console.log('Settings glass', actions)
  assert.equal(actions.length, 3)
  for (const item of actions) assert(item.alpha < 20 && item.edge > 30, JSON.stringify(item))
  await click('.crystal-actions button')
  await p.waitForSelector('.lg-dialog .crystal-actions button', { state: 'hidden' })
  await click('[data-control=system] button')
  await click('[data-control=waveStyle] button')
  await snap('WaveStyle')
  await closePopup()
  await click('[data-control=solidDark] button')
  await sleep(650)
  await p.getByRole('button', { name: 'Lưu', exact: true }).last().click()
  await sleep(800)
  console.log(
    'Glass',
    await p.evaluate(() => [
      document.documentElement.dataset.glass,
      document.documentElement.dataset.desktop,
    ]),
  )
  assert.equal(await p.evaluate(() => document.documentElement.dataset.glass), 'clear')
  await snap('Clear')
  await click('[data-control=lang] button')
  await p.waitForSelector('html[lang="en"]')
  assert(await p.evaluate(() => message('Mốc phách 1 nằm ngoài bài.') === 'Beat 1 is outside the track.'))
  await click('[data-control=edit] button')
  await snap('EditClear')
  await closePopup()
  for (const [i,name] of ['Roll','Chords','Stems','UVR'].entries()) {
    await tab(i)
    await snap('Glass'+name)
  }
  await tab(0)
  await click('[data-control=system] button')
  await snap('SettingsEnglish')
  await click('.crystal-actions button')
  await click('[data-control=lang] button')
  await p.waitForSelector('html[lang="vi"]')
  await click('[data-control=miniWin] button')
  await p.waitForFunction(() => innerWidth < 620)
  await snap('Compact')
  await click('[data-control=miniWin] button')
  await p.waitForFunction(() => innerWidth > 900)
  await sleep(600)

  const glass = await gl()
  console.log('WebGL', JSON.stringify(glass))
  assert(glass.peak >= 1 && glass.peak <= 8)
  assert.equal(glass.lost + glass.failed + glass.opaque, 0)
  assert.deepEqual(glass.warnings, [])
  if (process.env.HARMONIA_BACKDROP_PYTHON) {
    const capture = (mode) =>
      execFileSync(
        process.env.HARMONIA_BACKDROP_PYTHON,
        ['-m', 'tests.desktop_backdrop', String(h.pid), cwd, mode],
        { cwd: new URL('../', import.meta.url), stdio: 'inherit', windowsHide: true, timeout: 20000 },
      )
    await click('[data-control=pinTop] button')
    await p.mouse.move(6, 6)
    capture('clear')
    await click('[data-control=pinTop] button')
    await click('[data-control=system] button')
    await click('[data-control=solidDark] button')
    await p.getByRole('button', { name: 'Lưu', exact: true }).last().click()
    await sleep(800)
    await click('[data-control=pinTop] button')
    await p.mouse.move(6, 6)
    capture('solid')
    await click('[data-control=pinTop] button')
  }
  assert.deepEqual(errors, [])
  console.log('Desktop checks passed')
} finally {
  if (p && p.url().startsWith('http://tauri.localhost/'))
    await p.evaluate(() => window.pywebview?.api?.chrome('close')).catch(() => {})
  await sleep(600)
  await client?.close()
  if (h.exitCode === null) h.kill()
}
