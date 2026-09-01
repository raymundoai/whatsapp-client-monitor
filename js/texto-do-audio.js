// Recompõe a linha depois da transcrição.
//
// O nó de transcrição devolve só { text } — todo o resto do contexto ficou
// para trás, então é buscado pelo nome do nó.

const base = $('Interpreta mensagem').first().json;
const transcrito = String($json.text || '').trim();

return [{
  json: {
    ...base,
    mensagem: transcrito ? '[áudio] ' + transcrito : '[áudio sem transcrição]',
  },
}];
