# CPS — Política de Infraestrutura Neon Free e Backup

**Status:** vigente por aprovação expressa do proprietário do CPS  
**Data de aprovação:** 2026-12-28; complemento aprovado pelo proprietário em 2026-12-30  
**Escopo:** desenvolvimento do CRYPTO PRO SUITE nos ambientes Neon do CPS; diretriz de proporcionalidade financeira também aplicável ao GitHub utilizado pelo CPS. Não se aplica ao OES.  
**Natureza:** governança operacional; não altera versão formal, Constituição, metodologia ou gates de dados.

## 1. Requisito aprovado

O CRYPTO PRO SUITE deverá permanecer no plano Neon Free durante todo o ciclo de desenvolvimento. A arquitetura de persistência, backup, recuperação e execução deverá respeitar suas cotas, priorizando soluções automatizadas e complementares sem custos adicionais. Qualquer proposta de migração para um plano pago dependerá de justificativa técnica e aprovação expressa do proprietário.

Não habilitar cobrança, contratação ou upgrade como efeito colateral de um teste. Se o limite impedir a execução, preservar resultados, registrar o impedimento e adequar o desenho; não ampliar escopo nem substituir controles por presunção de sucesso. Novos recursos externos permanecem sujeitos à autorização de escopo definida na governança.

## 2. Diretrizes operacionais

- Monitorar as franquias efetivas de armazenamento, transferência de saída, compute, histórico e branches de cada projeto de forma proporcional à carga prevista, aos sinais de limitação e às mudanças materiais (ver seção 4); reservar capacidade para restauração e demais operações, sem tratar franquia total como orçamento disponível.
- Aplicar backup proporcional ao volume efetivamente medido, conservar snapshots existentes até haver decisão de substituição e recuperação verificada; não confundir snapshot, PITR ou branch com cópia independente.
- Manter backup privado e independente do ambiente operacional para o PostgreSQL e Object Storage, com manifestos, hashes, verificação de recuperação e consistência do head. Nenhum preço bruto, dump, credencial, grant real ou pacote privado em repositório público.
- Não depender de backups agendados nativos de plano pago. Preferir automação com execução autorizada e cópia incremental de objetos identificados por checksum; evitar cópias completas repetidas sem necessidade.
- O backup não reabre gates nem altera autorização de fase; restauração inicial em destino isolado, verificação de integridade, e reconciliação com head externo antes de qualquer reativação. Preservar histórico de autorizações consumidas; nunca interpretar rollback como concessão nova.
- Aplicar as políticas de [credenciais de homologação](CPS_POLITICA_OPERACIONAL_CREDENCIAIS_DE_HOMOLOGACAO.md) e [autonomia operacional](CPS_POLITICA_AUTONOMIA_OPERACIONAL_E_AUTORIDADE_DOCUMENTAL.md). Sem credencial administrativa de gestão no executor, sem intermediação manual desnecessária e sem contornar controles.

## 3. Aplicação inicial

Aprovada após consulta oficial e verificação read-only dos projetos CPS Asset Control e DEV (plano Free, histórico configurado de 21600 s, um snapshot manual ocupado e duas branches em cada projeto). O diagnóstico comprova configuração e ocupação observadas, não capacidade remanescente de compute/egress ou garantia de recuperação de todo o histórico. Aplicar na HOM09 mantendo Execution Freeze e aquisições reais bloqueados. A adoção de um destino privado ou solução de backup definitiva depende dos resultados dos ensaios e aprovação de eventual novo recurso.

Fontes de referência: https://neon.com/docs/introduction/plans ; https://neon.com/docs/postgres/backup-restore/history-window ; https://neon.com/docs/postgres/backup-restore/branch-restore ; https://neon.com/docs/storage/overview .

## 4. Proporcionalidade das verificações financeiras — decisão de 2026-12-30

O proprietário informou que não há método de pagamento (cartão de crédito ou outro) registrado nas contas Neon e GitHub utilizadas pelo CPS e orientou reduzir a frequência das verificações de extrapolação de limites. A informação é declarada pelo proprietário, não uma garantia independente do provedor ou de ausência de qualquer obrigação financeira. Preservar plano Free, orçamento de custo adicional zero e bloqueio de uso pago previamente configurado, sem adicionar meio de pagamento, contratar plano ou alterar cobrança por inferência.

- Não repetir conferências financeiras de rotina a cada etapa, despacho ou retomada quando a configuração conhecida permanecer inalterada e não houver risco material; reutilizar a evidência existente quando válida para a operação.
- Reavaliar quando houver mudança de plano, cobrança, meio de pagamento ou política do provedor; proposta de contratação, aumento material de volume/consumo, alerta, falha de franquia ou dúvida concreta sobre capacidade/configuração. Não impor periodicidade fixa nem solicitar ação manual sem necessidade.
- Distinguir controle financeiro de capacidade operacional: falta de meio de pagamento não impede que cotas interrompam compute, storage, transferência ou GitHub Actions/Codespaces. Manter caps técnicos, checks de integridade, limites de recuperação, controle de fase e tratamento de falhas proporcionais à operação. Não ignorar limites, repetir execução automaticamente ou presumir capacidade infinita.
- Contratos executáveis existentes que exijam evidência de orçamento com validade definida continuam cumpridos até eventual revisão técnica explícita, testada e registrada. Não alterar silenciosamente gates ou validade de evidência. A diretriz reduz redundância administrativa, não controles essenciais.
