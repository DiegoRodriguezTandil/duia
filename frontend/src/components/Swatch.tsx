// Siluetas simples por categoría (sin fotos: el catálogo es ficticio)
const PATHS: Record<string, string> = {
  saco: 'M30 10 L42 6 L50 34 L58 6 L70 10 L86 20 L93 72 L81 74 L78 42 L77 94 L23 94 L22 42 L19 74 L7 72 L14 20 Z',
  camisa: 'M34 8 L44 6 Q50 14 56 6 L66 8 L86 20 L92 48 L80 51 L76 34 L76 94 L24 94 L24 34 L20 51 L8 48 L14 20 Z',
  blusa: 'M34 8 L44 6 Q50 14 56 6 L66 8 L86 20 L92 48 L80 51 L76 34 L76 94 L24 94 L24 34 L20 51 L8 48 L14 20 Z',
  pantalon: 'M26 6 L74 6 L80 94 L58 94 L50 34 L42 94 L20 94 Z',
  zapatos: 'M8 62 Q10 46 32 48 L52 53 Q84 56 92 66 L92 74 L8 74 Z',
  vestido: 'M38 6 L62 6 L60 30 L76 94 L24 94 L40 30 Z',
  falda: 'M34 20 L66 20 L84 90 L16 90 Z',
  corbata: 'M44 6 L56 6 L53 22 L61 70 L50 94 L39 70 L47 22 Z',
}
const DETALLE: Record<string, string> = {
  saco: 'M42 6 L50 50 L58 6 M50 50 L50 94',
  camisa: 'M50 12 L50 94',
  blusa: 'M50 12 L50 94',
  pantalon: 'M50 6 L50 34',
  zapatos: 'M30 52 Q40 58 52 54',
  vestido: 'M50 6 L50 40',
  falda: 'M34 20 L26 90 M66 20 L74 90',
  corbata: 'M47 22 L53 22',
}

export default function Swatch({ categoria, color }: { categoria: string; color: string }) {
  const c = PATHS[categoria] ? categoria : 'camisa'
  return (
    <svg className="sw" viewBox="0 0 100 100" aria-hidden="true">
      <path className="sil" d={PATHS[c]} fill={color} />
      <path className="det" d={DETALLE[c]} />
    </svg>
  )
}
