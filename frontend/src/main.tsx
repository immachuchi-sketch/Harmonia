import { createRoot } from 'react-dom/client'
import { useLayoutEffect } from 'react'
import { mountControls, upgradeFields } from './controls'
import { mountOverlays } from './overlays'
import markup from '../../ui/index.html?raw'
import './theme.css'

const template = markup.split('<body>')[1].split('<script>')[0]
function Workstation() {
  useLayoutEffect(() => {
    Object.assign(window, {
      upgradeFields,
      mountControls: () => {
        mountControls()
        mountOverlays()
      },
    })
    // The native backdrop can change without resizing the WebView. Invalidate
    // the kit's page sample after both CSS variables and the DWM mode settle.
    let frame = 0
    const surface = new MutationObserver(() => {
      cancelAnimationFrame(frame)
      frame = requestAnimationFrame(() => window.dispatchEvent(new Event('resize')))
    })
    surface.observe(document.documentElement, { attributeFilter: ['data-glass', 'data-desktop'] })
    const app = document.createElement('script')
    app.src = './editor.js'
    document.head.append(app)
    return () => {
      surface.disconnect()
      cancelAnimationFrame(frame)
    }
  }, [])
  // Canvas editors own their pixel buffers and scroll windows between React commits.
  return <div className="contents min-h-0" dangerouslySetInnerHTML={{ __html: template }} />
}
createRoot(document.getElementById('desktop')!).render(<Workstation />)
