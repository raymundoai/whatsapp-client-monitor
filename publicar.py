"""Build and optionally publish the portfolio workflow to an n8n instance.

O script não contém JavaScript nem SQL: ele lê os arquivos de `js/` e `sql/`
e os injeta nos nós. Editar a lógica é editar aqueles arquivos, nunca este.

Uso:
    python publicar.py            # cria ou atualiza (id guardado em .workflow-id)
    python publicar.py --dry-run  # só imprime o JSON que seria enviado

Requires configuration through environment variables. No production identifier
or credential is stored in this repository.
"""

import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).parent
N8N_URL = os.getenv("N8N_API_URL", "https://n8n.example.invalid")
PLANILHA = os.getenv("GOOGLE_SHEET_ID", "YOUR_GOOGLE_SHEET_ID")

CRED_SHEETS = {
    "id": os.getenv("N8N_SHEETS_CREDENTIAL_ID", "YOUR_SHEETS_CREDENTIAL_ID"),
    "name": os.getenv("N8N_SHEETS_CREDENTIAL_NAME", "Google Sheets | Demo"),
}
CRED_OPENAI = {
    "id": os.getenv("N8N_OPENAI_CREDENTIAL_ID", "YOUR_OPENAI_CREDENTIAL_ID"),
    "name": os.getenv("N8N_OPENAI_CREDENTIAL_NAME", "OpenAI | Demo"),
}


def ler(caminho):
    return (BASE / caminho).read_text(encoding="utf-8")


def doc(mode="id"):
    return {"__rl": True, "mode": mode, "value": PLANILHA}


def aba(nome):
    return {"__rl": True, "mode": "name", "value": nome}


