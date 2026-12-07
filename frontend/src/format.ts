export const dinero = (n: number) => '$' + Math.round(n).toLocaleString('es-AR')

export const mayus = (s: string) => s.charAt(0).toUpperCase() + s.slice(1)

export const NOMBRE_CATEGORIA: Record<string, string> = {
  saco: 'Saco', camisa: 'Camisa', pantalon: 'Pantalón', vestido: 'Vestido',
  falda: 'Falda', blusa: 'Blusa', zapatos: 'Zapatos', corbata: 'Corbata',
}
