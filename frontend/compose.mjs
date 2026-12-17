// Keep the audio editor's canvas, command dispatch and keyboard bindings together.
import { readFileSync, writeFileSync, cpSync } from 'node:fs'
const sources = 'app visual arrange panels midi tracks playlist uvr uvr6 producer sync actions'.split(' ')
const load = (name) => readFileSync('../ui/' + name, 'utf8')
const style = 'app optics studio producer sync uvr6'
  .split(' ')
  .map((name) => load(name + '.css'))
  .join('\n')
writeFileSync('../dist/editor.js', sources.map((name) => load(name + '.js')).join('\n;\n'))
// Legacy selectors such as button:active must never restyle SDK children or popup portals.
const scope =
  '@layer editor{ @scope (:root) to (.lg-ui, [data-glass-host], [data-glass-popup], [data-glass-skip], .lg-dialog, .lg-tool-popup) {\n' +
  style.replaceAll(':root', ':scope') +
  '\n}}'
writeFileSync(
  '../dist/editor.css',
  scope +
    '\n' +
    ['studio', 'uvr-switch', 'crystal', 'surfaces']
      .map((name) => readFileSync('src/' + name + '.css', 'utf8'))
      .join('\n'),
)
const index = '../dist/index.html'
writeFileSync(
  index,
  readFileSync(index, 'utf8').replace('</head>', '<link rel="stylesheet" href="./editor.css"></head>'),
)
cpSync('../licenses/Liquid-Glass-MIT.txt', '../dist/Liquid-Glass-MIT.txt')