def montar_nos():
    return [
        {
            "id": "webhook",
            "name": "Webhook",
            "type": "n8n-nodes-base.webhook",
            "typeVersion": 2,
            "position": [0, 0],
            "parameters": {"httpMethod": "POST", "path": "portfolio-client-monitor", "options": {}},
        },
        {
            "id": "filtro",
            "name": "É mensagem de contato?",
            "type": "n8n-nodes-base.filter",
            "typeVersion": 2.2,
            "position": [200, 0],
            "notes": "Grupos e status já são ignorados na Evolution; a checagem aqui é a segunda tranca.",
            "parameters": {
                "conditions": {
                    "options": {
                        "caseSensitive": True,
                        "leftValue": "",
                        "typeValidation": "loose",
                        "version": 2,
                    },
                    "combinator": "and",
                    "conditions": [
                        {
                            "id": "evt",
                            "leftValue": "={{ $json.body.event }}",
                            "rightValue": "messages.upsert",
                            "operator": {"type": "string", "operation": "equals"},
                        },
                        {
                            "id": "nao-grupo",
                            "leftValue": "={{ $json.body.data.key.remoteJid }}",
                            "rightValue": "@g.us",
                            "operator": {"type": "string", "operation": "notContains"},
                        },
                        {
                            "id": "nao-status",
                            "leftValue": "={{ $json.body.data.key.remoteJid }}",
                            "rightValue": "status@broadcast",
                            "operator": {"type": "string", "operation": "notEquals"},
                        },
                    ],
                },
                "options": {},
            },
        },
        {
            "id": "normaliza",
            "name": "Normaliza telefone",
            "type": "n8n-nodes-base.code",
            "typeVersion": 2,
            "position": [420, 0],
            "parameters": {"jsCode": ler("js/normalizar-telefone.js")},
        },
        {
            "id": "ler-clientes",
            "name": "Ler Clientes",
            "type": "n8n-nodes-base.googleSheets",
            "typeVersion": 4.7,
            "position": [1040, 0],
            "parameters": {
                "documentId": doc(),
                "sheetName": aba("Clientes"),
                "options": {},
            },
            "credentials": {"googleSheetsOAuth2Api": CRED_SHEETS},
        },
        {
            "id": "casa-cliente",
            "name": "Casa cliente",
            "type": "n8n-nodes-base.code",
            "typeVersion": 2,
            "position": [1240, 0],
            "parameters": {"jsCode": ler("js/casar-cliente.js")},
        },
        {
            "id": "eh-cliente",
            "name": "É cliente?",
            "type": "n8n-nodes-base.if",
            "typeVersion": 2.2,
            "position": [1440, 0],
            "parameters": {
                "conditions": {
                    "options": {
                        "caseSensitive": True,
                        "leftValue": "",
                        "typeValidation": "loose",
                        "version": 2,
                    },
                    "combinator": "and",
                    "conditions": [
                        {
                            "id": "cli",
                            "leftValue": "={{ $json.eh_cliente }}",
                            "rightValue": "",
                            "operator": {"type": "boolean", "operation": "true", "singleValue": True},
                        }
                    ],
                },
                "options": {},
            },
        },
        {
            "id": "interpreta",
            "name": "Interpreta mensagem",
            "type": "n8n-nodes-base.code",
            "typeVersion": 2,
            "position": [1660, -140],
            "parameters": {"jsCode": ler("js/interpretar-mensagem.js")},
        },
        {
            "id": "id-resolvida",
            "name": "Identidade resolvida?",
            "type": "n8n-nodes-base.if",
            "typeVersion": 2.2,
            "position": [1660, 200],
            "parameters": {
                "conditions": {
                    "options": {
                        "caseSensitive": True,
                        "leftValue": "",
                        "typeValidation": "loose",
                        "version": 2,
                    },
                    "combinator": "and",
                    "conditions": [
                        {
                            "id": "res",
                            "leftValue": "={{ $json.identity_resolved }}",
                            "rightValue": "",
                            "operator": {"type": "boolean", "operation": "true", "singleValue": True},
                        }
                    ],
                },
                "options": {},
            },
        },
        {
            "id": "descarta",
            "name": "Descarta (não é cliente)",
            "type": "n8n-nodes-base.noOp",
            "typeVersion": 1,
            "position": [1900, 120],
            "notes": "Telefone resolvido e fora da lista: conversa pessoal. Nada é gravado.",
            "parameters": {},
        },
        {
            "id": "linha-nao-id",
            "name": "Linha não identificada",
            "type": "n8n-nodes-base.set",
            "typeVersion": 3.4,
            "position": [1900, 300],
            "parameters": {
                "assignments": {
                    "assignments": [
                        {
                            "id": "dh",
                            "name": "data_hora",
                            "type": "string",
                            "value": "={{ $now.setZone('America/Sao_Paulo').format('yyyy-LL-dd HH:mm:ss') }}",
                        },
                        {
                            "id": "jid",
                            "name": "jid_bruto",
                            "type": "string",
                            "value": "={{ $('Webhook').item.json.body.data.key.remoteJid }}",
                        },
                        {
                            "id": "tp",
                            "name": "tipo",
                            "type": "string",
                            "value": "={{ $('Webhook').item.json.body.data.messageType }}",
                        },
                        {
                            "id": "msg",
                            "name": "mensagem",
                            "type": "string",
                            "value": "={{ $('Webhook').item.json.body.data.message.conversation || ($('Webhook').item.json.body.data.message.extendedTextMessage || {}).text || '[sem texto]' }}",
                        },
                        {"id": "rc", "name": "resolvido_como", "type": "string", "value": ""},
                    ]
                },
                "includeOtherFields": False,
                "options": {},
            },
        },
        {
            "id": "grava-nao-id",
            "name": "Registra não identificado",
            "type": "n8n-nodes-base.googleSheets",
            "typeVersion": 4.7,
            "position": [2120, 300],
            "parameters": {
                "operation": "append",
                "documentId": doc(),
                "sheetName": aba("Não identificados"),
                "columns": {
                    "mappingMode": "autoMapInputData",
                    "value": {},
                    "matchingColumns": [],
                    "schema": [],
                },
                "options": {},
            },
            "credentials": {"googleSheetsOAuth2Api": CRED_SHEETS},
        },
        {
            "id": "eh-audio",
            "name": "É áudio?",
            "type": "n8n-nodes-base.if",
            "typeVersion": 2.2,
            "position": [1900, -140],
            "parameters": {
                "conditions": {
                    "options": {
                        "caseSensitive": True,
                        "leftValue": "",
                        "typeValidation": "loose",
                        "version": 2,
                    },
                    "combinator": "and",
                    "conditions": [
                        {
                            "id": "aud",
                            "leftValue": "={{ $json.precisa_transcrever }}",
                            "rightValue": "",
                            "operator": {"type": "boolean", "operation": "true", "singleValue": True},
                        }
                    ],
                },
                "options": {},
            },
        },
        {
            "id": "baixa-audio",
            "name": "Baixa áudio na Evolution",
            "type": "n8n-nodes-base.httpRequest",
            "typeVersion": 4.2,
            "position": [2120, -260],
            "notes": (
                "A mídia é buscada aqui, e só aqui — o webhook chega sem base64 de propósito, "
                "para não encher o log de execução com áudio que não é de cliente."
            ),
            "onError": "continueRegularOutput",
            "parameters": {
                "method": "POST",
                "url": "={{ $json.server_url }}/chat/getBase64FromMediaMessage/{{ $json.instancia }}",
                "sendHeaders": True,
                "headerParameters": {
                    "parameters": [{"name": "apikey", "value": "={{ $json.apikey }}"}]
                },
                "sendBody": True,
                "specifyBody": "json",
                "jsonBody": "={{ JSON.stringify({ message: { key: { id: $json.id_mensagem } }, convertToMp4: false }) }}",
                "options": {},
            },
        },
        {
            "id": "converte",
            "name": "Converte em arquivo",
            "type": "n8n-nodes-base.convertToFile",
            "typeVersion": 1.1,
            "position": [2320, -260],
            "parameters": {
                "operation": "toBinary",
                "sourceProperty": "base64",
                "options": {"mimeType": "audio/ogg"},
            },
        },
        {
            "id": "transcreve",
            "name": "Transcreve áudio",
            "type": "@n8n/n8n-nodes-langchain.openAi",
            "typeVersion": 1.7,
            "position": [2520, -260],
            "parameters": {
                "resource": "audio",
                "operation": "transcribe",
                "binaryPropertyName": "data",
                "options": {},
            },
            "credentials": {"openAiApi": CRED_OPENAI},
        },
        {
            "id": "texto-audio",
            "name": "Texto do áudio",
            "type": "n8n-nodes-base.code",
            "typeVersion": 2,
            "position": [2720, -260],
            "parameters": {"jsCode": ler("js/texto-do-audio.js")},
        },
        {
            "id": "merge-saida",
            "name": "Merge saída",
            "type": "n8n-nodes-base.merge",
            "typeVersion": 3,
            "position": [2940, -140],
            "parameters": {"mode": "append", "numberInputs": 2},
        },
        {
            "id": "monta-linha",
            "name": "Monta linha",
            "type": "n8n-nodes-base.code",
            "typeVersion": 2,
            "position": [3140, -140],
            "parameters": {"jsCode": ler("js/montar-linha.js")},
        },
        {
            "id": "grava",
            "name": "Grava mensagem",
            "type": "n8n-nodes-base.googleSheets",
            "typeVersion": 4.7,
            "position": [3340, -140],
            "parameters": {
                "operation": "append",
                "documentId": doc(),
                "sheetName": aba("Mensagens"),
                "columns": {
                    "mappingMode": "autoMapInputData",
                    "value": {},
                    "matchingColumns": [],
                    "schema": [],
                },
                "options": {},
            },
            "credentials": {"googleSheetsOAuth2Api": CRED_SHEETS},
        },
    ]


