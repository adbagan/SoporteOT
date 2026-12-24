// Lo ejecuta Netlify al publicar: deja la página dentro de la función protegida.
const fs = require('fs');
fs.mkdirSync('publico', { recursive: true });
fs.writeFileSync('netlify/pagina.mjs', `export default ${JSON.stringify(fs.readFileSync('index.html', 'utf8'))};\n`);
