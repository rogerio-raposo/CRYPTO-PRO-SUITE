# Asset PRO — Continuidade Metodológica — CP49

Data: 2026-12-28. Artefato operacional não normativo, imutável.
Ponteiro operacional de continuidade: archive/handoffs/asset/README.md
Checkpoint anterior: CP48 — archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-28_CP48.md
Baseline de main conferida antes deste incremento: b1138c7883078012d7a2a2f4f692364ef3b4ed91.

## Estado e decisões
Etapa 55 / ASSET-P1-D1-002, implementação e homologação de infraestrutura sintética. Execution Freeze e aquisição real bloqueados. Design Freeze e gates anteriores intactos; nenhum acesso a DEV real, VAL ou HOLDOUT, nenhum grant real. OES não acessado. Preservar decisões CP40–CP48, HOM04 roundtrip, isolamento S3 e SQL e autoridade sintética Ed25519/CAS/publicação dedicada; risco de administrador/maintainer e escopo repo-wide remanescentes. Não presumir autorização de execução formal.

Proprietário aprovou permanência no plano Neon Free durante todo desenvolvimento e adequação de backup a esse requisito. Política vigente registrada em 01-governanca/CPS_POLITICA_INFRAESTRUTURA_NEON_FREE_E_BACKUP.md. Dois projetos CPS Free (Control/DEV), histórico 6 h, um snapshot ocupado e duas branches em cada; nenhuma alteração de projeto, snapshot ou credencial. PITR SQL não é backup independente do Object Storage. Franquias remanescentes de compute/egress ainda não verificadas.

## HOM09
Desenho e preflight offline PASS: archive/experiments/asset-hom09/HOM09_BACKUP_PLAN.md e synthetic_bundle_preflight.py. Roundtrip de pacote sintético, assinaturas públicas CP47 verificadas, oito negativos rejeitados. SQL são placeholders, não pg_dump; manifesto pinado em memória. Nenhum upload externo, nenhum dump/restore conectado, nenhuma recuperação real. HOM09 conectada NOT RUN. Não substituir os snapshots existentes. Backup privado independente do Neon, com cap de ensaio 1 MiB de conteúdo, recuperação isolada e evidência de restauração antes de aprovação; avaliar frequência somente após medição. Repositório público não recebe pacote privado. Sem custos adicionais.

## Ponto exato de retomada
Após Freshness Gate e Diagnóstico de Continuidade, obter aprovação explícita para provisionar o destino privado proposto `rogerio-raposo/cps-asset-recovery` e executar ensaio sintético de backup/recuperação conforme plano, sem alterar cobrança ou plano. Antes de criar/verificar destino e transferir, conferir elegibilidade, visibilidade privada, quota e controles de custo; parar se não demonstráveis. Novas credenciais externas, caso indispensáveis, requerem autorização conforme governança; preservar as existentes durante o ciclo. Não criar recurso por inferência; não alterar gates. Após aprovação e controles, testar dump/restore PostgreSQL isolado, S3 sintético, recuperação de pacote e verificação independente de head; registrar resultado e limites. Depois, decidir proporcionalmente sobre risco residual de publicação/admin e próxima etapa de homologação. Nenhuma autorização de dados reais decorre desta aprovação.