def montar_conexoes():
    def ligar(no, indice=0):
        return [{"node": no, "type": "main", "index": indice}]

    return {
        "Webhook": {"main": [ligar("É mensagem de contato?")]},
        "É mensagem de contato?": {"main": [ligar("Normaliza telefone")]},
        "Normaliza telefone": {"main": [ligar("Ler Clientes")]},
        "Ler Clientes": {"main": [ligar("Casa cliente")]},
        "Casa cliente": {"main": [ligar("É cliente?")]},
        "É cliente?": {"main": [ligar("Interpreta mensagem"), ligar("Identidade resolvida?")]},
        "Identidade resolvida?": {
            "main": [ligar("Descarta (não é cliente)"), ligar("Linha não identificada")]
        },
        "Linha não identificada": {"main": [ligar("Registra não identificado")]},
        "Interpreta mensagem": {"main": [ligar("É áudio?")]},
        "É áudio?": {
            "main": [
                ligar("Baixa áudio na Evolution"),
                [{"node": "Merge saída", "type": "main", "index": 1}],
            ]
        },
        "Baixa áudio na Evolution": {"main": [ligar("Converte em arquivo")]},
        "Converte em arquivo": {"main": [ligar("Transcreve áudio")]},
        "Transcreve áudio": {"main": [ligar("Texto do áudio")]},
        "Texto do áudio": {"main": [ligar("Merge saída", 0)]},
        "Merge saída": {"main": [ligar("Monta linha")]},
        "Monta linha": {"main": [ligar("Grava mensagem")]},
    }


