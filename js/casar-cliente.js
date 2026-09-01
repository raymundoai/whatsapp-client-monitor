// Cruza o telefone da mensagem contra a aba "Clientes" da planilha.
//
// A planilha é preenchida à mão, então o telefone lá chega em qualquer
// formato: "11 98765-4321", "+55 11 98765-4321", "5511987654321". Tudo é
// reduzido a dígitos e comparado nas duas formas (com e sem o nono dígito),
// pelo mesmo motivo de normalizar-telefone.js.

// A entrada deste nó é a aba "Clientes" (N linhas), não a identidade — por
// isso a identidade é buscada pelo nome do nó, não em $input.
const identidade = $('Normaliza telefone').first().json;
const linhas = $input.all().map((i) => i.json);

function canonico(digits) {
  if (!digits) return null;
  if (digits.startsWith('55') && digits.length === 13 && digits[4] === '9') {
    return digits.slice(0, 4) + digits.slice(5);
  }
  if (digits.startsWith('55')) return digits;
  if (digits.length === 11 && digits[2] === '9') {
    return '55' + digits.slice(0, 2) + digits.slice(3);
  }
  if (digits.length >= 10) return '55' + digits;
  return digits;
}

const alvo = identidade.phone_canonical || null;

let encontrado = null;
if (alvo) {
  encontrado = linhas.find((linha) => {
    const monitorar = String(linha.monitorar || '').trim().toLowerCase();
    if (monitorar && monitorar !== 'sim') return false;
    const digitos = String(linha.telefone || '').replace(/\D/g, '');
    if (!digitos) return false;
    return canonico(digitos) === alvo;
  }) || null;
}

return [{
  json: {
    ...identidade,
    eh_cliente: encontrado !== null,
    cliente_id: encontrado ? String(encontrado.cliente_id || '').trim() : '',
    cliente: encontrado ? encontrado.cliente : '',
    email: encontrado ? String(encontrado.email || '').trim() : '',
    emails_adicionais: encontrado ? String(encontrado.emails_adicionais || '').trim() : '',
    projeto: encontrado ? String(encontrado.projeto || '').trim() : '',
    diretorio_projeto: encontrado ? String(encontrado.diretorio_projeto || '').trim() : '',
  },
}];
