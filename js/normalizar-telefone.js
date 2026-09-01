// Normalização de telefone — caminho feliz, sem tocar no banco.
//
// Mesmas regras da CTE em sql/resolver-identidade.sql, em JavaScript: o
// número chega com 12 ou 13 dígitos dependendo da origem, e a busca só casa
// se as duas formas (com e sem o nono dígito) forem testadas.
//
// Devolve o MESMO conjunto de campos que o nó Postgres devolve, para que o
// Merge dos dois ramos entregue um formato único ao resto do fluxo.

const body = $('Webhook').first().json.body;
const key = body.data.key || {};

const remoteJid = key.remoteJid || '';
const senderPn = key.senderPn || '';

const phoneJid = [senderPn, remoteJid].find((j) => j.endsWith('@s.whatsapp.net')) || '';
const rawDigits = phoneJid.replace(/\D/g, '');

function canonico(digits) {
  if (!digits) return null;
  // 55 + DDD + 9 + 8 dígitos → tira o nono
  if (digits.startsWith('55') && digits.length === 13 && digits[4] === '9') {
    return digits.slice(0, 4) + digits.slice(5);
  }
  if (digits.startsWith('55')) return digits;
  // DDD + 9 + 8 dígitos, sem código de país
  if (digits.length === 11 && digits[2] === '9') {
    return '55' + digits.slice(0, 2) + digits.slice(3);
  }
  if (digits.length >= 10) return '55' + digits;
  return digits;
}

function comNove(canon) {
  if (!canon) return null;
  if (canon.startsWith('55') && canon.length === 12) {
    return canon.slice(0, 4) + '9' + canon.slice(4);
  }
  return canon;
}

const phoneCanonical = canonico(rawDigits);
const phoneWith9 = comNove(phoneCanonical);

return [{
  json: {
    remote_jid: remoteJid,
    lid_jid: '',
    resolved_phone_jid: phoneCanonical ? phoneCanonical + '@s.whatsapp.net' : phoneJid,
    phone_canonical: phoneCanonical,
    phone_with_9: phoneWith9,
    identity_digits: phoneCanonical || '',
    identity_resolved: phoneCanonical !== null,
    resolution_source: phoneCanonical ? 'direct_phone' : 'unresolved_no_phone',
    identity_confidence: phoneCanonical ? 95 : 0,
  },
}];
