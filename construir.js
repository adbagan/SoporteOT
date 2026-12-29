// Lo ejecutan Netlify y Vercel al publicar: deja la página dentro de la función.
const fs = require('fs');
fs.mkdirSync('publico', { recursive: true });
fs.writeFileSync('netlify/pagina.mjs', `export default ${JSON.stringify(fs.readFileSync('index.html', 'utf8'))};\n`);
fs.writeFileSync('publico/robots.txt', 'User-agent: *\nDisallow: /\n');
