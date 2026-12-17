import type { Plugin } from 'vite'

// The SDK draws an opaque copy of the sampled page even at tint=0. That copy
// cannot contain Windows Acrylic (or an open, top-layer dialog). Composite
// the curved reflection over the actual compositor instead. Work in premultiplied
// alpha, before antialiasing, to keep the rounded outline and outside shadow.
// Full-size sheets and expanded menus retain the SDK's readable frosted surface.
const composite = `
  float pxWidth = max(uDevicePx, 0.001);
  float line = 1.0 - smoothstep(0.0, 1.12, abs(dist / pxWidth + 0.76));
  float facingKey = max(0.0, dot(dir, vec2(-0.57, -0.82)));
  float glint = line * (0.20 + 0.54 * facingKey + 0.13 * facing);
  float curve = 1.0 - smoothstep(0.0, 3.8 * pxWidth, abs(dist));
  float shine = clamp(glint + white + 0.025 * glowHere, 0.0, 0.94);
  float refraction = 0.012 + 0.24 * curve;
  vec3 sampleRGB = clamp(glass, 0.0, 1.0);
  vec4 lens = mix(vec4(sampleRGB * refraction, refraction), vec4(1.0), shine);
  float sheet = smoothstep(0.04, 0.32, frostCover);
  vec4 col = mix(outsideCol, mix(lens, vec4(sampleRGB, 1.0), sheet), mask * cover);
`

function replaceOnce(source: string, anchor: string, replacement: string) {
  if (source.split(anchor).length !== 2) throw Error('Recheck glass integration at ' + anchor)
  return source.replace(anchor, replacement)
}

export function studioLight(): Plugin {
  return {
    name: 'harmonia-studio-light',
    enforce: 'pre',
    transform(source, id) {
      const base = '/components/liquid-glass/'
      // Select/Popover use GlassPopupAnchor instead of a material prop.
      if (id.endsWith(base + 'glass-popup.tsx'))
        return replaceOnce(source, 'const TINT = 0.6', 'const TINT = 0.02')
      const main = id.endsWith(base + 'engine.ts')
      if (!main && !id.endsWith(base + 'controls/glass/runtime.ts')) return
      const init = main ? '  if (!gl) return null' : '  const gl = context'
      const code = replaceOnce(
        source,
        init,
        init + '\n  gl.clearColor(0, 0, 0, 0)\n  gl.clear(gl.COLOR_BUFFER_BIT)',
      )
      if (main)
        return replaceOnce(
          code,
          '  vec4 col = mix(outsideCol, vec4(clamp(glass, 0.0, 1.0), 1.0), mask * cover);',
          composite,
        )
      // Retain the underside of the small white slider and switch thumbs.
      const edge = '  // The edge of the lens, one pixel soft'
      return replaceOnce(
        code,
        edge,
        '  glass *= 1.0 - 0.27 * uFrost * smoothstep(0.2, 1.0, local.y / max(uHalf.y, 0.001));\n' + edge,
      )
    },
  }
}
