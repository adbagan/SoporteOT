// Toda la web en Vercel pasa por aquí (ver vercel.json) y usa la misma lógica que en Netlify.
import app from '../netlify/functions/app.mjs';

export default {
  fetch(req) {
    const url = new URL(req.url);
    const ruta = url.searchParams.get('ruta');
    if (ruta === null) return app(req);
    return app(new Request(new URL(`/${ruta}`, url.origin)));
  },
};
