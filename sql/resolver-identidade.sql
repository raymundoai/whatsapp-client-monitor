-- Resolução de identidade WhatsApp (@lid) — portada da Portfolio V8.
--
-- Só roda quando o remoteJid chega como @lid. No caminho feliz (JID
-- telefônico) o fluxo normaliza o número em JavaScript e não toca no banco.
--
-- Faz duas coisas na mesma passada:
--   1. grava o par lid_jid ↔ telefone quando os dois chegam juntos
--      (pareamento oportunista);
--   2. devolve o telefone já pareado quando só o @lid chega.
--
-- Diferença deliberada em relação à Portfolio: `confidence` grava 95, não 0.95.
-- Ver o comentário no schema.sql.
--
-- Parâmetros ($1..$4): remoteJid, previousRemoteJid, senderPn, pushName.

WITH input AS (
  SELECT
    NULLIF($1::text, '') AS remote_jid,
    NULLIF($2::text, '') AS previous_remote_jid,
    NULLIF($3::text, '') AS sender_jid,
    NULLIF($4::text, '') AS push_name
), derived AS (
  SELECT
    *,
    CASE
      WHEN sender_jid LIKE '%@s.whatsapp.net' THEN sender_jid
      WHEN remote_jid LIKE '%@s.whatsapp.net' THEN remote_jid
      ELSE NULL
    END AS direct_phone_jid,
    CASE
      WHEN previous_remote_jid LIKE '%@lid' THEN previous_remote_jid
      WHEN remote_jid LIKE '%@lid' THEN remote_jid
      ELSE NULL
    END AS lid_jid
  FROM input
), phone_raw AS (
  SELECT *, regexp_replace(COALESCE(direct_phone_jid, ''), '\D', '', 'g') AS raw_digits
  FROM derived
), phone_norm AS (
  SELECT
    *,
    CASE
      WHEN raw_digits = '' THEN NULL
      WHEN raw_digits LIKE '55%' AND length(raw_digits) = 13 AND substring(raw_digits FROM 5 FOR 1) = '9'
        THEN substring(raw_digits FROM 1 FOR 4) || substring(raw_digits FROM 6)
      WHEN raw_digits LIKE '55%' THEN raw_digits
      WHEN length(raw_digits) = 11 AND substring(raw_digits FROM 3 FOR 1) = '9'
        THEN '55' || substring(raw_digits FROM 1 FOR 2) || substring(raw_digits FROM 4)
      WHEN length(raw_digits) >= 10 THEN '55' || raw_digits
      ELSE raw_digits
    END AS direct_phone_canonical
  FROM phone_raw
), prepared AS (
  SELECT
    *,
    CASE
      WHEN direct_phone_canonical LIKE '55%' AND length(direct_phone_canonical) = 12
        THEN substring(direct_phone_canonical FROM 1 FOR 4) || '9' || substring(direct_phone_canonical FROM 5)
      ELSE direct_phone_canonical
    END AS direct_phone_with_9,
    CASE
      WHEN direct_phone_canonical IS NOT NULL THEN direct_phone_canonical || '@s.whatsapp.net'
      ELSE direct_phone_jid
    END AS normalized_phone_jid
  FROM phone_norm
), upsert_identity AS (
  INSERT INTO public.whatsapp_identities AS wi (
    lid_jid,
    phone_jid,
    phone_canonical,
    phone_with_9,
    push_name,
    resolved_by,
    confidence,
    source,
    raw_key,
    last_seen_at
  )
  SELECT
    lid_jid,
    normalized_phone_jid,
    direct_phone_canonical,
    direct_phone_with_9,
    push_name,
    CASE WHEN direct_phone_canonical IS NOT NULL THEN 'webhook' ELSE NULL END,
    CASE WHEN direct_phone_canonical IS NOT NULL THEN 95 ELSE 0 END,
    CASE WHEN direct_phone_canonical IS NOT NULL THEN 'webhook_pair' ELSE 'webhook_unresolved' END,
    jsonb_build_object(
      'remoteJid', remote_jid,
      'previousRemoteJid', previous_remote_jid,
      'senderPn', sender_jid,
      'pushName', push_name,
      'receivedAt', now()
    ),
    now()
  FROM prepared
  WHERE lid_jid IS NOT NULL
  ON CONFLICT (lid_jid) DO UPDATE SET
    phone_jid = COALESCE(EXCLUDED.phone_jid, wi.phone_jid),
    phone_canonical = COALESCE(EXCLUDED.phone_canonical, wi.phone_canonical),
    phone_with_9 = COALESCE(EXCLUDED.phone_with_9, wi.phone_with_9),
    push_name = COALESCE(EXCLUDED.push_name, wi.push_name),
    resolved_by = COALESCE(EXCLUDED.resolved_by, wi.resolved_by),
    confidence = GREATEST(COALESCE(wi.confidence, 0), COALESCE(EXCLUDED.confidence, 0)),
    source = CASE
      WHEN EXCLUDED.phone_canonical IS NOT NULL THEN EXCLUDED.source
      ELSE wi.source
    END,
    raw_key = EXCLUDED.raw_key,
    last_seen_at = now(),
    updated_at = now()
  RETURNING *
), resolved AS (
  SELECT
    p.remote_jid,
    p.previous_remote_jid,
    p.sender_jid,
    p.lid_jid,
    p.direct_phone_jid,
    p.direct_phone_canonical,
    p.direct_phone_with_9,
    u.phone_jid AS mapped_phone_jid,
    u.phone_canonical AS mapped_phone_canonical,
    u.phone_with_9 AS mapped_phone_with_9,
    u.source AS mapped_source,
    u.confidence AS mapped_confidence
  FROM prepared p
  LEFT JOIN upsert_identity u ON TRUE
)
SELECT
  remote_jid,
  previous_remote_jid,
  sender_jid,
  lid_jid,
  COALESCE(mapped_phone_jid, CASE WHEN direct_phone_canonical IS NOT NULL THEN direct_phone_canonical || '@s.whatsapp.net' END) AS resolved_phone_jid,
  COALESCE(mapped_phone_canonical, direct_phone_canonical) AS phone_canonical,
  COALESCE(mapped_phone_with_9, direct_phone_with_9) AS phone_with_9,
  COALESCE(mapped_phone_canonical, direct_phone_canonical, '') AS identity_digits,
  (COALESCE(mapped_phone_canonical, direct_phone_canonical) IS NOT NULL) AS identity_resolved,
  CASE
    WHEN direct_phone_canonical IS NOT NULL AND lid_jid IS NOT NULL THEN 'direct_phone_and_lid_mapped'
    WHEN direct_phone_canonical IS NOT NULL THEN 'direct_phone'
    WHEN mapped_phone_canonical IS NOT NULL THEN 'lid_mapping'
    WHEN lid_jid IS NOT NULL THEN 'unresolved_lid'
    ELSE 'unresolved_no_phone'
  END AS resolution_source,
  COALESCE(mapped_confidence, CASE WHEN direct_phone_canonical IS NOT NULL THEN 95 ELSE 0 END) AS identity_confidence
FROM resolved;
