import { useEffect, useLayoutEffect, useReducer, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { createPortal, flushSync } from 'react-dom'
import { HugeiconsIcon } from '@hugeicons/react'
import {
  FolderDownloadIcon,
  MetronomeIcon,
  MoreHorizontalIcon,
  SlidersHorizontalIcon,
} from '@hugeicons/core-free-icons'
import { GlassButton } from '@/components/liquid-glass/glass-button'
import { GlassButtonGroup, GlassButtonGroupItem } from '@/components/liquid-glass/glass-button-group'
import {
  GlassDialog,
  GlassDialogContent,
  GlassDialogFooter,
  GlassDialogTitle,
} from '@/components/liquid-glass/glass-dialog'
import {
  GlassDropdownMenu,
  GlassDropdownMenuContent,
  GlassDropdownMenuItem,
  GlassDropdownMenuSeparator,
  GlassDropdownMenuTrigger,
} from '@/components/liquid-glass/glass-dropdown-menu'
import {
  GlassPopover,
  GlassPopoverContent,
  GlassPopoverDescription,
  GlassPopoverTitle,
  GlassPopoverTrigger,
} from '@/components/liquid-glass/glass-popover'
import { GlassToaster, toast } from '@/components/liquid-glass/glass-toast'
import { Switch } from '@/components/liquid-glass/controls/Switch'
import './overlays.css'

type Studio = Window & {
  upgradeFields: (element: HTMLElement) => void
  studioTools: {
    midiTools: (target: HTMLElement) => void
    beatTools: (target: HTMLElement) => void
    exportDialog: (format: string) => void
  }
}
const studio = window as unknown as Studio
const element = <T extends HTMLElement = HTMLElement>(selector: string) =>
  document.querySelector<T>(selector)!
const local = (vi: string, en: string) => (document.documentElement.lang === 'vi' ? vi : en)

// The song editor owns the asynchronous command state. Observe the command and
// its label only, so clock and waveform updates never repaint a popup.
function useCommand(command: HTMLButtonElement) {
  const [, refresh] = useReducer((n) => n + 1, 0)
  useLayoutEffect(() => {
    const observer = new MutationObserver(refresh)
    observer.observe(command, { attributeFilter: ['aria-pressed', 'title', 'disabled'] })
    return () => observer.disconnect()
  }, [command])
  return {
    title: command.title,
    active: command.getAttribute('aria-pressed') === 'true',
    disabled: command.disabled,
  }
}

function upgradeAfterBinding(host: HTMLElement) {
  // The editor attaches field handlers and applies saved/default values in the
  // same tick after inserting the markup. Mirror those final values.
  queueMicrotask(() => {
    if (host.isConnected) studio.upgradeFields(host)
  })
}

function EditorDialog({ dialog }: { dialog: HTMLDialogElement }) {
  const slot = useRef<HTMLDivElement>(null)
  const form = dialog.querySelector('form')!
  const fields = element('#fields')
  const accept = element<HTMLButtonElement>('#accept')
  const cancel = element<HTMLButtonElement>('.buttons [data-act=close]')
  const [, update] = useReducer((n) => n + 1, 0)
  useLayoutEffect(() => {
    // Retain the original form for native validation, Enter, submit and close
    // listeners (notably the WASAPI and microphone cancellation callbacks).
    // Only GlassDialog enters the top layer and manages focus.
    slot.current!.append(dialog)
    dialog.setAttribute('role', 'presentation')
    element('dialog form > .row').hidden = true
    element('dialog form > .buttons').hidden = true
    const observer = new MutationObserver(update)
    observer.observe(dialog, { attributeFilter: ['open'] })
    observer.observe(accept, { childList: true, attributeFilter: ['hidden', 'disabled'] })
    observer.observe(cancel, { childList: true })
    Object.assign(window, {
      openStudioModal() {
        cancel.textContent = local('Đóng', 'Close')
        dialog.open = true
        slot.current!.scrollTop = 0
        upgradeAfterBinding(fields)
        update()
      },
    })
    return () => observer.disconnect()
  }, [dialog, cancel, accept, fields])
  return (
    <GlassDialog
      open={dialog.open}
      onOpenChangeComplete={(open) => {
        if (!open) return
        // The dialog scales into place. Re-read the final bounds before
        // painting its waveform or sampling the glass controls inside it.
        window.dispatchEvent(new Event('resize'))
        if (fields.querySelector('#stylePreview')) {
          ;(window as Window & { stylePreview?: () => void }).stylePreview?.()
        }
      }}
      closeOnOutsidePress={!fields.querySelector('#micDevice, #systemClock')}
      onOpenChange={(next, event) => {
        if (next) return
        if (accept.disabled) event.cancel()
        else dialog.close()
      }}
    >
      <GlassDialogContent keepMounted className="lg-dialog" dim={0.48} tint={0.83}>
        <GlassDialogTitle>{element('#modalTitle').textContent}</GlassDialogTitle>
        <div className="lg-form-host min-h-0 overflow-y-auto" ref={slot} />
        <GlassDialogFooter className="crystal-actions">
          <GlassButton
            type="button"
            size="lg"
            material="clear"
            tint={0.02}
            className="text-white"
            disabled={accept.disabled}
            onClick={() => dialog.close()}
          >
            {cancel.textContent}
          </GlassButton>
          {!accept.hidden && (
            <GlassButton
              size="lg"
              material="clear"
              tint={0.02}
              className="text-white"
              disabled={accept.disabled}
              onClick={() => form.requestSubmit(accept)}
            >
              {accept.textContent}
            </GlassButton>
          )}
        </GlassDialogFooter>
      </GlassDialogContent>
    </GlassDialog>
  )
}

function ExportMenu({ button }: { button: HTMLButtonElement }) {
  const { title, disabled } = useCommand(button)
  const pack = useCommand(element<HTMLButtonElement>('#pack'))
  const formats = ['MIDI', 'MusicXML', 'Chord Sheet', 'JSON', 'CSV', 'TXT']
  return (
    <GlassDropdownMenu tempo="quick">
      <GlassButtonGroup size="lg" material="clear" tint={0.02} className="text-white" aria-label={title}>
        <GlassDropdownMenuTrigger asChild disabled={disabled}>
          <GlassButtonGroupItem aria-label={title} title={title} className="!px-0">
            <HugeiconsIcon icon={MoreHorizontalIcon} />
          </GlassButtonGroupItem>
        </GlassDropdownMenuTrigger>
      </GlassButtonGroup>
      <GlassDropdownMenuContent align="end">
        {formats.map((format) => (
          <GlassDropdownMenuItem
            key={format}
            onSelect={() => {
              requestAnimationFrame(() => studio.studioTools.exportDialog(format))
            }}
          >
            {format === 'Chord Sheet' ? local('Bảng hợp âm', format) : format}
          </GlassDropdownMenuItem>
        ))}
        <GlassDropdownMenuSeparator />
        <GlassDropdownMenuItem disabled={pack.disabled} onSelect={() => element('#pack').click()}>
          <HugeiconsIcon icon={FolderDownloadIcon} />
          FL Pack
        </GlassDropdownMenuItem>
      </GlassDropdownMenuContent>
    </GlassDropdownMenu>
  )
}

type Tool = 'beat' | 'clean' | 'grid' | 'pack'
type Control = { kind: Tool; button: HTMLButtonElement }
function EditorTools({ kind, button }: Control) {
  const slot = useRef<HTMLDivElement>(null)
  useLayoutEffect(() => {
    const host = slot.current!
    if (kind === 'grid') {
      // Keep the same beatgrid controller while the popover is folded, so
      // dragging a marker on the timeline always updates the same anchors.
      const box = element('#calibrate')
      const previous = box.parentElement!
      host.append(box)
      upgradeAfterBinding(box)
      return () => {
        previous.append(box)
      }
    }
    if (kind === 'clean') studio.studioTools.midiTools(host)
    if (kind === 'beat') studio.studioTools.beatTools(host)
    upgradeAfterBinding(host)
  }, [kind])
  return <div ref={slot} className="lg-tool-fields" aria-label={button.title} />
}

function ToolPopover({ button, kind }: Control) {
  const { title, active, disabled } = useCommand(button)
  const [open, setOpen] = useState(false)
  const pack = kind === 'pack',
    grid = kind === 'grid'
  const label = title.split('\n')[0]
  useEffect(() => {
    if (!open) return
    const close = () => setOpen(false)
    window.addEventListener('studio-close-tools', close)
    return () => window.removeEventListener('studio-close-tools', close)
  }, [open])
  return (
    <GlassPopover
      container={document.body}
      tempo="quick"
      onOpenChangeComplete={(opened) => {
        if (opened) window.dispatchEvent(new Event('resize'))
      }}
      open={open}
      onOpenChange={(value) => {
        if (value && grid && !active) button.click()
        setOpen(value)
      }}
    >
      <GlassPopoverTrigger
        aria-label={label}
        title={title}
        disabled={disabled}
        className={`!text-sm ${grid || pack ? '!px-4' : 'w-12 !px-0'}`}
      >
        {grid ? (
          active ? (
            'Sync'
          ) : (
            'Grid'
          )
        ) : pack ? (
          <>
            <HugeiconsIcon icon={FolderDownloadIcon} />
            <span className="lg-pack-label">FL Pack</span>
          </>
        ) : (
          <HugeiconsIcon icon={kind === 'beat' ? MetronomeIcon : SlidersHorizontalIcon} />
        )}
      </GlassPopoverTrigger>
      <GlassPopoverContent
        over="edge"
        side={kind === 'clean' ? 'top' : 'bottom'}
        align={grid ? 'center' : 'end'}
        className={`lg-tool-popup ${grid ? '!w-[25rem]' : '!w-[22rem]'}`}
      >
        <GlassPopoverTitle>{pack ? 'FL Pack' : label}</GlassPopoverTitle>
        {pack ? (
          <>
            <GlassPopoverDescription className="whitespace-pre-line">
              {title.split('\n').slice(1).join('\n')}
            </GlassPopoverDescription>
            <GlassButton
              type="button"
              size="md"
              material="clear"
              tint={0.02}
              className="text-white"
              disabled={disabled}
              onClick={() => {
                setOpen(false)
                button.click()
              }}
            >
              {local('Xuất gói FL Studio', 'Export FL Studio pack')}
            </GlassButton>
          </>
        ) : (
          <>
            {grid && (
              <Switch
                checked={active}
                theme="dark"
                color="#777780"
                label={local('Hiệu chỉnh trên sóng nhạc', 'Edit grid on waveform')}
                onChange={(enabled) => {
                  if (enabled !== active) button.click()
                  if (!enabled) setOpen(false)
                }}
              />
            )}
            <EditorTools kind={kind} button={button} />
          </>
        )}
      </GlassPopoverContent>
    </GlassPopover>
  )
}

function Notifications() {
  const name = local('Thông báo', 'Notifications')
  useLayoutEffect(() => {
    const source = element('#toast')
    source.setAttribute('aria-hidden', 'true')
    const observer = new MutationObserver(() => {
      const text = source.textContent
      if (!source.hidden && text) {
        if (text.startsWith('Tap ')) toast(text, { id: 'tap-tempo', duration: 2500 })
        else toast(text, { duration: 3600 })
      } else toast.dismiss('tap-tempo')
    })
    observer.observe(source, { childList: true, attributeFilter: ['hidden'] })
    Object.assign(window, {
      lgSaved: (text: string) => toast.success(text),
      lgJobDone(task: string) {
        if (['uvrStudio', 'uvr6Run', 'uvr', 'stems', 'demucs'].includes(task)) {
          toast.success(local('Đã tách stem', 'Stem separation complete'))
        }
        if (task === 'cleanup') toast.success(local('Đã làm sạch stem', 'Stem cleanup complete'))
      },
    })
    return () => observer.disconnect()
  }, [])
  return (
    <GlassToaster
      gather={false}
      offset={56}
      side="top"
      align="end"
      title={name}
      aria-label={name}
      labels={{ less: local('Thu gọn', 'Show less'), clear: local('Xóa', 'Clear') }}
    />
  )
}

export function mountOverlays() {
  const host = document.createElement('div')
  host.className = 'contents'
  document.body.append(host)
  const dialog = element<HTMLDialogElement>('dialog')
  const parking = document.createElement('div')
  parking.hidden = true
  parking.append(element('#calibrate'))
  host.before(parking)
  const tools = Object.entries({
    beat: '#beatMenu',
    grid: '#gridMode',
    clean: '#cleanMidi',
    pack: '#pack',
    export: '[data-act="export"]',
  }).map(([kind, selector]) => {
    const button = element<HTMLButtonElement>(selector)
    const target = document.createElement('span')
    target.className = `lg-ui lg-${kind} inline-flex shrink-0`
    button.before(target)
    button.classList.add('editor-command')
    button.hidden = true
    return { kind, target, button }
  })
  function Overlays() {
    const [, refresh] = useReducer((n) => n + 1, 0)
    useLayoutEffect(() => {
      const observer = new MutationObserver(() => {
        window.dispatchEvent(new Event('studio-close-tools'))
        refresh()
      })
      observer.observe(document.documentElement, { attributeFilter: ['lang'] })
      return () => observer.disconnect()
    }, [])
    return (
      <>
        {tools.map(({ kind, target, button }) =>
          createPortal(
            kind === 'export' ? (
              <ExportMenu button={button} />
            ) : (
              <ToolPopover button={button} kind={kind as Tool} />
            ),
            target,
            kind,
          ),
        )}
        <EditorDialog dialog={dialog} />
        <Notifications />
      </>
    )
  }
  Object.assign(window, { closeStudioTools: () => window.dispatchEvent(new Event('studio-close-tools')) })
  const root = createRoot(host)
  flushSync(() => root.render(<Overlays />))
}
