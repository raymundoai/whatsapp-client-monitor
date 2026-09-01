import assert from 'node:assert/strict';
import fs from 'node:fs';

const base = new URL('../', import.meta.url);
const casar = fs.readFileSync(new URL('js/casar-cliente.js', base), 'utf8');
const montar = fs.readFileSync(new URL('js/montar-linha.js', base), 'utf8');

const identidade = {
  phone_canonical: '551199999999',
  phone_with_9: '5511999999999',
  identity_resolved: true,
};
const clientes = [{
  json: {
    cliente_id: '001',
    cliente: 'Cliente Sintético',
    telefone: '+55 11 99999-9999',
    email: '',
    emails_adicionais: '',
    projeto: 'Projeto Sintético',
    diretorio_projeto: 'clients/demo/project',
    monitorar: 'sim',
  },
}];

const executarCasamento = new Function('$input', '$', casar);
const resultado = executarCasamento(
  { all: () => clientes },
  (nome) => {
    assert.equal(nome, 'Normaliza telefone');
    return { first: () => ({ json: identidade }) };
  },
)[0].json;

assert.equal(resultado.eh_cliente, true);
assert.equal(resultado.cliente_id, '001');
assert.equal(resultado.projeto, 'Projeto Sintético');
assert.equal(resultado.diretorio_projeto, 'clients/demo/project');

const executarMontagem = new Function('$json', montar);
const linha = executarMontagem({
  ...resultado,
  id_mensagem: 'MSG-TESTE',
  data_hora: '2026-09-01 10:00:00',
  capturado_em: '2026-09-01 10:00:01',
  direcao: 'cliente',
  tipo: 'texto',
  mensagem: 'Mensagem sintética',
  citacao: '',
  jid_bruto: '5511999999999@s.whatsapp.net',
  apikey: '',
  server_url: 'https://example.invalid',
})[0].json;

assert.equal(linha.cliente_id, '001');
assert.equal(linha.email, '');
assert.equal(linha.mensagem, 'Mensagem sintética');
assert.equal('apikey' in linha, false);
assert.equal('server_url' in linha, false);

console.log('transformações: ok');
