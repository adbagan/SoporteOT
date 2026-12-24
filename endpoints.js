// Endpoints de la API que usa la aplicación.
// Cada nombre queda disponible en la aplicación como /api/<nombre>.
//   ruta:     dirección relativa a API_URL (del archivo .env). Vacía = la misma API_URL.
//   paginado: true si la respuesta es { data, nextCursor } y hay que juntar las páginas.
//
// Para agregar uno, copia la línea de ejemplo, quita las // y cambia el nombre:
module.exports = {
  tickets: { ruta: '', paginado: true },
  // usuarios: { ruta: 'users', paginado: true },   // -> .../api/v1/users
};
