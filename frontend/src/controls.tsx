import { createRoot } from 'react-dom/client'
import { Fragment, useEffect, useRef, useState, type ReactNode } from 'react'
import {
  GlassActionButton,
  GlassCard,
  GlassButton,
  GlassButtonGroup,
  GlassButtonGroupItem,
  GlassButtonGroupSeparator,
  GlassTabs,
  setGlassTempo,
} from '@/components/liquid-glass'
import { COHESION } from '@/components/liquid-glass/engine'
import { Switch } from '@/components/liquid-glass/controls/Switch'
import { Checkbox } from '@/components/liquid-glass/controls/Checkbox'
import { RangeSlider } from '@/components/liquid-glass/controls/RangeSlider'
import { GlassSelect } from '@/components/liquid-glass/glass-select'
import { GlassInput } from '@/components/liquid-glass/glass-input'
import { HugeiconsIcon } from '@hugeicons/react'
import {
  PlayIcon,
  PauseIcon,
  SkipBackIcon,
  SkipForwardIcon,
  VolumeHighIcon,
  VolumeMute01Icon,
  RepeatIcon,
  Add01Icon,
  Remove01Icon,
  ArrowExpand01Icon,
  MinimizeScreenIcon,
  Undo02Icon,
  Settings02Icon,
  Settings01Icon,
  FolderOpenIcon,
  Mic01Icon,
  ComputerIcon,
  MetronomeIcon,
  Flag01Icon,
  HeadphonesIcon,
  Search01Icon,
  Edit02Icon,
  SidebarLeft01Icon,
  Layers01Icon,
  Clock01Icon,
  Globe02Icon,
  RefreshIcon,
  Download01Icon,
  PinIcon,
  AlignHorizontalCenterIcon,
  ArrowLeftRightIcon,
  Cancel01Icon,
  SquareIcon,
  Copy01Icon,
  MagicWand01Icon,
  MusicNote01Icon,
} from '@hugeicons/core-free-icons'

type Source = HTMLButtonElement | HTMLSelectElement | HTMLInputElement
type Button = HTMLButtonElement
type Size = 'md' | 'lg'
const ink = 'text-white'
const icons: Record<string, typeof PlayIcon> = {
  play: PlayIcon,
  pause: PauseIcon,
  prev: SkipBackIcon,
  next: SkipForwardIcon,
  speaker: VolumeHighIcon,
  mute: VolumeMute01Icon,
  repeat: RepeatIcon,
  plus: Add01Icon,
  minus: Remove01Icon,
  fit: ArrowLeftRightIcon,
  expand: ArrowExpand01Icon,
  undo: Undo02Icon,
  sliders: Settings02Icon,
  settings: Settings01Icon,
  open: FolderOpenIcon,
  mic: Mic01Icon,
  computer: ComputerIcon,
  clickBeat: MetronomeIcon,
  flag: Flag01Icon,
  phones: HeadphonesIcon,
  pen: Edit02Icon,
  rail: SidebarLeft01Icon,
  appearance: Layers01Icon,
  history: Clock01Icon,
  globe: Globe02Icon,
  refresh: RefreshIcon,
  folder: FolderOpenIcon,
  pick: FolderOpenIcon,
  export: Download01Icon,
  miniWin: MinimizeScreenIcon,
  follow: AlignHorizontalCenterIcon,
  close: Cancel01Icon,
  clean: MagicWand01Icon,
  preview: MusicNote01Icon,
}
const vi = () => document.documentElement.lang === 'vi'
const label = (e: Source) =>
  e.ariaLabel || e.title || e.textContent?.trim() || e.closest('label')?.textContent?.trim() || e.id
const active = (e: Source) => e.getAttribute('aria-pressed') === 'true'
const emit = (e: Source, type = 'change') => e.dispatchEvent(new Event(type, { bubbles: true }))
const all = (query: string, container: ParentNode = document) =>
  Array.from(container.querySelectorAll<Source>(query))
const id = (name: string) => document.getElementById(name) as Source
const nameOf = (e: Button) => e.textContent?.trim() || ''
const glyph = (e: Button) => {
  if (e.dataset.win) {
    const icon =
      e.dataset.win === 'min'
        ? Remove01Icon
        : e.dataset.win === 'close'
          ? Cancel01Icon
          : document.documentElement.classList.contains('maximized')
            ? Copy01Icon
            : SquareIcon
    return <HugeiconsIcon icon={icon} />
  }
  const key = e.dataset.use
    ? 'open'
    : e.id === 'play' && e.dataset.state === 'true'
      ? 'pause'
      : e.id === 'fullRoll' && active(e)
        ? 'miniWin'
        : e.dataset.stem === 'batch'
          ? 'clean'
          : e.dataset.act === 'mute' && Number(id('vol').value) === 0
            ? 'mute'
            : e.dataset.icon || e.dataset.six || e.dataset.stem || e.dataset.act || ''
  return icons[key] ? <HugeiconsIcon icon={icons[key]} /> : undefined
}

