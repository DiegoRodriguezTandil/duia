export const dinero = (n: number) => '$' + Math.round(n).toLocaleString('es-AR')

export const mayus = (s: string) => s.charAt(0).toUpperCase() + s.slice(1)

export const NOMBRE_CATEGORIA: Record<string, string> = {
  saco: 'Saco', camisa: 'Camisa', pantalon: 'Pantalón', vestido: 'Vestido',
  falda: 'Falda', blusa: 'Blusa', zapatos: 'Zapatos', corbata: 'Corbata',
}

// Claves de evento del contrato (backend/app/contrato.py: EVENTOS)
export const NOMBRE_EVENTO: Record<string, string> = {
  casamiento_dia: 'Casamiento de día', casamiento_noche: 'Casamiento de noche', cumpleanos: 'Cumpleaños',
  evento_corporativo: 'Evento corporativo', fiesta_casual: 'Fiesta casual', gala: 'Gala',
  graduacion: 'Graduación', bautismo: 'Bautismo', otro: 'Otro',
}
