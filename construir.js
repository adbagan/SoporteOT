// Lo ejecuta Vercel al publicar: deja la página dentro de la función.
const fs = require('fs');
fs.mkdirSync('publico', { recursive: true });
fs.mkdirSync('lib', { recursive: true });
fs.writeFileSync('lib/pagina.mjs', `export default ${JSON.stringify(fs.readFileSync('index.html', 'utf8'))};\n`);
fs.writeFileSync('publico/robots.txt', 'User-agent: *\nDisallow: /\n');
