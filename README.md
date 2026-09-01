# WhatsApp Client Monitor for n8n

Passive n8n workflow source for capturing WhatsApp conversations from an
Evolution API webhook, matching monitored contacts and recording structured
history in Google Sheets. Audio is downloaded only after a contact matches and
is then transcribed.

The automation never replies to messages and does not use an AI classifier to
decide which client messages matter.

## Flow

```text
Evolution webhook
  -> reject groups and status events
  -> normalize phone
  -> match monitored client
  -> interpret text or media
  -> transcribe matched audio
  -> append a restricted field set to Google Sheets
```

## Safety properties

- no credential is embedded in source;
- the final mapping uses an explicit allowlist to avoid leaking webhook keys;
- publishing refuses placeholder configuration;
- the webhook identifier is preserved during updates;
- local transformations and graph integrity are tested.

## Validate

```bash
node testes/test_transformacoes.mjs
python -m unittest discover -s testes -p "test_*.py" -v
python publicar.py --dry-run
```

Publishing is optional and requires a dedicated n8n instance plus the variables
from `.env.example`. All contacts and phone numbers in tests are synthetic.