// Each command keeps its established editor binding. React owns the visible controls.
// Observe only the command's own state, never the playback canvases or time labels.
let labelId = 0
const bound = new Map<Source, { host: HTMLElement; sync: () => void; dispose: () => void }>()
function mount(list: Source[], kind: string, render: () => ReactNode) {
  const first = list[0]
  if (!first || bound.has(first)) return
  const host = document.createElement('span')
  host.className = 'lg-ui lg-' + kind
  host.dataset.control = first.id || first.dataset.act || first.dataset.icon || kind
  // Keep the native label tied to its original field. Otherwise clicking a menu
  // option inside the label re-activates the first button and opens it again.
  if (first instanceof HTMLSelectElement || first instanceof HTMLInputElement) {
    const label = first.closest('label')
    if (label) {
      if (!first.id) first.id = 'studio-field-' + ++labelId
      label.htmlFor = first.id
    }
  }
  first.before(host)
  const root = createRoot(host)
  let disposed = false
  function sync() {
    if (disposed) return
    host.hidden = list.every((e) => e.hidden)
    root.render(render())
  }
  const observer = new MutationObserver((records) => {
    if (
      records.some(
        (r) => r.type !== 'attributes' || r.oldValue !== (r.target as Element).getAttribute(r.attributeName!),
      )
    )
      sync()
  })
  for (const e of list) {
    e.classList.add('editor-command')
    observer.observe(e, {
      subtree: true,
      childList: true,
      characterData: true,
      attributes: true,
      attributeOldValue: true,
      attributeFilter: [
        'disabled',
        'hidden',
        'aria-label',
        'aria-pressed',
        'title',
        'placeholder',
        'data-state',
        'selected',
        'data-id',
        'checked',
      ],
    })
    e.addEventListener('change', sync)
    bound.set(e, {
      host,
      sync,
      dispose() {
        if (disposed) return
        disposed = true
        observer.disconnect()
        for (const x of list) {
          bound.delete(x)
          x.removeEventListener('change', sync)
        }
        root.unmount()
        host.remove()
      },
    })
  }
  sync()
}
function group(query: string, kind: string, size: Size = 'lg', vertical = false) {
  const buttons = all(query) as Button[]
  mount(buttons, kind, () => {
    const items = buttons.filter((e) => !e.hidden)
    return (
      <GlassButtonGroup
        aria-label={items.map(label).join(', ')}
        size={size}
        material="clear"
        tint={0.02}
        orientation={vertical ? 'vertical' : 'horizontal'}
        className={ink + (vertical ? ' w-full' : '')}
      >
        {items.map((e, i) => {
          const ico = glyph(e),
            word = !ico || vertical
          return (
            <Fragment key={i}>
              {i > 0 &&
                (vertical || e.id === 'loop' || e.dataset.tempo === 'beat' || e.dataset.act === 'tools') && (
                  <GlassButtonGroupSeparator />
                )}
              <GlassButtonGroupItem
                title={label(e)}
                aria-label={label(e)}
                disabled={e.disabled}
                aria-pressed={e.hasAttribute('aria-pressed') ? active(e) : undefined}
                onClick={() => e.click()}
                className={vertical ? '!justify-start !px-4 !text-sm' : word ? '!px-2 !text-sm' : '!px-0'}
              >
                {ico}
                {word ? nameOf(e) : null}
              </GlassButtonGroupItem>
            </Fragment>
          )
        })}
      </GlassButtonGroup>
    )
  })
}
function tabs(container: Element, attr: string, size: Size = 'lg') {
  const attribute = attr === 'sixMethod' ? 'six-method' : attr
  const items = all('[data-' + attribute + ']', container) as Button[]
  mount(items, 'tabs', () => {
    const available = items.filter((e) => !e.hasAttribute('data-inactive'))
    if (!available.length) return null
    const options = available.map((e) => ({
      value: e.dataset[attr]!,
      label: e.firstChild?.nodeType === 3 ? e.firstChild.textContent : nameOf(e),
      'aria-label': label(e),
    }))
    return (
      <GlassTabs
        orientation={attr === 'view' || attr === 'sixMethod' ? 'vertical' : 'horizontal'}
        options={options}
        aria-label={options.map((x) => x.label).join(', ')}
        size={size}
        value={(items.find(active) || items[0]).dataset[attr]!}
        highlightClassName="crystal-selection"
        onValueChange={(v) => items.find((x) => x.dataset[attr] === v)?.click()}
      />
    )
  })
}
function button(e: Button, size: Size) {
  if (e.id === 'saveMidi') {
    mount([e], 'save', () => (
      <GlassActionButton
        data-out="roll"
        size="lg"
        material="clear"
        tint={0.02}
        className={ink}
        title={label(e)}
        disabled={e.disabled}
        resetAfter={800}
        onAction={() => (window as any).saveMidi()}
        onActionError={(window as any).error}
        icon={<HugeiconsIcon icon={Download01Icon} />}
      >
        {nameOf(e)}
      </GlassActionButton>
    ))
    return
  }
  mount([e], 'button', () => {
    const icon = glyph(e)
    const word =
      !icon ||
      e.matches(
        '#lang,[data-act=system],.emptyBody button,.primary,[data-clip],.sixFoot button,[data-stem=batch],[data-stem=wav], [data-stem=midi]',
      )
    return (
      <GlassButton
        type="button"
        aria-label={label(e)}
        title={label(e)}
        material="clear"
        tint={0.02}
        size={size}
        icon={icon}
        iconPosition="start"
        className={ink + (word ? ' !px-4 !text-sm' : size === 'lg' ? ' w-12 !px-0' : ' w-10 !px-0')}
        aria-pressed={e.hasAttribute('aria-pressed') ? active(e) : undefined}
        disabled={e.disabled}
        data-out={e.dataset.out}
        data-id={e.dataset.id}
        onClick={() => e.click()}
      >
        {word ? nameOf(e) : null}
      </GlassButton>
    )
  })
}
function toggle(e: Button) {
  mount([e], 'toggle', () => (
    <span title={label(e)} className="flex items-center gap-2 text-xs text-zinc-300">
      {e.id === 'pinTop' ? <HugeiconsIcon icon={PinIcon} /> : e.id === 'clickBeat' ? null : nameOf(e)}
      <Switch
        checked={active(e)}
        disabled={e.disabled}
        size="sm"
        label={label(e)}
        color="#73737b"
        onChange={() => e.click()}
      />
    </span>
  ))
}
function Choice({ e }: { e: HTMLSelectElement }) {
  const options = Array.from(e.options).map((opt) => ({
    value: opt.value,
    label: (
      <span title={opt.text} className="block min-w-0 truncate">
        {opt.text}
      </span>
    ),
    disabled: opt.disabled,
  }))
  const title =
    e.ariaLabel ||
    e.labels?.[0]?.firstChild?.textContent?.trim() ||
    e.title ||
    e.dataset.field ||
    e.id ||
    'Mode'
  return (
    <>
      {e.id === 'scaleMode' && (
        <Switch
          label={title}
          checked={e.value !== 'off'}
          size="sm"
          color="#71717a"
          onChange={(checked) => {
            e.value = checked ? 'snap' : 'off'
            emit(e)
          }}
        />
      )}
      <GlassSelect
        className="!w-full min-w-0 [&_button]:!text-[13px] [&_button]:!px-4"
        label={<span className="sr-only">{title}</span>}
        value={e.value}
        options={options}
        disabled={e.disabled}
        onValueChange={(value) => {
          if (value !== null && value !== e.value) {
            e.value = value
            emit(e)
            bound.get(e)?.sync()
          }
        }}
      />
    </>
  )
}
function Finder({ e }: { e: HTMLInputElement }) {
  const [value, set] = useState(e.value)
  return (
    <GlassInput
      material="clear"
      tint={0.02}
      className={'w-full ' + ink}
      size="lg"
      inputClassName="!text-[13px]"
      disabled={e.disabled}
      start={<HugeiconsIcon icon={Search01Icon} />}
      aria-label={e.placeholder}
      placeholder={e.placeholder}
      value={value}
      clearLabel={vi() ? 'Xóa' : 'Clear'}
      onValueChange={(v) => {
        set(v)
        e.value = v
        emit(e, 'input')
      }}
    />
  )
}
let scrubDragging = false
function Rail({ e }: { e: HTMLInputElement | HTMLSelectElement }) {
  const select = e instanceof HTMLSelectElement
  const value = select ? e.selectedIndex : +e.value
  const [draft, update] = useState<number | null>(null)
  const pending = useRef<number | null>(null)
  const n = draft ?? value
  const title = select ? e.parentElement!.querySelector('[data-t]')!.textContent! : label(e)
  function finish() {
    if (select && pending.current !== null) {
      e.selectedIndex = pending.current
      pending.current = null
      update(null)
      emit(e)
    }
  }
  useEffect(() => {
    if (!select) return
    window.addEventListener('pointerup', finish)
    window.addEventListener('pointercancel', finish)
    return () => {
      window.removeEventListener('pointerup', finish)
      window.removeEventListener('pointercancel', finish)
    }
  }, [e])
  return (
    <span
      className="block w-full"
      inert={e.disabled}
      title={e.title}
      onPointerDownCapture={() => {
        if (e.id === 'scrub') {
          scrubDragging = true
          e.dispatchEvent(new PointerEvent('pointerdown'))
        }
      }}
      onKeyUp={finish}
      onBlur={finish}
    >
      {select && (
        <span className="mb-1 flex items-center justify-between text-xs text-zinc-400">
          {title}
          <b className="text-white">{e.options[n]?.text}</b>
        </span>
      )}
      <RangeSlider
        value={n}
        label={title}
        showValue={false}
        restFrost={0.73}
        color="#afb4bf"
        size="sm"
        min={select ? 0 : +e.min}
        max={select ? e.options.length - 1 : +e.max}
        step={select ? 1 : +e.step || 1}
        onChange={(v) => {
          if (select) {
            pending.current = v
            update(v)
          } else {
            e.value = String(v)
            emit(e, 'input')
            bound.get(e)?.sync()
          }
        }}
      />
    </span>
  )
}
function field(e: Source) {
  if (bound.has(e) || e.closest('.lg-ui')) return
  if (e instanceof HTMLSelectElement) {
    if (['speed', 'pitch', 'shift'].includes(e.id)) mount([e], 'dial', () => <Rail e={e} />)
    else mount([e], 'choice', () => <Choice e={e} />)
  } else if (e instanceof HTMLInputElement) {
    if (e.type === 'search') mount([e], 'finder', () => <Finder e={e} />)
    if (e.type === 'range') mount([e], 'range', () => <Rail e={e} />)
    if (e.type === 'radio' || e.type === 'checkbox')
      mount([e], 'check', () => {
        const title = e.ariaLabel || e.title || e.closest('label')?.innerText || e.id
        const props = {
          checked: e.checked,
          disabled: e.disabled,
          label: title,
          size: 'sm' as const,
          color: '#73737c',
          onChange: (v: boolean) => {
            if (e.checked !== v) e.click()
          },
        }
        return e.matches('[data-model],[data-six-id],[data-pick],[name=track],.cleanup input') ? (
          <Checkbox {...props} shape={e.type === 'radio' ? 'circle' : 'rounded'} />
        ) : (
          <Switch {...props} />
        )
      })
  } else if (e.matches('.abMode,#pinTop,#clickBeat')) toggle(e)
  else
    button(
      e,
      e.closest('.splitOptions,.filters,.uvResult,.sixSearch,.sixInstall,.syncCluster,.uvFields')
        ? 'lg'
        : 'md',
    )
}
export function upgradeFields(container: Element) {
  if (!container || container.closest('.lg-ui')) return
  const choices = container.querySelector('[data-view]')?.parentElement
  if (choices) tabs(choices, 'view', 'md')
  const methods = container.querySelector('.sixMethods')
  if (methods) tabs(methods, 'sixMethod', 'md')
  for (const e of all('input,select,button', container)) {
    if (e.matches('[data-six-method],[data-view],#uvLog,#accept,.key,[data-act=close]')) continue
    field(e)
  }
}
export function mountControls() {
  // Separate command surfaces must not subtract each other's edges, even
  // when a scrolling row moves behind the sticky mixer header or transport.
  COHESION.on = false
  setGlassTempo('quick')
  const tooltip = document.getElementById('tip')!
  const content = document.createElement('span')
  content.className = 'lg-ui'
  tooltip.append(content)
  createRoot(content).render(
    <GlassCard live tint={0.78} className="rounded-2xl px-4 py-2 text-xs font-semibold">
      <span data-readout="" />
    </GlassCard>,
  )
  group('#library > :is(.openFile,.record,#recordOut)', 'import', 'md', true)
  group('.transport button', 'transport')
  group('#caption [data-win]', 'window', 'md')
  for (const e of all('.brand [data-act=rail], .railToggle')) button(e as Button, 'md')
  const appearance = document.createElement('button')
  appearance.id = 'appearance'
  appearance.dataset.act = 'appearance'
  appearance.dataset.icon = 'appearance'
  id('pinTop').before(appearance)
  const reflect = () => {
    const clear = document.documentElement.dataset.glass === 'clear'
    appearance.title = clear
      ? vi()
        ? 'Bật nền tối đặc'
        : 'Use Solid Dark'
      : vi()
        ? 'Bật Liquid Glass'
        : 'Use Liquid Glass'
    appearance.setAttribute('aria-pressed', String(clear))
  }
  reflect()
  new MutationObserver(reflect).observe(document.documentElement, { attributeFilter: ['data-glass', 'lang'] })
  button(appearance, 'md')
  group('#timing [data-tempo]', 'tempo')
  group('#fullRoll,#undo,nav [data-act=tools]', 'edit')
  group('#follow,#roman,.waveBar [data-act^=zoom],.waveBar [data-act=fit]', 'zoom')
  tabs(document.querySelector('.tabs')!, 'tab')
  tabs(document.querySelector('#uvrEngine')!, 'engine')
  tabs(document.querySelector('.seg')!, 'inst', 'md')
  for (const e of all('#pinTop,#clickBeat,#search,#mode,#bus,#gridSnap,#source,footer input,footer select'))
    field(e)
  for (const e of all('#saveMidi,#monitor,#unit,.volume button,#micCompact')) button(e as Button, 'lg')
  for (const e of all(
    '#miniWin,.railTitle button,.railBase button,#empty .actions button,#inspector [data-act],#voiceHear,#job button',
  ))
    button(e as Button, 'md')
  const sync = (name: string) => bound.get(id(name))?.sync()
  const refresh = () => {
    ;['mode', 'source', 'gridSnap', 'bus', 'speed', 'pitch', 'shift', 'vol'].forEach(sync)
    const preset = document.querySelector<HTMLSelectElement>('[data-field=preset]')
    if (preset) bound.get(preset)?.sync()
  }
  Object.assign(window, {
    syncScrub: () => sync('scrub'),
    syncGlassRanges: () => {
      sync('vol')
      bound.get(document.querySelector('[data-act=mute]')!)?.sync()
    },
    refreshGlass: refresh,
  })
  for (const type of ['pointerup', 'pointercancel', 'blur'])
    window.addEventListener(type, () => {
      if (scrubDragging) {
        scrubDragging = false
        id('scrub').dispatchEvent(new Event('pointerup'))
      }
    })
  // Chord replacements are regenerated on chord changes. Keep one surface for all suggestions.
  const suggestions = id('suggestions')
  const bindSuggestions = () => group('#suggestions > button[data-suggest]', 'suggest', 'md')
  new MutationObserver(bindSuggestions).observe(suggestions, { childList: true })
  bindSuggestions()
  for (const name of ['mixer', 'uvr', 'uvr6']) {
    const el = id(name)
    const populate = () => {
      if (el.hidden) return
      upgradeFields(el)
      if (name === 'mixer' && el.querySelector('.stemWave'))
        requestAnimationFrame(() => (window as any).redraw())
    }
    const observer = new MutationObserver((records) => {
      if (
        records.some((r) =>
          r.type === 'attributes'
            ? r.target === el
            : Array.from(r.addedNodes).some((n) => n instanceof Element && !n.closest('.lg-ui')),
        )
      )
        populate()
    })
    observer.observe(el, { childList: true, subtree: true, attributes: true, attributeFilter: ['hidden'] })
    populate()
  }
  // Dispose control roots as virtualized rows and modal contents leave the document.
  const sweep = new MutationObserver((records) => {
    if (
      !records.some((r) =>
        Array.from(r.removedNodes).some(
          (n) =>
            n instanceof Element &&
            (!n.parentElement || !n.isConnected) &&
            (n.classList.contains('editor-command') || n.querySelector('.editor-command')),
        ),
      )
    )
      return
    for (const [e, b] of bound) if (!e.isConnected || !b.host.isConnected) b.dispose()
  })
  sweep.observe(document.body, { childList: true, subtree: true })
  document.addEventListener('change', (e) => {
    if (e.target instanceof Element && e.target.classList.contains('editor-command')) {
      for (const [n, b] of bound) if (n instanceof HTMLInputElement && n.type === 'checkbox') b.sync()
    }
  })
}