def montar_workflow():
    return {
        "name": "Monitor de Clientes — Mensagens",
        "nodes": montar_nos(),
        "connections": montar_conexoes(),
        "settings": {
            "executionOrder": "v1",
            "timezone": "America/Sao_Paulo",
            "saveDataErrorExecution": "all",
            "saveDataSuccessExecution": "all",
            "saveManualExecutions": True,
        },
    }


def chamar(metodo, caminho, corpo=None):
    chave = os.environ.get("N8N_API_KEY")
    if not chave:
        sys.exit("N8N_API_KEY não está no ambiente.")
    dados = json.dumps(corpo).encode("utf-8") if corpo is not None else None
    req = urllib.request.Request(
        f"{N8N_URL}/api/v1{caminho}",
        data=dados,
        method=metodo,
        headers={"X-N8N-API-KEY": chave, "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        sys.exit(f"HTTP {e.code}: {e.read().decode('utf-8')[:1500]}")


def preservar_campos_vivos(workflow, atual):
    atuais = {no.get("name"): no for no in atual.get("nodes", [])}
    for no in workflow.get("nodes", []):
        anterior = atuais.get(no.get("name"), {})
        if anterior.get("webhookId"):
            no["webhookId"] = anterior["webhookId"]


def salvar_backup(atual):
    raiz = BASE.parents[1]
    destino = BASE / ".local" / "backups"
    destino.mkdir(parents=True, exist_ok=True)
    carimbo = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    caminho = destino / f"workflow-{atual['id']}-{carimbo}.json"
    caminho.write_text(json.dumps(atual, ensure_ascii=False, indent=2), encoding="utf-8")
    return caminho


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    wf = montar_workflow()

    if "--dry-run" in sys.argv:
        print(json.dumps(wf, ensure_ascii=False, indent=2))
        return

    placeholders = ("example.invalid", "YOUR_")
    configuracao = (N8N_URL, PLANILHA, CRED_SHEETS["id"], CRED_OPENAI["id"])
    if any(marker in value for marker in placeholders for value in configuracao):
        sys.exit("Configure as variáveis de ambiente antes de publicar.")

    marcador = BASE / ".workflow-id"
    if marcador.exists():
        wid = marcador.read_text(encoding="utf-8").strip()
        atual = chamar("GET", f"/workflows/{wid}")
        backup = salvar_backup(atual)
        preservar_campos_vivos(wf, atual)
        resposta = chamar("PUT", f"/workflows/{wid}", wf)
        if atual.get("active"):
            resposta = chamar("POST", f"/workflows/{wid}/activate")
        print(f"Backup privado: {backup}")
        print(f"Atualizado: {resposta['id']} — {resposta['name']}")
    else:
        resposta = chamar("POST", "/workflows", wf)
        marcador.write_text(resposta["id"], encoding="utf-8")
        print(f"Criado: {resposta['id']} — {resposta['name']}")


if __name__ == "__main__":
    main()
