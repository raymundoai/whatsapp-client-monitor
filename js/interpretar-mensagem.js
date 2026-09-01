// Traduz o payload da Evolution em uma linha de planilha.
//
// Diferença deliberada em relação ao fluxo do client-specific workflow: lá é um Switch com sete
// saídas fixas, e messageType novo (a Evolution acrescenta com o tempo) não
// casa com nenhuma e a mensagem some sem erro. Aqui o default é explícito —
// tipo desconhecido vira "[tipo não tratado: X]" e ainda assim entra na
// planilha. Perder o texto é aceitável; perder a existência da mensagem não.
//
// Áudio é o único tipo que ramifica: sai daqui com precisa_transcrever=true
// e o texto entra depois da transcrição.

const identidade = $input.first().json;
const body = $('Webhook').first().json.body;
const data = body.data || {};
const key = data.key || {};
const msg = data.message || {};
const tipo = data.messageType || '';

function textoCitado(ctx) {
  const q = (ctx || {}).quotedMessage;
  if (!q) return '';
  const t =
    q.conversation ||
    (q.extendedTextMessage || {}).text ||
    (q.imageMessage || {}).caption ||
    (q.documentMessage || {}).caption ||
    (q.documentMessage || {}).fileName ||
    '[mídia]';
  return String(t).slice(0, 200);
}

const contexto = data.contextInfo || (msg.extendedTextMessage || {}).contextInfo || null;
const citacao = textoCitado(contexto);

let texto = '';
let precisaTranscrever = false;
let rotulo = tipo;

switch (tipo) {
  case 'conversation':
    rotulo = 'texto';
    texto = msg.conversation || '';
    break;

  case 'extendedTextMessage':
    rotulo = 'texto';
    texto = (msg.extendedTextMessage || {}).text || '';
    break;

  case 'editedMessage': {
    rotulo = 'editada';
    const edit = (((msg.editedMessage || {}).message || {}).protocolMessage || {}).editedMessage || {};
    texto = edit.conversation || (edit.extendedTextMessage || {}).text || '';
    break;
  }

  case 'secretEncryptedMessage':
    rotulo = 'editada';
    texto = '[edição cifrada — conteúdo não legível pelo webhook]';
    break;

  case 'audioMessage':
    rotulo = 'audio';
    precisaTranscrever = true;
    break;

  case 'imageMessage': {
    rotulo = 'imagem';
    const legenda = String((msg.imageMessage || {}).caption || '').trim();
    texto = legenda ? '[imagem] ' + legenda : '[imagem sem legenda]';
    break;
  }

  case 'videoMessage': {
    rotulo = 'video';
    const legenda = String((msg.videoMessage || {}).caption || '').trim();
    texto = legenda ? '[vídeo] ' + legenda : '[vídeo sem legenda]';
    break;
  }

  case 'documentMessage':
  case 'documentWithCaptionMessage': {
    rotulo = 'documento';
    const doc =
      msg.documentMessage ||
      (((msg.documentWithCaptionMessage || {}).message || {}).documentMessage) ||
      {};
    const nome = doc.fileName || 'sem nome';
    const legenda = String(doc.caption || '').trim();
    texto = '[documento] ' + nome + (legenda ? ' — ' + legenda : '');
    break;
  }

  case 'stickerMessage':
    rotulo = 'figurinha';
    texto = '[figurinha]';
    break;

  case 'locationMessage':
    rotulo = 'localizacao';
    texto = '[localização]';
    break;

  case 'contactMessage':
  case 'contactsArrayMessage':
    rotulo = 'contato';
    texto = '[contato compartilhado]';
    break;

  case 'reactionMessage': {
    rotulo = 'reacao';
    const emoji = ((msg.reactionMessage || {}).text) || '';
    texto = '[reação] ' + emoji;
    break;
  }

  default:
    rotulo = tipo || 'desconhecido';
    texto = '[tipo não tratado: ' + (tipo || 'vazio') + ']';
}

const epoch = Number(data.messageTimestamp || 0);
const dataHora = epoch
  ? DateTime.fromSeconds(epoch).setZone('America/Sao_Paulo').toFormat('yyyy-LL-dd HH:mm:ss')
  : DateTime.now().setZone('America/Sao_Paulo').toFormat('yyyy-LL-dd HH:mm:ss');

return [{
  json: {
    ...identidade,
    id_mensagem: key.id || '',
    data_hora: dataHora,
    capturado_em: DateTime.now().setZone('America/Sao_Paulo').toFormat('yyyy-LL-dd HH:mm:ss'),
    direcao: key.fromMe ? 'operator' : 'cliente',
    tipo: rotulo,
    mensagem: texto,
    citacao: citacao,
    jid_bruto: key.remoteJid || '',
    instancia: body.instance || '',
    server_url: body.server_url || '',
    apikey: body.apikey || '',
    precisa_transcrever: precisaTranscrever,
  },
}];
