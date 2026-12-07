// stdout es solo para el protocolo MCP: cualquier console.log (p. ej. avisos de pdf.js) va a stderr.
// Se importa la PRIMERA en index.js, antes que pdf.js.
console.log = console.info = console.warn = console.debug = console.error;
