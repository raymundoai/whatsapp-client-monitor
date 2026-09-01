// Última parada antes da planilha: deixa no item exatamente as colunas da
// aba "Mensagens", na ordem do cabeçalho.
//
// O nó Google Sheets grava por mapeamento automático (nome do campo = nome
// da coluna). Campo sobrando aqui vira coluna nova na planilha, e a apikey da
// Evolution está entre os campos que circulam no fluxo — por isso a lista é
// explícita, não um spread do item inteiro.

const m = $json;

return [{
  json: {
    id_mensagem: m.id_mensagem || '',
    data_hora: m.data_hora || '',
    capturado_em: m.capturado_em || '',
    cliente_id: m.cliente_id || '',
    cliente: m.cliente || '',
    email: m.email || '',
    emails_adicionais: m.emails_adicionais || '',
    projeto: m.projeto || '',
    diretorio_projeto: m.diretorio_projeto || '',
    // A forma COM o nono dígito é a que o operator reconhece ao bater o olho.
    // O canônico (sem o 9) é chave de busca, não número de telefone — ele
    // continua existindo no fluxo, só não é o que vai para a planilha.
    telefone: m.phone_with_9 || m.phone_canonical || '',
    direcao: m.direcao || '',
    tipo: m.tipo || '',
    mensagem: m.mensagem || '',
    citacao: m.citacao || '',
    jid_bruto: m.jid_bruto || '',
  },
}];
