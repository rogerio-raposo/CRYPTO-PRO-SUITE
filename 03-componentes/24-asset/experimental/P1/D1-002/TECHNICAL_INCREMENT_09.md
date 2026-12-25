# ASSET-P1-D1-002 — Etapa 55, incremento técnico 09
Data: 2026-12-25. Ensaio offline; nenhum dado de mercado baixado ou aberto.
DF-01/CL01/CL02/CL03 preservados; D1-001 CLOSED/P1-REVISE; P0 PASS.

## Integração Data Feed
- Preparador legado D1-001 (commit cd461d999d56df6b441a3a571aa118a0b6d25d32) usa ms indiscriminadamente, calendário antigo e não possui prefixo causal congelado. Não reutilizar diretamente nem acionar workflow legado.
- Novo contrato offline no crypto-pro-datafeed, branch experiment/asset-p1-d1-002-preparation, commit 69207e1b61dc47c28a56064650414f24e22dbb8f, pai e87476d733ac88f1eb47a963b373270aa18124df. Somente três arquivos novos; main inalterada. Link: https://github.com/rogerio-raposo/crypto-pro-datafeed/commit/69207e1b61dc47c28a56064650414f24e22dbb8f
- Manifesto de elegibilidade HEAD-only anterior (não novo acesso HEAD), SHA256 fd04e9067ad55e94a8b787b6c0443b4bd68ac71701b826252a2829dd0cfed4ad: 224 arquivos mensais únicos; mínimo 448 verificações HEAD no ensaio anterior; 124 DEV, 60 VAL, 52 HOLDOUT pares ativo-mês por fase (12 compartilhados pelo prefixo causal). 64 células UTC reconciliadas (32/16/16), até 90 dias de prefixo.
- Contrato usa ms antes de 2025 e µs a partir de janeiro de 2025, valida nome e checksum SHA256 do ZIP, OHLCV nativo 1h e precisão decimal; agrega apenas buckets completos UTC 4h/1d, reporta buckets incompletos/inteiramente ausentes e reinicia ilhas após lacuna. Preços estritamente positivos; dados inválidos exigem adjudicação de origem, nunca reparo implícito. Sem reutilizar registro de lacunas legado.
- Asset PRO valida independentemente identidade, calendário, unidades, hashes, intervalos e agregação/ilhas, inclusive pacotes adulterados e recalculados. Ensaio ponta a ponta com ZIPs artificiais de VAL repetido com digest idêntico f1cf67714d49afc3b6826088de20692a4fb76daeb4ea7823aa014f404502bff8; status REHEARSAL_VERIFIED_GAPS_UNADJUDICATED; 6320 gaps exclusivamente artificiais, sem inferência sobre Binance real.

## Persistência do ensaio
SQLite transacional, BEGIN IMMEDIATE, recuperação após reinício, cadeia hash e replay de estado, HMAC com chave de teste de 32 bytes e head esperado externo (CAS). Rejeita concorrência com duplo vencedor, adulteração/truncamento, chave incorreta e head antigo. Head/chave confiáveis fornecidos pelo harness; não são credenciais nem autoridade operacional reais. Formal access e formal acquisition continuam desabilitados.

## Evidência
Suite: PYTHONPATH=code/engine:legacy:code python -m unittest discover -s code -v — 64 PASS (59 anteriores +5 novos).
Data Feed: python -m unittest discover -s datafeed_002 -v — 5 PASS.
Integração: PYTHONPATH=code/engine:legacy:code:datafeed_002 python code/cross_repo_rehearsal.py datafeed_002/eligibility_metadata.json — repetição idêntica, sem rede. Manifesto de entrada é cópia do artefato HEAD-only preexistente; não publicar corpos de arquivos ou resultados reais no GitHub público.

## Retomada
Preparar executor de aquisição limitado por fase, armazenamento e acesso segregados aos artefatos, recibos e autoridade/head duráveis externos, com rotina desabilitada por padrão. DEV primeiro (124 pares ativo-mês), sem autorizar implicitamente VAL/HOLDOUT, sem alterar calendário nem candidatos. Depois demonstrar prontidão e obter autorização específica antes de baixar dados reais; conferir manifests/checksums reais, lacunas e causalidade sob o protocolo. Ainda não há workflow operacional ou autoridade formal, nem Execution Freeze. Manter formal DEV/VAL/HOLDOUT bloqueados.
