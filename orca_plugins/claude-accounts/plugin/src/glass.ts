/** Bends what scrolls behind the toolbar near its rim, the way Liquid Glass does. The rest of the material is in panel-style.ts. */
const RIM = 11 // how far the bend reaches in from the edge, px
const BEND = 26 // strongest shift, px

/** Red and green say how far each pixel looks inward; 128 means straight through. */
function rimMap(w: number, h: number): string {
  const c = document.createElement('canvas')
  c.width = w
  c.height = h
  const ctx = c.getContext('2d')!
  const img = ctx.createImageData(w, h)
  const r = h / 2
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const px = x + 0.5, py = y + 0.5
      // The toolbar is a capsule: distance and direction are taken from its centre line.
      const dx = px - Math.min(Math.max(px, r), w - r), dy = py - r
      const len = Math.hypot(dx, dy) || 1
      const near = Math.min(1, Math.max(0, 1 - (r - len) / RIM))
      const pull = near * near * 127
      img.data.set([128 - (dx / len) * pull, 128 - (dy / len) * pull, 128, 255], (y * w + x) * 4)
    }
  }
  ctx.putImageData(img, 0, 0)
  return c.toDataURL()
}

/** Without this the toolbar keeps its plain blur, so any failure here is harmless. */
export function addLens(bar: HTMLElement): void {
  const w = Math.round(bar.offsetWidth), h = Math.round(bar.offsetHeight)
  if (!w || !h) return
  const url = rimMap(w, h)
  const probe = new Image()
  probe.onload = () => {
    document.body.insertAdjacentHTML('beforeend', `<svg width="0" height="0" style="position:absolute" aria-hidden="true"><filter id="lens" x="0" y="0" width="${w}" height="${h}" filterUnits="userSpaceOnUse" color-interpolation-filters="sRGB">
      <feImage href="${url}" x="0" y="0" width="${w}" height="${h}" preserveAspectRatio="none" result="rim"/><feDisplacementMap in="SourceGraphic" in2="rim" scale="${BEND}" xChannelSelector="R" yChannelSelector="G"/></filter></svg>`)
    document.documentElement.classList.add('lens')
  }
  probe.src = url
}
