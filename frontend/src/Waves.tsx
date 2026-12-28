import { useEffect, useRef } from 'react'

// Sample overlapping curves once per resize. The mesh needs no animation loop.
export function Waves() {
  const ref = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    const canvas = ref.current!
    const ctx = canvas.getContext('2d')!
    function paint() {
      const w = canvas.clientWidth,
        h = canvas.clientHeight
      const d = Math.min(window.devicePixelRatio, 2)
      canvas.width = w * d
      canvas.height = h * d
      ctx.scale(d, d)
      const glow = ctx.createLinearGradient(0, 0, w, 0)
      ;[
        '#95f565',
        '#c3ff65',
        '#598c28',
        '#94d84b',
        '#deff86',
        '#8ac34d',
      ].forEach((c, i) => glow.addColorStop(i / 5, c))
      ctx.strokeStyle = glow
      ctx.fillStyle = glow
      for (let row = 0; row < 105; row++) {
        const t = row / 104
        const ridge = Math.pow(Math.cos(t * Math.PI * 2), 8)
        ctx.beginPath()
        for (let x = 0; x <= w + 3; x += 3) {
          const u = x / w
          const a = 2 * Math.PI * (u * 1.55 + t * 0.55)
          const b = 2 * Math.PI * (u * 2.45 - t * 0.33)
          const y =
            h *
            (0.4 +
              0.43 * t -
              0.24 * Math.sin(a) -
              0.115 * Math.sin(b) -
              0.055 * Math.cos(a * 2.8 - t * 4))
          if (row % 3 === 0 && x % 6 === 0) {
            ctx.globalAlpha = 0.24 + 0.52 * ridge
            ctx.fillRect(x, y, 1.25, 1.25)
          }
          ctx.lineTo(x, y)
        }
        ctx.globalAlpha = 0.095 + 0.27 * ridge
        ctx.lineWidth = 0.65
        ctx.stroke()
      }
    }
    const observer = new ResizeObserver(paint)
    observer.observe(canvas)
    return () => observer.disconnect()
  }, [])
  return <canvas className="waves" aria-hidden="true" ref={ref} />
}
